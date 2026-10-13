#!/usr/bin/env python3
"""Extract executed substring searches and exact saved source values."""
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
    assert len(native) == 3241 and len(cases) == 6482
    assert rows('compiled/verdict.csv') == [dict(cases='6482', admitted='2', errors='0')]
    for original in native:
        assert original['result'] == original['traced_result'] == original['model']
        assert original['errors'] == original['input_errors'] == '0'
    for result in cases:
        original = native[int(result['id'])]
        assert result['result'] == result['oracle'] == original['result']
        assert result['reads'] == original['reads']
        assert all(int(value) == 0 for key, value in result.items() if key.endswith('_errors'))
        assert int(result['calls']) == int(result['pending'])+3
        assert int(result['pending']) == sum(int(result[f'phase{i}']) for i in range(1, 5))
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
        if q:
            assert admission['rc'] == '0' and "('substring_step') is safe for any args" in log
            assert (cells, size, loops, remaining, cuts, spills) == (46, 368, 4, 0, 4, 40)
        else:
            assert int(admission['rc']) < 0
        rejections = [line for line in log.splitlines() if 'too complex' in line or 'infinite loop detected' in line or 'BPF program is too large' in line]
        measurements.append(dict(quantum=q, load_rc=admission['rc'], instructions=admission['instructions'],
                                 jit_bytes=admission['jit_bytes'], map_bytes=admission['map_bytes'],
                                 record_cells=cells, record_bytes=size, spills=spills, source_loops=loops,
                                 remaining_loops=remaining, cuts=cuts, processed=stats[0], limit=stats[1],
                                 total_states=stats[3], peak_states=stats[4],
                                 independently_verified_step=int("('substring_step') is safe for any args" in log),
                                 independently_verified_group=int("('parser_group_16') is safe for any args" in log),
                                 cases=len(selected), reads=sum(int(row['reads']) for row in selected),
                                 pending=sum(int(row['pending']) for row in selected),
                                 **{f'phase{i}': sum(int(row[f'phase{i}']) for row in selected) for i in range(1, 5)},
                                 maximum_pending=max([int(row['pending']) for row in selected] or [0]),
                                 errors=0, rejection=rejections[-1] if not q else '', raw=str(args.raw)))
    assert all(int(measurements[1][f'phase{i}']) for i in range(1, 5))
    # Map source values in the same demotion order as the unchanged generic cut.
    source = read('shape-1.log').split('PRE_CUT_BEGIN\n', 1)[1].split('PRE_CUT_END', 1)[0]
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
    assert (len(cross), len(phis)) == (14, 18)
    original = {6+i: value for i, value in enumerate(cross+phis)}
    ir = read('1.ll')
    body = re.search(r'define [^\n]*@substring_step\([^\n]*\).*?\n}', ir, re.S).group(0)
    postcut = {m.group(1): m.group(2).split(', !dbg', 1)[0] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$', body, re.M)}
    slots = {m.group(1): int(m.group(2)) for m in re.finditer(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)', body)}
    def origin(value):
        seen = set()
        while value not in seen and value not in definitions:
            seen.add(value)
            statement = postcut.get(value, '')
            operands = re.findall(r'%[\w.]+', statement)
            if not operands or not statement.startswith(('ptrtoint ', 'inttoptr ', 'zext ', 'trunc ', 'bitcast ')):
                break
            value = operands[0]
        return value
    stored = {}
    for match in re.finditer(r'store i64 ([^,]+), ptr (%state\.slot\w*)', body):
        cell = slots[match.group(2)]
        if cell >= 6:
            stored.setdefault(cell, origin(match.group(1)))
    assert set(stored) == set(range(6, 46))
    saved = []
    for cell, first in sorted(stored.items()):
        value = original.get(cell, first)
        statement = definitions[value][1] if value in definitions else postcut[value]
        operands = re.findall(r'%state\.slot\w*', statement)
        referenced = slots[operands[0]] if cell >= 38 and operands else ''
        saved.append(dict(cell=cell, storage_bits=64,
                          kind='cross-block value' if cell < 20 else 'PHI' if cell < 38 else 'generated PHI reload',
                          source_value=value, source_statement=statement, referenced_cell=referenced))
    assert all(row['referenced_cell'] != '' for row in saved[-8:])
    write('saved-values.csv', saved)
    write('source-values.csv', [dict(value=value, block=home, instruction=statement)
                                for value, (home, statement) in definitions.items()])
    access_counts = {1: 0, 8: 0}
    for line in read('native/oracle.txt').splitlines():
        words = list(map(int, line.split()))
        case_id, result, events = words[:3]
        assert len(words) == 3+events*3 and result == int(native[case_id]['result'])
        for offset, width, value in zip(words[3::3], words[4::3], words[5::3]):
            assert width in access_counts and offset <= 16384-width
            access_counts[width] += 1
    write('reads.csv', [dict(width=width, original_observed_reads=count, compiled_reads=2*count)
                        for width, count in access_counts.items()])
    write('boundaries.csv', [
        dict(phase=1, latch='strnstr original 4 / bb.1', header='strnstr original 4 / bb.1',
             condition='needle byte nonzero', saved='next needle cursor; original hay/needle/count; exit joins',
             resume='read next needle byte without rereading previous bytes'),
        dict(phase=2, latch='strnstr original 20 / bb.5', header='strnstr .preheader / bb.4',
             condition='comparison differs; decremented remaining range still at least needle length',
             saved='next candidate; decremented range; fixed needle base and length; exit joins',
             resume='initialize comparison for next candidate; do not repeat length scan or range decrement'),
        dict(phase=3, latch='memcmp original 11 / bb.2.i', header='memcmp .preheader / bb.1.i',
             condition='equal eight-byte words; more than seven comparison bytes remain',
             saved='both comparison cursors plus eight; comparison count minus eight; outer candidate/range',
             resume='read next pair of words without restarting candidate comparison'),
        dict(phase=4, latch='memcmp original 29 / bb.6.i', header='memcmp .loopexit6 / bb.5.i',
             condition='equal bytes; comparison count minus one is nonzero',
             saved='both comparison cursors plus one; comparison count minus one; outer candidate/range',
             resume='read next byte pair; mismatch follows original compare exit')])
    selection = json.loads(read('selection.json'))
    assert selection['per_function']['own_body_verdict'] == 'rejected'
    assert selection['blocker']['cause'].startswith('verifier_limit:')
    write('priority.csv', [dict(function='strnstr', wk_run=selection['wk_run'], cause=selection['blocker']['cause'],
                               trace_root=selection['trace_root']['function'], trace_events=selection['trace_root']['events'],
                               caller_path=' -> '.join(selection['path']), overlapping_blocked_paths=selection['blocker']['functions'],
                               previous_measured_readmes=len(selection['previous_measured_readmes']), raw=str(args.raw))])
    context = json.loads(read('context.json'))
    for command in ('native-command.json', 'compiled-command.json'):
        assert json.loads(read(command))['image_sha256'] == context['image_sha256']
    write('context.csv', [dict(compiler='Clang/LLVM 18.1.3', target='BPF v3', image=context['image'],
                               image_sha256=context['image_sha256'], guest_version=read('compiled/version').strip(),
                               verifier='stock analyses and budgets; existing dirty diagnostic image',
                               native_set='docs/native-set.md; no new operations', wk_run=selection['wk_run'])])
    write('coverage.csv', [dict(original_calls=len(native), observed_native_calls=len(native), compiled_comparisons=len(cases),
                                nonnull=sum(row['result'] != '0' for row in native), null=sum(row['result'] == '0' for row in native),
                                aliased=sum(row['pattern'] == '8' for row in native),
                                embedded_nul_plans=sum(row['pattern'] == '5' for row in native),
                                matches_after_embedded_nul=sum(row['pattern'] == '5' and
                                                              int(row['result']) > 0x100000000+int(row['start']) for row in native),
                                full_width_counts=sum(int(row['count']) > 0xffffffff for row in native),
                                maximum_reads=max(int(row['reads']) for row in native),
                                ordered_reads=sum(int(row['reads']) for row in cases),
                                pending=sum(int(row['pending']) for row in cases), errors=0)])
    write('measurements.csv', measurements)
    write('native.csv', native)
    write('cases.csv', cases)
    write('special-cases.csv', [row for row in native if row['pattern'] == '8' or int(row['count']) > 0xffffffff
                               or row['pattern'] == '5' and int(row['result']) > 0x100000000+int(row['start'])])
    write('inputs.csv', [dict(raw=str(args.preflight), role='single canonical leaf and real comparison extraction', executed=0),
                         dict(raw=str(args.raw), role='separate original/observed native and compiled KVM runs', executed=len(cases))])


if __name__ == '__main__':
    main()
