#!/usr/bin/env python3
"""Check the recorded Linux list/string walk and extract the two admitted forms."""
import argparse
import csv
import gzip
import io
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = 0x100000000
HEAD, TABLE, NEXT, ROW = 32, 64, 48, 64


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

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

    for mode in ('native', 'compiled'):
        assert read(mode + '/control.rc').strip() == '0'
    native, compiled = rows('native/cases.csv'), rows('compiled/cases.csv')
    assert len(compiled) == 2 * len(native)
    assert rows('compiled/verdict.csv') == [dict(cases=str(len(compiled)), admitted='2', errors='0')]
    traces = read('native/oracle.txt').splitlines()
    assert len(traces) == len(native)
    for row, line in zip(native, traces):
        words = list(map(int, line.split()))
        ident, result, count = words[:3]
        trace = list(zip(words[3::3], words[4::3], words[5::3]))
        assert len(trace) == count == int(row['events'])
        assert ident == int(row['id']) and result == int(row['result']) == int(row['traced']) == int(row['expected'])
        assert row['errors'] == row['input_errors'] == '0'
        nodes, selected = int(row['nodes']), int(row['selected'])
        expected_slot = HEAD if selected == 0 or nodes == 0 else TABLE + (nodes - 1 if selected < 0 else selected - 1) * ROW + NEXT
        assert result == BASE + expected_slot
        assert int(row['slot_value']) == (0 if selected < 0 else BASE + TABLE + selected * ROW)
        assert trace[0][0:2] == (HEAD, 528)
        node = trace[0][2]
        index, outer, inner, slot, visits = 1, 0, 0, BASE + HEAD, 0
        length = int(row['length'])
        while node:
            name_event = trace[index]
            index += 1
            assert name_event[:2] == (node - BASE, 528)
            name = name_event[2]
            remaining, left, equal = length, name, True
            right = None
            while remaining:
                a, b = trace[index:index + 2]
                index += 2
                assert a[:2] == (left - BASE, 2) and b[1] == 2
                if right is None:
                    right = b[0] + BASE
                assert b[0] == right - BASE
                if a[2] != b[2]:
                    equal = False
                    break
                if a[2] == 0:
                    break
                remaining -= 1
                left += 1
                right += 1
                inner += int(remaining != 0)
            visits += 1
            if equal:
                tail = trace[index]
                index += 1
                assert tail[:2] == (name - BASE + length, 2)
                if tail[2] == 0:
                    break
            next_event = trace[index]
            index += 1
            assert next_event[:2] == (node - BASE + NEXT, 528)
            slot, node = node + NEXT, next_event[2]
            outer += int(node != 0)
        assert index == count and result == slot
        assert visits == (nodes if selected < 0 else selected + 1)
        row.update(list_backedges=outer, string_backedges=inner)
    for row in compiled:
        original = native[int(row['id'])]
        assert row['result'] == row['oracle'] == original['result'] and row['events'] == original['events']
        assert all(int(value) == 0 for key, value in row.items() if key.endswith('_errors'))
        edges = int(original['list_backedges']) + int(original['string_backedges'])
        assert int(row['pending']) == edges // int(row['quantum'])
        assert int(row['calls']) == int(row['pending']) + 3
        if row['quantum'] == '1':
            assert row['phase1'] == str(original['list_backedges']) and row['phase2'] == str(original['string_backedges'])
    measurement, boundaries = [], []
    for admission in rows('compiled/admission.csv'):
        quantum = int(admission['quantum'])
        log = read(f'compiled/{quantum}-verifier.log')
        work = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', log)[-1]
        assert work[1] == '1000000'
        shape = read(f'shape-{quantum}.log').splitlines()
        at = shape.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
        cells, size, loops, remaining, cuts, spills = map(int, shape[at + 1].split(','))
        independent = int("('filesystem_lookup_step') is safe for any args" in log)
        if quantum:
            assert admission['rc'] == '0' and independent and remaining == 0
        else:
            assert admission['rc'] != '0' and 'infinite loop detected' in log
        cases = [r for r in compiled if int(r['quantum']) == quantum]
        measurement.append(dict(quantum=quantum, load_rc=admission['rc'], instructions=admission['instructions'],
                                jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'], record_cells=cells,
                                record_bytes=size, source_loops=loops, remaining_loops=remaining, cuts=cuts, spills=spills,
                                processed=work[0], limit=work[1], total_states=work[3], peak_states=work[4],
                                independently_verified_step=independent,
                                independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                                cases=len(cases), reads=sum(int(r['events']) for r in cases),
                                pending=sum(int(r['pending']) for r in cases),
                                maximum_pending=max([int(r['pending']) for r in cases] or [0]),
                                phase1=sum(int(r['phase1']) for r in cases), phase2=sum(int(r['phase2']) for r in cases),
                                errors=0, rejection=next((line for line in log.splitlines() if 'infinite loop detected' in line), ''), raw=str(args.raw)))
        if quantum == 1:
            boundaries = [dict(phase=fields[1], header=fields[2]) for line in shape
                          if len(fields := line.split(',')) == 3 and fields[0] == 'phase']
    selection = json.loads(read('selection.json'))
    selected = dict(function=selection['per_function']['function'], wk_run=selection['wk_run'],
                    wk_compiled=int(selection['per_function']['compiled']), wk_admitted=int(selection['per_function']['admitted']),
                    cause=selection['blocker']['cause'], busybox_blocked_paths=selection['blocker']['functions'],
                    busybox_executed_events=selection['busybox']['events'], source=selection['busybox']['source'],
                    previous_measured_readmes=len(selection['previous_measured_readmes']), raw=str(args.raw))
    assert selected['busybox_executed_events'] != '0' and selected['previous_measured_readmes'] == 0
    write('measurements.csv', measurement)
    write('cases.csv', compiled)
    write('native.csv', native)
    write('boundaries.csv', boundaries)
    write('priority.csv', [selected])
    write('attempts.csv', [dict(raw=str(args.raw), native_rc=0, compiled_rc=0, build_failures=0,
                              accepted_forms=2, uncut_rejected=1, errors=0)])
    (args.raw / 'extract.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    print(f'{len(native)} original-native requests; {len(compiled)} compiled comparisons; exact link slots and all reads match')
    print(json.dumps(measurement, indent=2))


if __name__ == '__main__':
    main()
