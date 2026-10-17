#!/usr/bin/env python3
"""Extract standalone reverse-scan execution and original limit failure."""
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
    parser.add_argument('--failed', type=Path, nargs='*', default=[])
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
    assert len(native) == 696 and len(cases) == 1392
    assert rows('compiled/verdict.csv') == [dict(cases=str(len(cases)), admitted='2', errors='0')]
    lines = read('native/oracle.txt').splitlines()
    assert len(lines) == len(native)
    for original, line in zip(native, lines):
        words = list(map(int, line.split()))
        ident, result, count = words[:3]
        indices, values = words[3::2], words[4::2]
        assert ident == int(original['id']) and len(indices) == len(values) == count == int(original['reads'])
        assert original['result'] == original['traced_result'] == original['model'] == str(result)
        assert original['errors'] == original['input_errors'] == '0'
        bits = int(original['bits'])
        expected = [] if bits == 0 else list(range((bits - 1)//64, (-1 if result == bits else result//64 - 1), -1))
        assert indices == expected
        original.update(backedges=max(count - 1, 0), returns_extent=int(result == bits),
                        partial_word=int(bool(bits % 64)))
    for row in cases:
        original = native[int(row['id'])]
        assert all(row[key] == original[key] for key in ('bits','pattern','position','result','reads'))
        assert row['result'] == row['oracle']
        assert all(int(value) == 0 for key, value in row.items() if key.endswith('_errors'))
        assert int(row['pending']) == original['backedges']//int(row['quantum'])
        assert int(row['calls']) == int(row['pending']) + 3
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
        independent = int("('bitmap_step') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and independent and cuts == 1 and remaining == 0
        else:
            assert admission['rc'] == '-7' and 'Processed 1000001 insn' in log
        measurements.append(dict(quantum=q, load_rc=admission['rc'], instructions=admission['instructions'],
                                 jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                                 record_cells=cells, record_bytes=size, spills=spills, source_loops=loops,
                                 remaining_loops=remaining, cuts=cuts, processed=stats[0], limit=stats[1],
                                 total_states=stats[3], peak_states=stats[4], independently_verified_step=independent,
                                 independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                                 cases=len(selected), reads=sum(int(row['reads']) for row in selected),
                                 pending=sum(int(row['pending']) for row in selected),
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0, rejection='Processed 1000001 insn' if not q else '', raw=str(args.raw)))
    shape = read('shape-1.log').splitlines()
    write('boundaries.csv', [dict(latch=fields[1], header=fields[2], phase=1,
                                   after='zero-word test; decrement index; set next mask to all ones',
                                   raw=str(args.raw)) for line in shape
                             if len(fields := line.split(',')) == 3 and fields[0] == 'source_edge'])
    selection = json.loads(read('selection.json'))['row']
    write('priority.csv', [dict(selection, wk_run='wk-20261012T212637Z',
                               direct_BusyBox_event_required=0, selection='closure callee; next layer assumes top three admission',
                               question='standalone unsigned-64-bit reverse scan', raw=str(args.raw))])
    write('measurements.csv', measurements)
    write('native.csv', native)
    write('cases.csv', cases)
    write('coverage.csv', [dict(native_cases=len(native), compiled_comparisons=len(cases),
                                zero_size=sum(int(row['bits']) == 0 for row in native),
                                empty_result=sum(row['returns_extent'] for row in native),
                                partial_words=sum(row['partial_word'] for row in native),
                                padding_patterns=sum(int(row['pattern']) in (8,9) and bool(row['partial_word']) for row in native),
                                single_set_bits=sum(int(row['pattern']) == 10 for row in native),
                                maximum_bits=max(int(row['bits']) for row in native),
                                source_extent_width=64, errors=0)])
    attempts = []
    for folder in args.failed:
        if (folder/'compiled/admission.csv.gz').exists():
            for row in rows('compiled/admission.csv', folder):
                log = read(f"compiled/{row['quantum']}-verifier.log", folder)
                stats = re.findall(r'processed (\d+) insns \(limit (\d+)\)', log)[-1]
                attempts.append(dict(raw=str(folder), stage='separate native completes; source BPF entries unrun',
                                     host_rc=0, guests=2, compiled_comparisons=0, errors='load refusal',
                                     quantum=row['quantum'], load_rc=row['rc'], processed=stats[0], limit=stats[1],
                                     reason='instruction limit' if row['quantum'] == '0' else 'private reader loses checked index'))
            continue
        logs = sorted(folder.glob('*.log.gz'), key=lambda path:path.stat().st_mtime)
        last = next((path for path in reversed(logs) if path.name != 'failure.log.gz'), None)
        command = json.loads(gzip.decompress(last.read_bytes()).splitlines()[0])
        attempts.append(dict(raw=str(folder), stage=last.name, host_rc=command['rc'],
                             guests=0, compiled_comparisons=0, errors='setup failure',
                             reason='malformed fixture declaration' if command['rc'] else 'retired old compiler snapshot'))
    attempts.append(dict(raw=str(args.raw), stage='compiled KVM; checked reuse of separate native oracle', host_rc=0,
                         guests=1 if (args.raw/'native-reuse.json.gz').exists() else 2,
                         compiled_comparisons=len(cases), errors=0,
                         quantum=';'.join(str(row['quantum']) for row in measurements),
                         load_rc=';'.join(row['load_rc'] for row in measurements),
                         processed=';'.join(row['processed'] for row in measurements), limit='1000000',
                         reason='uncut limit refusal; returning forms admit and execute'))
    attempts = [dict(row, **{key:row.get(key, 'unrun') for key in ('quantum','load_rc','processed','limit')}) for row in attempts]
    write('attempts.csv', attempts)
    for folder in [args.raw, *args.failed]:
        (folder/'extract.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    print(json.dumps(dict(native_cases=len(native), compiled_comparisons=len(cases),
                          reads=sum(int(row['reads']) for row in cases), measurements=measurements), indent=2))


if __name__ == '__main__':
    main()
