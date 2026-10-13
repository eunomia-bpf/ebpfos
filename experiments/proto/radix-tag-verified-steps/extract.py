#!/usr/bin/env python3
"""Extract radix tag descent, ordered reads and exact returning-edge evidence."""
import argparse
import csv
import gzip
import io
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--preflight', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()

    def read(name):
        return gzip.decompress((args.raw / (name + '.gz')).read_bytes()).decode()

    def rows(name):
        return list(csv.DictReader(io.StringIO(read(name))))

    def write(name, data):
        with (args.out / name).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out / name).stat().st_size <= 1000000

    assert read('native/control.rc').strip() == read('compiled/control.rc').strip() == '0'
    native, cases = rows('native/cases.csv'), rows('compiled/cases.csv')
    assert len(native) == 1716 and len(cases) == 3432
    assert rows('compiled/verdict.csv') == [dict(cases='3432', admitted='2', errors='0')]
    for original in native:
        assert original['result'] == original['model'] == original['traced_result']
        assert original['errors'] == original['input_errors'] == '0'
    for result in cases:
        original = native[int(result['id'])]
        assert result['result'] == result['oracle'] == original['result']
        assert result['reads'] == original['reads']
        assert all(int(value) == 0 for key, value in result.items() if key.endswith('_errors'))
        assert int(result['calls']) == int(result['pending']) + 3
        if result['quantum'] == '16':
            assert result['pending'] == '0'
    measurements = []
    for admission in rows('compiled/admission.csv'):
        q = int(admission['quantum'])
        log = read(f'compiled/{q}-verifier.log')
        stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', log)[-1]
        assert stats[1] == '1000000'
        shape = read(f'shape-{q}.log').splitlines()
        at = shape.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
        cells, size, loops, remaining, cuts, spills = map(int, shape[at + 1].split(','))
        selected = [row for row in cases if int(row['quantum']) == q]
        independent = int("('radix_tag_step') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and independent and cuts == 1 and remaining == 0
            assert (cells, size, spills) == (18, 144, 12)
        else:
            assert admission['rc'] == '-22' and 'infinite loop detected at insn 72' in log
        measurements.append(dict(quantum=q, load_rc=admission['rc'], instructions=admission['instructions'],
                                 jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                                 record_cells=cells, record_bytes=size, spills=spills, source_loops=loops,
                                 remaining_loops=remaining, cuts=cuts, processed=stats[0], limit=stats[1],
                                 total_states=stats[3], peak_states=stats[4], independently_verified_step=independent,
                                 independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                                 cases=len(selected), reads=sum(int(row['reads']) for row in selected),
                                 pending=sum(int(row['pending']) for row in selected),
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0, rejection='infinite loop detected at insn 72' if not q else '', raw=str(args.raw)))
    observed_bits = {tag: set() for tag in range(3)}
    retry_rows = []
    for line in read('native/oracle.txt').splitlines():
        words = list(map(int, line.split()))
        case_id, result, events = words[:3]
        assert len(words) == 3 + events * 3
        original = native[case_id]
        assert int(original['result']) == result and int(original['reads']) == events
        height, tag, index = (int(original[key]) for key in ('height', 'tag', 'index'))
        for offset, flags, value in zip(words[3::3], words[4::3], words[5::3]):
            if flags != 16:
                continue
            relative = offset - 1024
            level, field = divmod(relative, 576)
            assert 0 <= level < height and field == 552 + tag * 8
            slot = (index >> ((height-level-1)*6)) & 63
            observed_bits[tag].add(slot)
            selected_slot = (int(original['key']) >> ((height-level-1)*6)) & 63
            assert value == 0 or value == 1 << selected_slot
        pattern = int(original['pattern'])
        if height and pattern in (4, 5):
            assert result == 1 and events == 3 + 3 * (1 if pattern == 4 else height)
            retry_rows.append(dict(id=case_id, height=height, tag=tag, position='first' if pattern == 4 else 'last',
                                   retry_value=1026, result=result, reads=events,
                                   one_step_pending=cases[case_id]['pending'],
                                   group_pending=cases[len(native)+case_id]['pending']))
    assert all(slots == set(range(64)) for slots in observed_bits.values())
    selection = json.loads(read('selection.json'))
    write('priority.csv', [dict(function='radix_tree_tag_get', wk_run=selection['wk_run'],
                               cause=selection['blocker']['cause'], state=selection['blocker']['state'],
                               trace_root=selection['trace_root']['function'], busybox_root_events=selection['trace_root']['events'],
                               caller_path=' -> '.join(selection['path']), overlapping_blocked_paths=selection['blocker']['functions'],
                               previous_measured_readmes=len(selection['previous_measured_readmes']),
                               question='resume tagged-pointer descent after tag and retry tests', raw=str(args.raw))])
    write('measurements.csv', measurements)
    write('native.csv', native)
    write('cases.csv', cases)
    write('retry-exits.csv', retry_rows)
    write('tag-slots.csv', [dict(tag=tag, bit=bit, source_bit_test_observed=1) for tag, bits in observed_bits.items() for bit in sorted(bits)])
    write('boundaries.csv', [dict(phase=1, original_latch='47 / bb.7', original_header='28 / bb.5',
                                   condition='selected child tag is set and child is not retry marker 1026',
                                   saved='root; unsigned 64-bit index; unsigned tag; tagged child in node PHI; exit values',
                                   resume='test saved child low two bits; descend child only if internal',
                                   effects='no repeated root tag/head/max-index checks and no source writes')])
    context = json.loads(read('context.json'))
    write('context.csv', [dict(compiler='Clang/LLVM 18.1.3', target='BPF v3', image=context['image'],
                               image_sha256=context['image_sha256'], guest_version=read('compiled/version').strip(),
                               verifier='stock verifier analyses and budgets; existing dirty diagnostic image',
                               native_set='docs/native-set.md; existing BTQ lowering; no new operations',
                               full_image_admission_gain='unmeasured')])
    ir = read('native.ll')
    def body(name):
        begin = ir.index('define ', ir.index('@' + name)-100)
        return ir[begin:ir.index('\n}', begin)+2]
    assert body('radix_tag_native').count('btq') == 1 and '@native_read' not in body('radix_tag_native')
    assert 'btq' not in body('radix_tag_traced') and body('radix_tag_traced').count('@native_read') == 6
    write('coverage.csv', [dict(original_calls=len(native), observed_native_calls=len(native), compiled_comparisons=len(cases),
                                true_cases=sum(int(row['result']) for row in native),
                                false_cases=sum(not int(row['result']) for row in native),
                                minimum_height=min(int(row['height']) for row in native), maximum_height=max(int(row['height']) for row in native),
                                tag_indices=3, tested_tag_bits=192, retry_exit_cases=len(retry_rows),
                                maximum_reads=max(int(row['reads']) for row in native),
                                ordered_reads=sum(int(row['reads']) for row in cases),
                                pending_returns=sum(int(row['pending']) for row in cases), errors=0)])
    write('inputs.csv', [dict(raw=str(args.preflight), role='single canonical leaf extraction and configured source IR', executed=0),
                         dict(raw=str(args.raw), role='uncut rejection; unchanged cut; original/observed native and actual BPF KVM entries', executed=3432)])
    write('preparation.csv', [dict(scope='native original', bit_test_assembly=1, observation_calls=0,
                                    target='x86_64; original canonical body', warning=''),
                              dict(scope='native observation', bit_test_assembly=0, observation_calls=6,
                                    target='x86_64; imported existing lowered body',
                                    warning='LLVM reports different input module triples/layouts; checked source field offsets agree'),
                              dict(scope='neighbor-slot report assertion', bit_test_assembly=0, observation_calls=0,
                                    target='report only; original/BPF execution unchanged',
                                    warning='first extract expected queried bit in tag word; repaired to selected key bit'),
                              dict(scope='assembly plugin description', bit_test_assembly=1, observation_calls=0,
                                    target='one existing BTQ lowered; unmapped=0',
                                    warning='archived scope string inherited PAUSE wording; committed runner label corrected')])


if __name__ == '__main__':
    main()
