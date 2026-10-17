#!/usr/bin/env python3
"""Reconstruct source tree/word/byte reads and extract admitted step results."""
import argparse
import csv
import gzip
import io
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE, ROW, STRIDE = 0x100000000, 256, 256
NODE, NAME, LENGTH, LEFT, RIGHT = 128, 152, 163, 144, 136

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--failed', type=Path, nargs='*', default=[])
    parser.add_argument('--preflight', type=Path, default=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())/'results/proto-proc-subdir-20261013-preflight')
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()

    def read(name, folder=args.raw):
        return gzip.decompress((folder/(name+'.gz')).read_bytes()).decode()

    def rows(name, folder=args.raw):
        return list(csv.DictReader(io.StringIO(read(name, folder))))

    def write(name, data):
        with (args.out/name).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out/name).stat().st_size <= 1000000

    assert read('native/control.rc').strip() == read('compiled/control.rc').strip() == '0'
    native, cases = rows('native/cases.csv'), rows('compiled/cases.csv')
    assert len(native) == 699 and len(cases) == 1398
    assert rows('compiled/verdict.csv') == [dict(cases='1398', admitted='2', errors='0')]
    lines = read('native/oracle.txt').splitlines()
    assert len(lines) == len(native)
    for original, line in zip(native, lines):
        words = list(map(int, line.split()))
        ident, result, count = words[:3]
        trace = list(zip(words[3::3], words[4::3], words[5::3]))
        assert len(trace) == count == int(original['events'])
        assert ident == int(original['id']) and str(result) == original['result'] == original['traced'] == original['expected']
        assert original['errors'] == original['input_errors'] == '0'
        length = int(original['length'])
        at, tree_edges, word_edges, byte_edges, visits, comparisons = 0, 0, 0, 0, 0, 0
        word_pairs, byte_pairs, word_mismatches, skipped_names = 0, 0, 0, 0
        next_node = None
        while at < count:
            field = trace[at]
            at += 1
            assert field[1] == 2 and field[0] >= ROW+LENGTH
            position = (field[0]-ROW-LENGTH)//STRIDE
            entry = BASE+ROW+position*STRIDE
            assert field[0] == entry-BASE+LENGTH and position < int(original['nodes'])
            if next_node is not None:
                assert entry+NODE == next_node
            visits += 1
            if length < field[2]:
                comparison = -1
                skipped_names += 1
            elif length > field[2]:
                comparison = 1
                skipped_names += 1
            else:
                comparisons += 1
                name_event = trace[at]
                at += 1
                assert name_event[:2] == (entry-BASE+NAME, 528)
                right, left, remaining, comparison = name_event[2], None, length, 0
                while remaining >= 8:
                    a,b = trace[at:at+2]
                    at += 2
                    if left is None:
                        left = a[0]+BASE
                    assert a[:2] == (left-BASE,16) and b[:2] == (right-BASE,16)
                    word_pairs += 1
                    if a[2] != b[2]:
                        word_mismatches += 1
                        break
                    left += 8
                    right += 8
                    remaining -= 8
                    word_edges += int(remaining >= 8)
                while remaining:
                    a,b = trace[at:at+2]
                    at += 2
                    if left is None:
                        left = a[0]+BASE
                    assert a[:2] == (left-BASE,2) and b[:2] == (right-BASE,2)
                    byte_pairs += 1
                    comparison = a[2]-b[2]
                    if comparison:
                        break
                    left += 1
                    right += 1
                    remaining -= 1
                    byte_edges += int(remaining != 0)
            if comparison == 0:
                assert result == entry and at == count
                break
            link = trace[at]
            at += 1
            assert link[:2] == (entry-BASE+(LEFT if comparison < 0 else RIGHT),528)
            next_node = link[2]
            tree_edges += int(next_node != 0)
            if not next_node:
                assert result == 0 and at == count
                break
        assert at == count and visits == int(original['visits'])
        if not visits:
            assert result == count == 0 and int(original['nodes']) == 0
        original.update(tree_backedges=tree_edges, word_backedges=word_edges, byte_backedges=byte_edges,
                        word_pairs=word_pairs, byte_pairs=byte_pairs, word_mismatches=word_mismatches,
                        name_comparisons=comparisons, length_only_visits=skipped_names)
    for row in cases:
        original = native[int(row['id'])]
        assert row['result'] == row['oracle'] == original['result'] and row['events'] == original['events']
        assert all(int(value) == 0 for key,value in row.items() if key.endswith('_errors'))
        edges = sum(original[key] for key in ('tree_backedges','word_backedges','byte_backedges'))
        assert int(row['pending']) == edges//int(row['quantum'])
        assert int(row['calls']) == int(row['pending'])+3
        if row['quantum'] == '1':
            assert [int(row['phase'+str(n)]) for n in range(1,4)] == [original[key] for key in ('tree_backedges','word_backedges','byte_backedges')]
        assert all(row['phase'+str(n)] == '0' for n in range(4,9))
    measurements = []
    for admission in rows('compiled/admission.csv'):
        q = int(admission['quantum'])
        log = read(f'compiled/{q}-verifier.log')
        stats = re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]
        assert stats[1] == '1000000'
        shape = read(f'shape-{q}.log').splitlines()
        at = shape.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
        cells,size,loops,remaining,cuts,spills = map(int,shape[at+1].split(','))
        selected = [row for row in cases if int(row['quantum']) == q]
        independent = int("('proc_subdir_step') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and independent and remaining == 0 and cuts == 3
        else:
            assert admission['rc'] != '0'
        reason = next((text for text in ('infinite loop detected','The sequence of 8193 jumps is too complex.','Processed 1000001 insn') if text in log),'')
        measurements.append(dict(quantum=q,load_rc=admission['rc'],instructions=admission['instructions'],
                                 jit_bytes=admission['jit_bytes'],map_bytes=admission['map_bytes'],
                                 record_cells=cells,record_bytes=size,spills=spills,source_loops=loops,
                                 remaining_loops=remaining,cuts=cuts,processed=stats[0],limit=stats[1],
                                 total_states=stats[3],peak_states=stats[4],independently_verified_step=independent,
                                 independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                                 cases=len(selected),events=sum(int(row['events']) for row in selected),
                                 pending=sum(int(row['pending']) for row in selected),
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0,rejection=reason,raw=str(args.raw)))
    shape = read('shape-1.log').splitlines()
    phases = {fields[2]:fields[1] for line in shape if len(fields := line.split(',')) == 3 and fields[0] == 'phase'}
    boundaries = [dict(phase=phases[fields[2]],latch=fields[1],header=fields[2],raw=str(args.raw)) for line in shape
                  if len(fields := line.split(',')) == 3 and fields[0] == 'source_edge']
    assert len(boundaries) == 3
    write('boundaries.csv',boundaries)
    selection = json.loads(read('selection.json'))
    write('priority.csv',[dict(function='pde_subdir_find',wk_run=selection['wk_run'],
                               cause=selection['blocker']['cause'],wk_state=selection['blocker']['state'],
                               overlapping_BusyBox_paths=selection['blocker']['functions'],
                               trace_root=selection['trace_root']['function'],trace_root_events=selection['trace_root']['events'],
                               path=' -> '.join(selection['path']),direct_callee_events='unmeasured',
                               previous_measured_readmes=len(selection['previous_measured_readmes']),raw=str(args.raw))])
    write('measurements.csv',measurements)
    write('native.csv',native)
    write('cases.csv',cases)
    write('coverage.csv',[dict(native_cases=len(native),compiled_comparisons=len(cases),
                               empty_trees=sum(int(row['nodes']) == 0 for row in native),
                               balanced_search_trees=sum(row['shape'] == '0' for row in native),
                               one_sided_search_trees=sum(row['shape'] != '0' for row in native),
                               zero_length=sum(row['length'] == '0' for row in native),
                               unsigned_max_length=sum(row['length'] == '4294967295' for row in native),
                               aliases=sum(int(row['alias']) >= 0 for row in native),
                               wide_word_pairs=sum(row['word_pairs'] for row in native),
                               byte_pairs=sum(row['byte_pairs'] for row in native),
                               mismatching_words=sum(row['word_mismatches'] for row in native),
                               length_only_visits=sum(row['length_only_visits'] for row in native),
                               maximum_nodes=max(int(row['nodes']) for row in native),
                               maximum_events=max(int(row['events']) for row in native),errors=0)])
    attempts = []
    for folder in args.failed:
        if (folder/'native/control.rc.gz').exists():
            prior = rows('native/cases.csv',folder)
            attempts.append(dict(raw=str(folder),stage='native observation capacity',native_rc=read('native/control.rc',folder).strip(),
                                 compiled_rc='unrun',native_cases=len(prior),comparisons=0,
                                 errors=sum(int(row['errors']) for row in prior),
                                 maximum_events=max(int(row['events']) for row in prior),reason='five traces exceed 4096 events; all source results match'))
        else:
            attempts.append(dict(raw=str(folder),stage='host setup',native_rc='unrun',compiled_rc='unrun',native_cases=0,
                                 comparisons=0,errors='setup failure',maximum_events=0,
                                 reason='controller snapshot absent' if not (folder/'control.cpp.gz').exists() else 'published WK archive retired'))
    attempts.append(dict(raw=str(args.raw),stage='separate native and compiled KVM',native_rc=0,compiled_rc=0,
                         native_cases=len(native),comparisons=len(cases),errors=0,
                         maximum_events=max(int(row['events']) for row in native),reason='trace capacity 8192; source and cut unchanged'))
    write('attempts.csv',attempts)
    preflight = args.preflight
    write('inputs.csv',[dict(raw=str(preflight),function='pde_subdir_find',
                             source_bytes=len(gzip.decompress((preflight/'source.bc.gz').read_bytes())),
                             extraction_rc=json.loads(gzip.decompress((preflight/'extraction.log.gz').read_bytes()).splitlines()[0])['rc'],
                             scope='host leaf extraction and layout inspection; no execution')])
    for folder in [args.raw,*args.failed,preflight]:
        (folder/'extract.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    print(json.dumps(dict(native_cases=len(native),compiled_comparisons=len(cases),
                          reads=sum(int(row['events']) for row in cases),measurements=measurements),indent=2))

if __name__ == '__main__':
    main()
