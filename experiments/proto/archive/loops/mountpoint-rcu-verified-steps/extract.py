#!/usr/bin/env python3
"""Extract returning mount walk/wait admission and separate-native comparisons."""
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
    assert len(native) == 322 and len(cases) == 644
    assert rows('compiled/verdict.csv') == [dict(cases='644', admitted='2', errors='0')]
    for original in native:
        assert original['result'] == original['expected'] and original['errors'] == original['original_errors'] == '0'
        assert int(original['writes']) == 3 * int(original['result'])
        assert int(original['sequence_reads']) == (int(original['hold']) + 1 if int(original['result']) else 0)
    for result in cases:
        original = native[int(result['id'])]
        assert result['result'] == result['oracle'] == original['result']
        assert result['events'] == original['events']
        assert all(int(value) == 0 for key, value in result.items() if key.endswith('_errors'))
        assert int(result['pending']) == int(result['phase1']) + int(result['phase2'])
        assert int(result['calls']) == int(result['pending']) + 3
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
        independent = int("('mountpoint_step') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and independent and cuts == 2 and remaining == 0
            assert (cells, size, spills) == (22, 176, 16)
        else:
            assert admission['rc'] == '-22' and 'infinite loop detected' in log
        writes = sum(int(native[int(row['id'])]['writes']) for row in selected)
        events = sum(int(row['events']) for row in selected)
        measurements.append(dict(quantum=q, load_rc=admission['rc'], instructions=admission['instructions'],
                                 jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                                 record_cells=cells, record_bytes=size, spills=spills, source_loops=loops,
                                 remaining_loops=remaining, cuts=cuts, processed=stats[0], limit=stats[1],
                                 total_states=stats[3], peak_states=stats[4], independently_verified_step=independent,
                                 independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                                 cases=len(selected), events=events, reads=events-writes, writes=writes,
                                 pending=sum(int(row['pending']) for row in selected),
                                 phase1=sum(int(row['phase1']) for row in selected),
                                 phase2=sum(int(row['phase2']) for row in selected),
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0, rejection='infinite loop detected at insn 79' if not q else '', raw=str(args.raw)))
    odd = rows('compiled/permanent-odd.csv')
    assert len(odd) == 2
    for row in odd:
        q = int(row['quantum'])
        assert row['groups'] == '64' and row['status'] == '0' and row['phase'] == '2'
        assert row['result_untouched'] == row['path_written'] == row['sequence_untouched'] == '1'
        assert row['errors'] == '0'
        assert int(row['sequence_reads']) == 64 * q + 1 and int(row['events']) == 64 * q + 7
    selection = json.loads(read('selection.json'))
    write('priority.csv', [dict(function='choose_mountpoint_rcu', wk_run=selection['wk_run'],
                               cause=selection['blocker']['cause'], state=selection['blocker']['state'],
                               trace_root=selection['trace_root']['function'], busybox_root_events=selection['trace_root']['events'],
                               caller_path=' -> '.join(selection['path']), overlapping_blocked_paths=selection['blocker']['functions'],
                               previous_measured_readmes=len(selection['previous_measured_readmes']),
                               question='preserve mount walk and path writes across odd-sequence resumption', raw=str(args.raw))])
    write('measurements.csv', measurements)
    write('native.csv', native)
    write('cases.csv', cases)
    write('permanent-odd.csv', odd)
    write('boundaries.csv', [dict(phase=1, original_latch='20 / bb.4', original_header='6 / bb.1',
                                   condition='child mountpoint equals parent mount root',
                                   saved='next mount; root/output pointers; root dentry address',
                                   resume='read next mount parent; repeat self-parent and root tests',
                                   output_effects='no path or sequence stores before this pending edge'),
                                dict(phase=2, original_latch='.preheader / bb.6', original_header='.preheader / bb.6',
                                     condition='reread dentry sequence is odd',
                                     saved='chosen parent/mountpoint; sequence address and latest value; outputs',
                                     resume='PAUSE lowering then reread the same sequence; do not repeat path stores',
                                     output_effects='two path stores already done; sequence output untouched')])
    write('coverage.csv', [dict(native_cases=len(native), compiled_comparisons=len(cases),
                                original_stable_calls=len(native), observed_native_calls=len(native),
                                true_cases=sum(int(row['result']) for row in native),
                                false_cases=sum(not int(row['result']) for row in native),
                                scheduled_wait_cases=sum(int(row['hold']) > 0 for row in native),
                                maximum_parent_depth=max(int(row['depth']) for row in native),
                                maximum_odd_sequence_reads=max(int(row['hold']) for row in native),
                                maximum_events=max(int(row['events']) for row in native),
                                ordered_events=sum(int(row['events']) for row in cases),
                                ordered_reads=sum(int(row['events'])-int(native[int(row['id'])]['writes']) for row in cases),
                                ordered_writes=sum(int(native[int(row['id'])]['writes']) for row in cases),
                                pending_returns=sum(int(row['pending']) for row in cases), errors=0)])
    context = json.loads(read('context.json'))
    write('inputs.csv', [dict(raw=str(args.preflight), role='single canonical leaf extraction and exact configured source IR', executed=0),
                         dict(raw=str(args.raw), role='unchanged cut; separate original/observed native KVM; admitted actual BPF entries', executed=644)])
    write('context.csv', [dict(compiler='Clang/LLVM 18.1.3', target='BPF v3', image=context['image'],
                               image_sha256=context['image_sha256'], guest_version=read('compiled/version').strip(),
                               verifier='stock verifier analyses and budgets; existing dirty diagnostic image',
                               native_set='docs/native-set.md; no new operations', full_image_admission_gain='unmeasured')])


if __name__ == '__main__':
    main()
