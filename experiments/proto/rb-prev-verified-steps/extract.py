#!/usr/bin/env python3
"""Extract predecessor results, source back edges and saved loop phases."""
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
    assert len(native) == 5092 and len(cases) == 10184
    assert rows('compiled/verdict.csv') == [dict(cases='10184', admitted='2', errors='0')]
    for original in native:
        assert original['result'] == original['model'] == original['traced_result']
        assert original['errors'] == original['input_errors'] == '0'
        assert int(original['descend_edges']) == 0 or int(original['ascend_edges']) == 0
        if original['empty'] == '1':
            assert original['result'] == '0' and original['reads'] == '1'
    for result in cases:
        original = native[int(result['id'])]
        assert result['result'] == result['oracle'] == original['result']
        assert result['reads'] == original['reads']
        assert all(int(value) == 0 for key, value in result.items() if key.endswith('_errors'))
        assert int(result['calls']) == int(result['pending']) + 3
        assert int(result['phase1']) == int(original['descend_edges'])//int(result['quantum'])
        assert int(result['phase2']) == int(original['ascend_edges'])//int(result['quantum'])
        assert int(result['pending']) == int(result['phase1'])+int(result['phase2'])
    parent_tags = set()
    for line in read('native/oracle.txt').splitlines():
        words = list(map(int, line.split()))
        case_id, result, events = words[:3]
        assert len(words) == 3+events*3
        original = native[case_id]
        assert result == int(original['result']) and events == int(original['reads'])
        for offset, flags, value in zip(words[3::3], words[4::3], words[5::3]):
            node, field = divmod(offset-64, 24)
            assert 0 <= node < int(original['nodes']) and field in (0, 8, 16)
            assert flags == (1040 if field == 0 else 528)
            if field == 0 and original['empty'] == '0':
                parent_tags.add(value&3)
                assert value&3 == int(original['tag'])
        if original['empty'] == '1':
            assert words[3:] == [64+int(original['query'])*24, 1040, 0x100000000+64+int(original['query'])*24]
    assert parent_tags == {0, 1}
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
        independent = int("('predecessor_step') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and independent and cuts == 2 and remaining == 0
            assert (cells, size, spills) == (14, 112, 8)
        else:
            assert admission['rc'] == '-22' and 'infinite loop detected at insn 26' in log
        measurements.append(dict(quantum=q, load_rc=admission['rc'], instructions=admission['instructions'],
                                 jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                                 record_cells=cells, record_bytes=size, spills=spills, source_loops=loops,
                                 remaining_loops=remaining, cuts=cuts, processed=stats[0], limit=stats[1],
                                 total_states=stats[3], peak_states=stats[4], independently_verified_step=independent,
                                 independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                                 cases=len(selected), reads=sum(int(row['reads']) for row in selected),
                                 pending=sum(int(row['pending']) for row in selected),
                                 phase1=sum(int(row['phase1']) for row in selected), phase2=sum(int(row['phase2']) for row in selected),
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0, rejection='infinite loop detected at insn 26' if not q else '', raw=str(args.raw)))
    selection = json.loads(read('selection.json'))
    assert selection['per_function']['own_body_verdict'] == 'rejected'
    assert selection['blocker']['cause'].startswith('loop_bound:')
    write('priority.csv', [dict(function='rb_prev', wk_run=selection['wk_run'],
                               cause=selection['blocker']['cause'], state=selection['blocker']['state'],
                               trace_root=selection['trace_root']['function'], busybox_root_events=selection['trace_root']['events'],
                               caller_path=' -> '.join(selection['path']), overlapping_blocked_paths=selection['blocker']['functions'],
                               previous_measured_readmes=len(selection['previous_measured_readmes']),
                               question='preserve predecessor right descent and masked parent ascent across resumption', raw=str(args.raw))])
    write('measurements.csv', measurements)
    write('native.csv', native)
    # Fixture descriptors already live in native.csv; keep all result/error rows.
    descriptors = {'tree', 'kind', 'variant', 'tag', 'nodes', 'query', 'inorder_index', 'previous', 'empty'}
    write('cases.csv', [{key: value for key, value in row.items() if key not in descriptors} for row in cases])
    write('empty-nodes.csv', [dict(quantum=row['quantum'], id=row['id'], result=row['result'], reads=row['reads'],
                                  pending=row['pending'], marker_dominates_child_reads=1, errors=0)
                              for row in cases if native[int(row['id'])]['empty'] == '1'])
    write('boundaries.csv', [dict(phase=1, original_latch='.preheader1 / bb.2', original_header='.preheader1 / bb.2',
                                   condition='current left-subtree node has a non-NULL right child',
                                   saved='that right child as descending-node PHI input; argument and exit values',
                                   resume='load saved child right pointer; finish when NULL', effects='no repeated detached-node or initial left-child reads'),
                            dict(phase=2, original_latch='18 / bb.4', original_header='.preheader / bb.3',
                                 condition='masked parent is non-NULL and current node equals parent left child',
                                 saved='decoded parent as ascending-node PHI input; current-node reload and exit values',
                                 resume='read saved parent packed parent word; clear low two bits; test its parent',
                                 effects='no repeated initial guard/left-child read; no source writes')])
    context = json.loads(read('context.json'))
    for command in ('native-command.json', 'compiled-command.json'):
        assert json.loads(read(command))['image_sha256'] == context['image_sha256']
    write('context.csv', [dict(compiler='Clang/LLVM 18.1.3', target='BPF v3', image=context['image'],
                               image_sha256=context['image_sha256'], guest_version=read('compiled/version').strip(),
                               verifier='stock verifier analyses and budgets; existing dirty diagnostic image',
                               native_set='docs/native-set.md; no new operations', wk_selection='latest completed 025513Z',
                               full_image_admission_gain='unmeasured')])
    write('coverage.csv', [dict(original_calls=len(native), observed_native_calls=len(native), compiled_comparisons=len(cases),
                                nonnull_predecessors=sum(row['result'] != '0' for row in native),
                                null_predecessors=sum(row['result'] == '0' for row in native),
                                empty_marker_cases=sum(row['empty'] == '1' for row in native), parent_colors=2,
                                maximum_nodes=max(int(row['nodes']) for row in native),
                                maximum_reads=max(int(row['reads']) for row in native),
                                maximum_backedges=max(int(row['descend_edges'])+int(row['ascend_edges']) for row in native),
                                ordered_reads=sum(int(row['reads']) for row in cases),
                                pending_returns=sum(int(row['pending']) for row in cases), errors=0)])
    write('inputs.csv', [dict(raw=str(args.preflight), role='single canonical leaf extraction and configured source IR', executed=0),
                         dict(raw=str(args.raw), role='uncut rejection; unchanged cut; original/observed native and compiled KVM entries', executed=10184)])


if __name__ == '__main__':
    main()
