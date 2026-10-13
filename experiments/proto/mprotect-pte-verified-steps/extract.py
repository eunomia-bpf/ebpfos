#!/usr/bin/env python3
"""Extract exact folio/PTE reads, comparison-policy effects and admission."""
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
    parser.add_argument('--retry', type=Path)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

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

    for mode in ('native', 'compiled'):
        assert read(mode + '/control.rc').strip() == '0'
    native, cases = rows('native/cases.csv'), rows('compiled/cases.csv')
    assert len(cases) == len(native) * 2
    assert rows('compiled/verdict.csv') == [dict(cases=str(len(cases)), errors='0')]
    lines = read('native/oracle.txt').splitlines()
    assert len(lines) == len(native)
    for original, line in zip(native, lines):
        words = list(map(int, line.split()))
        ident, result, count = words[:3]
        trace = list(zip(words[3::3], words[4::3], words[5::3]))
        assert ident == int(original['id']) and len(trace) == count == int(original['reads'])
        assert result == int(original['result']) == int(original['traced_result']) == int(original['expected'])
        assert original['errors'] == original['input_errors'] == '0'
        mode = int(original['folio'])
        if mode == 0:
            assert result == 1 and trace == []
            pte_reads = []
        elif mode == 1:
            assert result == 1 and trace == [(0, 8, 0)]
            pte_reads = []
        else:
            assert trace[:4] == [(0, 8, 64), ((1 << 64) - 1, 776, (-int(original['pfn']) * 64) & ((1 << 64) - 1)),
                                 (0, 8, 64), (64, 8, int(original['order']))]
            pte_reads = trace[4:]
            extent = min(int(original['maximum']), (1 << int(original['order'])) - int(original['offset']))
            assert len(pte_reads) == max(result - 1, 0) + int(result < extent)
            for index, event in enumerate(pte_reads):
                assert event[:2] == (4096 + 8 * (int(original['start']) + index + 1), 8)
        original.update(pte_reads=len(pte_reads), backedges=max(len(pte_reads) - 1, 0))
    for result in cases:
        original = native[int(result['id'])]
        assert all(result[field] == original[field] for field in ('order','offset','start','maximum','pattern','kind','pfn','flags','folio','result','reads'))
        assert result['result'] == result['oracle']
        assert all(int(value) == 0 for key, value in result.items() if key.endswith('_errors'))
        assert int(result['pending']) == original['backedges'] // int(result['quantum'])
        assert int(result['calls']) == int(result['pending']) + 3
    policies = {}
    keys = ('order','offset','start','maximum','pattern','kind','pfn','folio')
    for original in native:
        policies.setdefault(tuple(original[key] for key in keys), {})[int(original['flags'])] = original
    examples = []
    for key, group in policies.items():
        if 0 not in group or 2 not in group:
            continue
        assert group[0]['result'] == group[2]['result'] and group[0]['reads'] == group[2]['reads']
        if len({row['result'] for row in group.values()}) > 1:
            examples.append(dict(zip(keys, key), ignore_result=group[0]['result'], respect_dirty_result=group[1]['result'],
                                 respect_write_result=group[4]['result'], respect_both_result=group[5]['result']))
    assert examples
    write('policy-examples.csv', examples)
    measured, boundaries = [], []
    retry = {}
    if args.retry:
        assert read('compiled/control.rc', args.retry).strip() == '0'
        assert gzip.decompress((args.raw / '0.o.gz').read_bytes()) == gzip.decompress((args.retry / '0.o.gz').read_bytes())
        assert json.loads(read('compiled-command.json'))['image_sha256'] == json.loads(read('compiled-command.json', args.retry))['image_sha256']
        retry = {int(row['quantum']): row for row in rows('compiled/admission.csv', args.retry)}
    for initial in rows('compiled/admission.csv'):
        quantum = int(initial['quantum'])
        initial_log = read(f'compiled/{quantum}-verifier.log')
        actual = retry.get(quantum, initial)
        folder = args.retry if quantum in retry else args.raw
        log = read(f'compiled/{quantum}-verifier.log', folder)
        stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', log)[-1]
        assert stats[1] == '1000000'
        shape = read(f'shape-{quantum}.log').splitlines()
        at = shape.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
        cells, size, loops, remaining, cuts, spills = map(int, shape[at + 1].split(','))
        selected = [row for row in cases if int(row['quantum']) == quantum]
        independent = int("('lookup_step') is safe for any args" in log)
        if quantum:
            assert actual['rc'] == '0' and independent and remaining == 0 and cuts == 1
        else:
            assert actual['rc'] == '-7' and 'The sequence of 8193 jumps is too complex.' in log
            initial_stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)', initial_log)[-1]
            assert initial_stats == stats
        measured.append(dict(quantum=quantum, load_rc=actual['rc'], initial_load_rc=initial['rc'], initial_log_bytes=len(initial_log.encode()),
                             instructions=actual['instructions'], jit_bytes=actual['jit_bytes'], map_bytes=actual['map_bytes'],
                             record_cells=cells, record_bytes=size, spills=spills, source_loops=loops, remaining_loops=remaining, cuts=cuts,
                             processed=stats[0], limit=stats[1], total_states=stats[3], peak_states=stats[4],
                             independently_verified_step=independent, independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                             cases=len(selected), reads=sum(int(row['reads']) for row in selected), pending=sum(int(row['pending']) for row in selected),
                             maximum_pending=max([int(row['pending']) for row in selected] or [0]), errors=0,
                             rejection='The sequence of 8193 jumps is too complex.' if not quantum else '',raw=str(folder)))
        if quantum == 1:
            boundaries = [dict(phase=fields[1], header=fields[2]) for line in shape
                          if len(fields := line.split(',')) == 3 and fields[0] == 'phase']
    selection = json.loads(read('selection.json'))
    write('priority.csv', [dict(function=selection['per_function']['function'], wk_run=selection['wk_run'],
                               wk_compiled=int(selection['per_function']['compiled']), wk_admitted=int(selection['per_function']['admitted']),
                               wk_check_state=selection['blocker']['state'],cause=selection['blocker']['cause'],
                               busybox_executed_events=selection['busybox']['events'],busybox_blocked_paths=selection['blocker']['functions'],
                               source=selection['busybox']['source'],previous_measured_readmes=len(selection['previous_measured_readmes']),raw=str(args.raw))])
    write('measurements.csv', measured)
    write('boundaries.csv', boundaries)
    write('native.csv', native)
    write('cases.csv', [{key: row[key] for key in ('quantum','id','flags','folio','result','oracle','reads','calls','pending','trace_errors',
                                                'input_errors','result_errors','read_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')}
                        for row in cases])
    initial_negative = next(row['rc'] for row in rows('compiled/admission.csv') if row['quantum'] == '0')
    attempts = [dict(raw=str(args.raw), scope='separate original-native and compiled execution',native_rc=0,compiled_rc=0,
                     negative_load_rc=initial_negative,accepted_forms=2,comparisons=len(cases),errors=0)]
    if args.retry:
        attempts.append(dict(raw=str(args.retry),scope='same uncut object; compact statistics; no source entry execution',native_rc='unrun',compiled_rc=0,
                             negative_load_rc='-7',accepted_forms=0,comparisons=0,errors=0))
    write('attempts.csv', attempts)
    (args.raw / 'extract.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    print(json.dumps(dict(native_requests=len(native),compiled_comparisons=len(cases),reads=sum(int(row['reads']) for row in cases),
                          pending=sum(int(row['pending']) for row in cases),policy_examples=len(examples),errors=0,measurements=measured),indent=2))


if __name__ == '__main__':
    main()
