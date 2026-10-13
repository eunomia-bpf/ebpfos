#!/usr/bin/env python3
"""Extract conflict-iterator writes, phase coverage and unchanged source code."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent


def elf_sections(blob):
    assert blob[:6] == b'\x7fELF\x02\x01'
    offset = struct.unpack_from('<Q', blob, 40)[0]
    stride, count, names = struct.unpack_from('<HHH', blob, 58)
    headers = [struct.unpack_from('<IIQQQQIIQQ', blob, offset+i*stride) for i in range(count)]
    names = blob[headers[names][4]:headers[names][4]+headers[names][5]]
    return {names[h[0]:].split(b'\0', 1)[0].decode(): blob[h[4]:h[4]+h[5]] for h in headers if h[1] != 8}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--earlier', type=Path, required=True)
    parser.add_argument('--failed', type=Path, required=True)
    parser.add_argument('--preflight', type=Path, required=True)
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
    assert len(native) == 816 and len(cases) == 1632
    assert rows('compiled/verdict.csv') == [dict(cases='1632', admitted='2', errors='0')]
    for original in native:
        assert original['result'] == original['model'] == original['original']
        assert original['errors'] == original['original_errors'] == '0'
    for result in cases:
        original = native[int(result['id'])]
        assert result['result'] == result['oracle'] == original['result']
        assert result['events'] == original['events']
        assert all(int(value) == 0 for key, value in result.items() if key.endswith('_errors'))
        assert int(result['calls']) == int(result['pending'])+3
        assert int(result['pending']) == sum(int(result[f'phase{i}']) for i in (1, 2, 3))
        if int(result['phase3']):
            assert original['height'] == '3'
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
        independent = int("('conflict_step') is safe for any args" in log)
        if q:
            assert admission['rc'] == '0' and independent and cuts == 3 and remaining == 0
            assert (cells, size, spills) == (64, 512, 58)
        else:
            assert admission['rc'] == '-22' and 'infinite loop detected at insn 162' in log
        events = sum(int(row['events']) for row in selected)
        writes = sum(int(native[int(row['id'])]['writes']) for row in selected)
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
                                 phase3=sum(int(row['phase3']) for row in selected),
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0, rejection='infinite loop detected at insn 162' if not q else '', raw=str(args.raw)))
    # Source snapshots and reports also preserve the earlier two-level gap.
    earlier = rows('compiled/cases.csv', args.earlier)
    assert len(earlier) == 1608 and all(row['phase3'] == '0' for row in earlier)
    assert sum(int(row['phase3']) for row in cases) == 12
    attempts = [dict(raw=str(args.failed), scope='controller counter indices outside two-cell fixture',
                     native_cases=0, compiled_comparisons=0, phase3_pending=0, verdict='host build failure; no guest')]
    for folder, stream, scope in ((args.earlier, earlier, 'corrected indices; two-level trees; third returning edge unexercised'),
                                  (args.raw, cases, 'three-level later subtree; all three one-step resumptions execute')):
        assert read('native/control.rc', folder).strip() == read('compiled/control.rc', folder).strip() == '0'
        attempts.append(dict(raw=str(folder), scope=scope, native_cases=len(stream)//2, compiled_comparisons=len(stream),
                             phase3_pending=sum(int(row['phase3']) for row in stream), verdict='zero execution errors'))
    write('attempts.csv', attempts)
    # Labels and fixture coverage do not change executable source sections.
    comparisons = []
    for before in (args.failed, args.earlier):
        for name in ('0.o', '1.o', '16.o', 'native.o'):
            old = elf_sections(gzip.decompress((before/(name+'.gz')).read_bytes()))
            new = elf_sections(gzip.decompress((args.raw/(name+'.gz')).read_bytes()))
            sections = ('.text', '.rela.text') if name == 'native.o' else ('.text', 'tc', '.rel.text', '.reltc')
            for section in sections:
                assert old[section] == new[section]
                comparisons.append(dict(before=str(before), after=str(args.raw), object=name, section=section,
                                        bytes=len(new[section]), same=1, sha256=hashlib.sha256(new[section]).hexdigest()))
    write('code-comparison.csv', comparisons)
    source = read('shape-1.log').split('PRE_CUT_BEGIN\n', 1)[1].split('PRE_CUT_END', 1)[0]
    precut = {m.group(1): m.group(2) for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$', source, re.M)}
    ir = read('1.ll')
    begin = ir.index('define ', ir.index('@conflict_step')-100)
    body = ir[begin:ir.index('\n}', begin)+2]
    postcut = {m.group(1): m.group(2).split(', !dbg', 1)[0] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$', body, re.M)}
    slots = {m.group(1): int(m.group(2)) for m in re.finditer(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)', body)}
    def origin(value, visited=None):
        visited = set() if visited is None else visited
        if value in visited:
            return value
        visited.add(value)
        if value in precut:
            return value
        instruction = postcut.get(value, '')
        if instruction.startswith(('ptrtoint ', 'inttoptr ', 'zext ', 'trunc ', 'bitcast ')):
            operands = re.findall(r'%[\w.]+', instruction)
            if operands:
                return origin(operands[0], visited)
        return value
    stored = {}
    for match in re.finditer(r'store i64 ([^,]+), ptr (%state\.slot\w*)', body):
        cell = slots[match.group(2)]
        if cell >= 6:
            stored.setdefault(cell, origin(match.group(1)))
    assert set(stored) == set(range(6, 64))
    # Reproduce the unchanged generic demotion order for the report. A PHI's
    # first incoming store alone does not identify its other incoming values.
    definitions, uses, block = {}, [], ''
    for line in source.splitlines():
        label = re.match(r'^([\w.]+):', line)
        if label:
            block = label.group(1)
        definition = re.match(r'^\s*(%[\w.]+) = (.*)$', line)
        statement = definition.group(2) if definition else line
        if definition:
            definitions[definition.group(1)] = (block, statement)
        if line.startswith(' '):
            uses.append((block, statement))
    phis = [value for value, (_, statement) in definitions.items() if statement.startswith('phi ')]
    cross = [value for value, (home, statement) in definitions.items()
             if not statement.startswith(('phi ', 'alloca '))
             and any(value in re.findall(r'%[\w.]+', user)
                     and (home != use_block or user.startswith('phi ')) for use_block, user in uses)]
    assert (len(cross), len(phis)) == (35, 19)
    original = {6+i: value for i, value in enumerate(cross+phis)}
    saved = []
    for cell, first in sorted(stored.items()):
        value = original.get(cell, first)
        statement = precut.get(value, postcut.get(value, 'constant or generated reload'))
        operands = re.findall(r'%state\.slot\w*', statement)
        referenced = slots[operands[0]] if cell >= 60 and operands else ''
        saved.append(dict(cell=cell, storage_bits=64,
                          kind='cross-block value' if cell < 41 else 'PHI' if cell < 60 else 'generated PHI reload',
                          source_value=value, source_statement=statement,
                          first_written_value=first, referenced_cell=referenced))
    assert [row['referenced_cell'] for row in saved[-4:]] == [42, 46, 49, 47]
    write('saved-values.csv', saved)
    # A small companion retains the exact PHIs/cross-block definitions for U.
    write('source-values.csv', [dict(value=value, instruction=statement)
                                for value, statement in precut.items()])
    # Verify actual source writes target only the two iterator fields.
    write_counts = {82: 0, 88: 0}
    for line in read('native/oracle.txt').splitlines():
        words = list(map(int, line.split()))
        case_id, result, events = words[:3]
        assert len(words) == 3+events*3+65536
        assert result == int(native[case_id]['result']) and events == int(native[case_id]['events'])
        writes = 0
        trace = words[3:3+events*3]
        for offset, kind, value in zip(trace[0::3], trace[1::3], trace[2::3]):
            if kind&256:
                assert (offset, kind) in ((82, 258), (88, 784))
                write_counts[offset] += 1
                writes += 1
        assert writes == int(native[case_id]['writes'])
    write('writes.csv', [dict(field='xa_offset' if offset == 82 else 'xa_node', cursor_offset=offset-64,
                              width=1 if offset == 82 else 8, native_stores=count, compiled_stores=count*2)
                         for offset, count in write_counts.items()])
    selection = json.loads(read('selection.json'))
    assert selection['per_function']['own_body_verdict'] == 'rejected'
    assert selection['blocker']['cause'].startswith('loop_bound:')
    write('priority.csv', [dict(function='xas_find_conflict', wk_run=selection['wk_run'],
                               cause=selection['blocker']['cause'], state=selection['blocker']['state'],
                               trace_root=selection['trace_root']['function'], busybox_root_events=selection['trace_root']['events'],
                               caller_path=' -> '.join(selection['path']), overlapping_blocked_paths=selection['blocker']['functions'],
                               previous_measured_readmes=len(selection['previous_measured_readmes']),
                               question='preserve iterator writes through three returning loops', raw=str(args.raw))])
    write('measurements.csv', measurements)
    write('native.csv', native)
    write('cases.csv', cases)
    write('boundaries.csv', [dict(phase=1, latch='29 / bb.5', header='29 / bb.5',
                                   condition='initial descent loaded another encoded node',
                                   saved='encoded child; fixed source index; cursor/offset addresses; exit values',
                                   resume='decode saved child; select next slot from cached index',
                                   effects='xa_node and xa_offset stores already performed'),
                            dict(phase=2, latch='77 / bb.14', header='58 / bb.9',
                                 condition='scan loaded NULL or parent climb found a parent',
                                 saved='current node; byte offset; cached node shift; requested shift; iterator addresses',
                                 resume='test cached shift and offset; continue range or finish',
                                 effects='offset advance or parent/offset stores and next shift read already performed'),
                            dict(phase=3, latch='.preheader / bb.16', header='.preheader / bb.16',
                                 condition='later subtree descent loaded another encoded node',
                                 saved='encoded child; iterator node/offset addresses; outer-loop/exit values',
                                 resume='decode saved child; store node and zero offset; read child slot zero',
                                 effects='previous node and zero-offset stores already performed')])
    context = json.loads(read('context.json'))
    for command in ('native-command.json', 'compiled-command.json'):
        assert json.loads(read(command))['image_sha256'] == context['image_sha256']
    write('context.csv', [dict(compiler='Clang/LLVM 18.1.3', target='BPF v3', image=context['image'],
                               image_sha256=context['image_sha256'], guest_version=read('compiled/version').strip(),
                               verifier='stock verifier analyses and budgets; existing dirty diagnostic image',
                               native_set='docs/native-set.md; no new operations', wk_selection='completed 025513Z',
                               sibling_skipping='no branch in measured canonical IR', full_image_admission_gain='unmeasured')])
    events = sum(int(row['events']) for row in cases)
    writes = sum(int(native[int(row['id'])]['writes']) for row in cases)
    write('coverage.csv', [dict(original_calls=len(native), observed_native_calls=len(native), compiled_comparisons=len(cases),
                                nonnull_cases=sum(row['result'] != '0' for row in native), null_cases=sum(row['result'] == '0' for row in native),
                                maximum_height=3, three_level_cases=sum(row['height'] == '3' for row in native),
                                maximum_events=max(int(row['events']) for row in native),
                                ordered_events=events, ordered_reads=events-writes, ordered_writes=writes,
                                pending_returns=sum(int(row['pending']) for row in cases),
                                phase1=sum(int(row['phase1']) for row in cases), phase2=sum(int(row['phase2']) for row in cases),
                                phase3=sum(int(row['phase3']) for row in cases), errors=0)])
    write('inputs.csv', [dict(raw=str(args.preflight), role='single canonical leaf extraction and configured source IR', executed=0),
                         dict(raw=str(args.failed), role='saved objects; controller build failure; no guest', executed=0),
                         dict(raw=str(args.earlier), role='completed pair with third returning edge unexercised', executed=1608),
                         dict(raw=str(args.raw), role='final three-loop resumption and iterator-write comparison', executed=1632)])


if __name__ == '__main__':
    main()
