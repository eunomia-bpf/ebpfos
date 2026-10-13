#!/usr/bin/env python3
"""Extract bounded length exits, full-width counts and returning-edge evidence."""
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
        return gzip.decompress((args.raw/(name+'.gz')).read_bytes()).decode()

    def rows(name):
        return list(csv.DictReader(io.StringIO(read(name))))

    def write(name, data):
        with (args.out/name).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out/name).stat().st_size <= 1000000

    assert read('native/control.rc').strip() == read('compiled/control.rc').strip() == '0'
    native, cases = rows('native/cases.csv'), rows('compiled/cases.csv')
    assert len(native) == 753 and len(cases) == 1506
    assert rows('compiled/verdict.csv') == [dict(cases='1506', admitted='2', errors='0')]
    for original in native:
        assert original['result'] == original['model'] == original['traced_result']
        assert original['errors'] == original['input_errors'] == '0'
        count, result, reads = (int(original[k]) for k in ('count', 'result', 'reads'))
        assert result <= count and reads == (result+1 if result < count else count)
    for result in cases:
        original = native[int(result['id'])]
        assert result['result'] == result['oracle'] == original['result']
        assert result['reads'] == original['reads']
        assert all(int(value) == 0 for key, value in result.items() if key.endswith('_errors'))
        assert int(result['calls']) == int(result['pending']) + 3
        assert int(result['pending']) == max(0, int(result['reads'])-1)//int(result['quantum'])
    measurements = []
    for admission in rows('compiled/admission.csv'):
        q = int(admission['quantum'])
        log = read(f'compiled/{q}-verifier.log')
        stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', log)[-1]
        assert stats[1] == '1000000'
        shape = read(f'shape-{q}.log').splitlines()
        at = shape.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
        cells, size, loops, remaining, cuts, spills = map(int, shape[at+1].split(','))
        selected = [row for row in cases if int(row['quantum']) == q]
        independent = int("('length_step') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and independent and cuts == 1 and remaining == 0
            assert (cells, size, spills) == (16, 128, 10)
        else:
            assert admission['rc'] == '-7' and 'The sequence of 8193 jumps is too complex.' in log
        measurements.append(dict(quantum=q, load_rc=admission['rc'], instructions=admission['instructions'],
                                 jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                                 record_cells=cells, record_bytes=size, spills=spills, source_loops=loops,
                                 remaining_loops=remaining, cuts=cuts, processed=stats[0], limit=stats[1],
                                 total_states=stats[3], peak_states=stats[4], independently_verified_step=independent,
                                 independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                                 cases=len(selected), reads=sum(int(row['reads']) for row in selected),
                                 pending=sum(int(row['pending']) for row in selected),
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0, rejection='8193 jumps too complex' if not q else '', raw=str(args.raw)))
    for line in read('native/oracle.txt').splitlines():
        words = list(map(int, line.split()))
        case_id, result, events = words[:3]
        assert len(words) == 3+events*2
        original = native[case_id]
        assert result == int(original['result']) and events == int(original['reads'])
        count, start = int(original['count']), int(original['start'])
        for index, (offset, value) in enumerate(zip(words[3::2], words[4::2])):
            assert offset == start+index and 0 <= value < 256 and index < count
            assert value != 0 or (index == events-1 and result < count)
    selection = json.loads(read('selection.json'))
    assert selection['wk_run'] == 'wk-20261013T025513Z'
    assert selection['per_function']['own_body_verdict'] == 'rejected'
    assert selection['blocker']['cause'].startswith('verifier_limit:')
    write('priority.csv', [dict(function='strnlen', wk_run=selection['wk_run'],
                               cause=selection['blocker']['cause'], state=selection['blocker']['state'],
                               trace_root=selection['trace_root']['function'], busybox_root_events=selection['trace_root']['events'],
                               caller_path=' -> '.join(selection['path']), overlapping_blocked_paths=selection['blocker']['functions'],
                               previous_measured_readmes=len(selection['previous_measured_readmes']),
                               question='preserve NUL/count exits and full-width scalar length across resumption', raw=str(args.raw))])
    write('measurements.csv', measurements)
    write('native.csv', native)
    write('cases.csv', cases)
    write('wide-counts.csv', [dict(quantum=row['quantum'], id=row['id'], count=row['count'],
                                  result=row['result'], reads=row['reads'], pending=row['pending'], errors=0)
                              for row in cases if int(row['count']) > 0xffffffff])
    write('exits.csv', [dict(quantum=q, exit_kind=kind, cases=len(selected),
                             reads=sum(int(row['reads']) for row in selected),
                             pending=sum(int(row['pending']) for row in selected), errors=0)
                        for q in (1, 16) for kind in ('zero_count', 'nul', 'count_exhausted')
                        for selected in [[row for row in cases if int(row['quantum']) == q and
                                          ('zero_count' if int(row['count']) == 0 else
                                           'nul' if int(row['result']) < int(row['count']) else 'count_exhausted') == kind]]])
    write('boundaries.csv', [dict(phase=1, original_latch='11 / bb.3', original_header='6 / bb.2',
                                   condition='read byte is nonzero and decremented remaining count is nonzero',
                                   saved='original pointer; computed original end; next byte pointer; positive remaining count; exit PHI',
                                   resume='load the next byte at the original header without repeating the initial count test',
                                   effects='last counted nonzero byte completes in same entry; no extra byte read')])
    context = json.loads(read('context.json'))
    assert json.loads(read('native-command.json'))['image_sha256'] == context['image_sha256']
    resumed = (args.raw/'resume.json.gz').exists()
    compiled_command = 'compiled-resume-command.json' if resumed else 'compiled-command.json'
    assert json.loads(read(compiled_command))['image_sha256'] == context['image_sha256']
    write('context.csv', [dict(compiler='Clang/LLVM 18.1.3', target='BPF v3', image=context['image'],
                               image_sha256=context['image_sha256'], guest_version=read('compiled/version').strip(),
                               verifier='stock verifier analyses and budgets; existing dirty diagnostic image',
                               native_set='docs/native-set.md; no new operations', wk_selection='latest completed 025513Z',
                               full_image_admission_gain='unmeasured')])
    write('coverage.csv', [dict(original_calls=len(native), observed_native_calls=len(native), compiled_comparisons=len(cases),
                                nul_exit_cases=sum(int(row['result']) < int(row['count']) for row in native),
                                count_exit_cases=sum(int(row['result']) == int(row['count']) for row in native),
                                zero_count_cases=sum(int(row['count']) == 0 for row in native),
                                counts_over_u32=sum(int(row['count']) > 0xffffffff for row in native),
                                maximum_count=max(int(row['count']) for row in native),
                                nonzero_byte_values=255, maximum_reads=max(int(row['reads']) for row in native),
                                ordered_reads=sum(int(row['reads']) for row in cases),
                                pending_returns=sum(int(row['pending']) for row in cases), errors=0)])
    write('inputs.csv', [dict(raw=str(args.preflight), role='single canonical leaf extraction and configured source IR', executed=0),
                         dict(raw=str(args.raw), role='original and observed native KVM; saved-object compiled KVM after host interruption', executed=1506)])
    attempts = [dict(stage='initial host orchestration', native_verdict=0,
                               compiled_verdict='not exported', source_changed=0,
                               scope='native completed; compiled orchestration stopped; partial serial retained'),
                          dict(stage='saved-object compiled resume', native_verdict='reuse completed original run',
                               compiled_verdict=0, source_changed=0,
                               scope='same saved control/BPF objects and image; actual compiled entries; zero errors')]
    if not resumed:
        attempts = [dict(stage='original and compiled guests', native_verdict=0, compiled_verdict=0,
                         source_changed=0, scope='complete separate native and compiled KVM runs')]
    write('attempts.csv', attempts)


if __name__ == '__main__':
    main()
