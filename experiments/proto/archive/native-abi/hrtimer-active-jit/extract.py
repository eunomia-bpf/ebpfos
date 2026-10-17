#!/usr/bin/env python3
"""Read completed timer schedules, stopped loads and actual entry executions."""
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
    parser.add_argument('--failed', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()

    def read(name, folder=args.raw):
        return gzip.decompress((folder / (name + '.gz')).read_bytes()).decode()

    def rows(name, folder=args.raw):
        return list(csv.DictReader(io.StringIO(read(name, folder))))

    def write(name, data):
        with (args.out / name).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out / name).stat().st_size <= 1000000

    assert read('native/control.rc').strip() == read('compiled/control.rc').strip() == '0'
    native, cases = rows('native/cases.csv'), rows('compiled/cases.csv')
    assert len(native) == 40 and len(cases) == 80
    assert rows('compiled/verdict.csv') == [dict(cases='80', admitted='2', errors='0')]
    for original in native:
        assert original['result'] == original['expected'] and original['errors'] == '0'
        assert original['final_original'] == original['final_model']
        assert int(original['final_differs']) == int(original['kind'] == '6')
    for result in cases:
        original = native[int(result['id'])]
        assert result['result'] == result['oracle'] == original['result']
        assert result['reads'] == original['reads']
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
        independent = int("('timer_step') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and independent and cuts == 2 and remaining == 0
        else:
            assert admission['rc'] == '-22' and 'infinite loop detected' in log
        measurements.append(dict(quantum=q, load_rc=admission['rc'], instructions=admission['instructions'],
                                 jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                                 record_cells=cells, record_bytes=size, spills=spills, source_loops=loops,
                                 remaining_loops=remaining, cuts=cuts, processed=stats[0], limit=stats[1],
                                 total_states=stats[3], peak_states=stats[4], independently_verified_step=independent,
                                 independently_verified_group=int("('hrtimer_group_16') is safe for any args" in log),
                                 cases=len(selected), reads=sum(int(row['reads']) for row in selected),
                                 pending=sum(int(row['pending']) for row in selected),
                                 phase1=sum(int(row['phase1']) for row in selected),
                                 phase2=sum(int(row['phase2']) for row in selected),
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0, rejection='infinite loop detected' if not q else '', raw=str(args.raw)))
    odd = rows('compiled/permanent-odd.csv')
    assert len(odd) == 2
    for row in odd:
        q = int(row['quantum'])
        assert row['groups'] == '64' and row['status'] == '0' and row['phase'] == '2'
        assert row['result_untouched'] == '1' and row['errors'] == '0'
        assert int(row['sequence_reads']) == 64 * q + 1 and int(row['reads']) == 64 * q + 2
    attempts = []
    for folder, scope in ((args.failed, 'first adapter; native completes; BPF source entries unrun'),
                          (args.raw, 'six constant field reads; native reused; actual JIT execution')):
        for row in rows('compiled/admission.csv', folder):
            q = int(row['quantum'])
            log = read(f'compiled/{q}-verifier.log', folder)
            stats = re.findall(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)', log)[-1]
            reason = ('infinite loop detected' if not q else
                      'map pointer plus unbounded address register' if folder == args.failed else '')
            attempts.append(dict(raw=str(folder), scope=scope, quantum=q, load_rc=row['rc'],
                                 processed=stats[0], limit=stats[1], total_states=stats[2],
                                 executed_cases=40 if folder == args.raw and q else 0, reason=reason))
    selection = json.loads(read('selection.json'))
    write('priority.csv', [dict(function='hrtimer_active', wk_run=selection['wk_run'],
                               cause=selection['blocker']['cause'], state=selection['blocker']['state'],
                               busybox_events=selection['busybox']['events'], blocked_paths=selection['blocker']['functions'],
                               previous_measured_readmes=len(selection['previous_measured_readmes']),
                               question='execute admitted timer steps; preserve both retry paths', raw=str(args.raw))])
    write('measurements.csv', measurements)
    write('native.csv', native)
    write('cases.csv', cases)
    write('permanent-odd.csv', odd)
    write('attempts.csv', attempts)
    preflight = Path(json.loads(read('context.json'))['source']).parent
    write('inputs.csv', [dict(raw=str(preflight), function='hrtimer_active',
                              source_bytes=len(gzip.decompress((preflight / 'source.bc.gz').read_bytes())),
                              lowered_bytes=len(gzip.decompress((preflight / 'lowered.bc.gz').read_bytes())),
                              lowering_rc=json.loads(gzip.decompress((preflight / 'assembly.log.gz').read_bytes()).splitlines()[0])['rc'],
                              kvm_execution='unrun; host preparation only')])
    for folder in (args.raw, args.failed):
        (folder / 'extract.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    print(json.dumps(dict(native_schedules=len(native), original_stable_calls=len(native)*2,
                          compiled_comparisons=len(cases), reads=sum(int(row['reads']) for row in cases),
                          pending=sum(int(row['pending']) for row in cases), measurements=measurements), indent=2))


if __name__ == '__main__':
    main()
