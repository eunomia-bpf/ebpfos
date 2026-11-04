#!/usr/bin/env python3
"""Locate saved index producers and reconcile their source field writes.

This reads explicit log states and definitions. It does not evaluate bytecode,
infer verifier states, grant field facts, or change an admission verdict.
"""
import collections
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-index-field-writers-20261024'
FIELDS = ROOT / 'results/u-stack-field-writers-20261024'
spec = importlib.util.spec_from_file_location('pointer_reader', ROOT / 'archive/experiments/u-imports/pointer-stop-origins-20261024/report.py')
pointer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pointer)
INSTRUCTION = pointer.nullable.INSTRUCTION


def context(row, log):
    end = log.rfind('\n' + row['verifier_message'])
    if end < 0:
        return dict(origin='unmatched_message')
    body = log[:end]
    start = body.rfind('\nValidating ')
    if start < 0:
        return dict(origin='missing_validation')
    lines = body[start:].splitlines()
    name = re.search(r'Validating (.*?)\(', lines[1])
    expected = '__wk_btf_' + row['function'].encode().hex()
    if not name or name[1] not in (row['function'], expected):
        return dict(origin='other_validation')
    executed = [(i, m) for i, line in enumerate(lines) if (m := INSTRUCTION.match(line))]
    if not executed or int(executed[-1][1][1]) != row['verifier_instruction']:
        return dict(origin='unmatched_pc')
    if any(line.startswith(('caller:', 'callee:')) for line in lines):
        return dict(origin='nested_frame')
    return dict(instruction=executed[-1][1][3].partition(';')[0].strip(),
                lines=lines, failed_line=executed[-1][0])


def is_pointer(state):
    spelling = state.partition('(')[0]
    return bool(state) and (spelling.startswith(('fp', 'map_value', 'mem', 'rdonly_mem', 'func'))
                            or 'ptr_' in spelling)


def definition(lines, cursor, register):
    operations = []
    result = dict(register=register)
    while cursor >= 0:
        found = False
        for index in range(cursor - 1, -1, -1):
            line = lines[index]
            if line.startswith('from '):
                return dict(result, origin='path_restore', operations=';'.join(operations))
            match = INSTRUCTION.match(line)
            if not match:
                continue
            pc, op = int(match[1]), match[3].partition(';')[0].strip()
            if not pointer.defines(op, register):
                continue
            copy = re.fullmatch(r'[rw](\d+) = [rw](\d+)', op)
            update = re.fullmatch(r'[rw](\d+)\s+([+*/%&|^<>-]+=)\s+(-?(?:0x[0-9a-f]+|[0-9]+))', op)
            if copy or update:
                operations.append(str(pc) + ':' + op)
                register = int(copy[2]) if copy else register
                cursor, found = index, True
                break
            result.update(producer_pc=pc, producer_instruction=op, operations=';'.join(operations))
            load = pointer.LOAD.fullmatch(op)
            if load:
                base = int(load[3])
                return dict(result, origin='stack_load' if base == 10 else 'memory_load',
                            base_register=base, base_state=pointer.reported_state(lines, index, base),
                            load_offset=int(load[4]), load_bits=int(load[2]))
            if op.startswith('call '):
                return dict(result, origin='call_result' if register == 0 else 'call_clobber')
            if re.fullmatch(r'[rw]\d+ = -?(?:0x[0-9a-f]+|[0-9]+)', op):
                return dict(result, origin='integer_constant')
            return dict(result, origin='other_definition')
        if not found:
            initial = next((pointer.nullable.states(line) for line in lines[2:]
                            if pointer.nullable.states(line) and not INSTRUCTION.match(line)), {})
            return dict(result, origin='incoming_value' if 1 <= register <= 5 and register in initial else 'unresolved_definition',
                        argument=register if 1 <= register <= 5 else '', operations=';'.join(operations))
    return dict(result, origin='unresolved_definition')


def producer(row, log):
    checked = context(row, log)
    if 'instruction' not in checked:
        return checked
    op, lines, at = checked['instruction'], checked['lines'], checked['failed_line']
    # Only a failed pointer +/- scalar operation identifies the index operand.
    # Memory-span diagnostics and multi-input expressions stay unclassified.
    match = re.fullmatch(r'r(\d+) ([+-])= r(\d+)', op)
    if not match or not row['verifier_message'].startswith('math between '):
        return dict(origin='not_index_arithmetic', failed_instruction=op)
    left, right = int(match[1]), int(match[3])
    left_state, right_state = (pointer.reported_state(lines, at, reg) for reg in (left, right))
    if is_pointer(left_state) and right_state.startswith(('scalar', 'inv')):
        register = right
    elif match[2] == '+' and is_pointer(right_state) and left_state.startswith(('scalar', 'inv')):
        register = left
    else:
        return dict(origin='unresolved_operands', failed_instruction=op, state=left_state + ';' + right_state)
    return dict(definition(lines, at, register), failed_instruction=op,
                state=pointer.reported_state(lines, at, register))


def main():
    rows = json.loads((RAW / 'rows.json').read_text())
    index = json.loads((RAW / 'log-index.json').read_text())
    fields = collections.defaultdict(list)
    names = {}
    for row in pointer.records(FIELDS / 'image.hints.writers.tsv'):
        if row['field']:
            names[row['btf_id'], row['offset']] = row['field']
    for row in pointer.records(FIELDS / 'image.hints.writers.tsv.fields.tsv'):
        key = row['btf_id'], row['offset']
        if key in names:
            fields[row['type'], int(row['offset'])].append(dict(row, field=names[key]))
    output, matched, kinds = [], {}, collections.Counter()
    for row in rows:
        path = RAW / 'logs' / f"{row['id']}.log.gz"
        result = producer(row, gzip.decompress(path.read_bytes()).decode(errors='replace')) if path.exists() else dict(origin='missing_log')
        field = pointer.match_field(result, fields)
        if field:
            matched[field['btf_id'], field['offset']] = field
            result.update(btf_id=field['btf_id'], type=field['type'], field=field['field'], offset=field['offset'])
        kinds[result['origin']] += 1
        output.append(dict(kind='saved_index_stop', id=row['id'], function=row['function'],
                           recorded_pc=row['verifier_instruction'], message=row['verifier_message'],
                           source=index.get(str(row['id']), {}).get('source', ''), **result))
    assert len(rows) == sum(kinds.values()) == 133
    audit = collections.Counter()
    for row in pointer.records(FIELDS / 'image.hints.writers.tsv'):
        key = row['btf_id'], row['offset']
        if key not in matched:
            continue
        phase = 'initializer' if row['instruction'] == 'initializer' else 'write'
        audit[key, phase] += 1
        output.append(dict(kind='field_write_audit', function=row['function'], ir_instruction=row['instruction'],
                           btf_id=row['btf_id'], type=row['type'], field=row['field'], offset=row['offset'],
                           maximum=row['maximum'], evidence=row['evidence'], read_promotion=0))
    for key, row in sorted(matched.items()):
        assert audit[key, 'write'] == int(row['writes'])
        assert audit[key, 'initializer'] == int(row['initializers'])
        assert row['writer_graph_closed'] == row['read_promotion'] == '0'
        output.append(dict(kind='whole_image_field_writers', btf_id=row['btf_id'], type=row['type'], field=row['field'],
                           offset=row['offset'], writes=row['writes'], initializers=row['initializers'], maximum=row['maximum'],
                           unproved_value=row['unproved_value'], unknown_writers=row['unknown_writers'],
                           unknown_scalar_spans=row['unknown_scalar_spans'], read_promotion=0))
    for kind, count in sorted(kinds.items()):
        output.append(dict(kind='origin_count', origin=kind, count=count))
    annotations = collections.Counter()
    for row in pointer.records(FIELDS / 'image.hints'):
        assert row['writer_graph_closed'] == row['read_promotion'] == '0'
        annotations[row['property']] += 1
        output.append(dict(kind='retained_annotation_obligation', btf_id=row['btf_id'], type=row['type'],
                           field=row['field'], offset=row['offset'], origin=row['property'], writes=row['writes'],
                           unknown_writers=row['unknown_writers'], evidence=row['evidence'],
                           message=row['obligation'], read_promotion=0))
    for kind, count in sorted(annotations.items()):
        output.append(dict(kind='annotation_count', origin=kind, count=count))
    # Audit changes no executable inputs. These are host preparations, never
    # substituted for fresh kernel admission or runtime linking evidence.
    plan = json.loads((RAW / 'relink-plan.json').read_text())
    for arm in ('before', 'after'):
        prepared = json.loads((RAW / ('relink-' + arm) / 'preparation.json').read_text())
        assert len(prepared) == len(plan['indices']) and all(row['verification'] == 'ready' for row in prepared)
    for ident in plan['indices']:
        before, after = (RAW / ('relink-' + arm) for arm in ('before', 'after'))
        assert gzip.decompress((before / 'load-objects' / f'{ident}.o.gz').read_bytes()) == gzip.decompress(
            (after / 'load-objects' / f'{ident}.o.gz').read_bytes())
        authority = Path('link') / str(ident) / 'field-authority.tsv.gz'
        assert all(not (folder / authority).exists() and not (folder / authority.with_suffix('')).exists()
                   for folder in (before, after))
        output.append(dict(kind='paired_host_relink', id=ident, count=2,
                           message='ready; identical load objects; fresh field authority absent; no admission or runtime-link claim'))
    for item, count in [('controls', 17), ('accepted_field_read_facts', 0), ('new_KVM_runs', 0),
                        ('unique_struct_field_matches', len(matched)), ('field_write_observations', sum(audit.values()))]:
        output.append(dict(kind='check', origin=item, count=count))
    controls = (RAW / 'controls.log').read_text()
    assert 'Ran 17 tests' in controls and 'OK' in controls
    frontier = json.loads((FIELDS / 'retained-frontier.json').read_text())
    for category, count in sorted(frontier['counts'].items()):
        output.append(dict(kind='saved_stop_class', origin=category, count=count, verified_gain=0, linked_gain=0,
                           source=frontier['source']))
    columns = ['kind', 'id', 'function', 'recorded_pc', 'origin', 'count', 'register', 'state', 'failed_instruction',
               'producer_pc', 'producer_instruction', 'ir_instruction', 'evidence', 'argument', 'operations',
               'base_register', 'base_state', 'load_offset', 'load_bits', 'btf_id', 'type', 'field', 'offset',
               'writes', 'initializers', 'maximum', 'unproved_value', 'unknown_writers', 'unknown_scalar_spans',
               'read_promotion', 'verified_gain', 'linked_gain', 'message', 'source']
    path = Path(__file__).with_name('results.csv')
    with path.open('w') as target:
        writer = csv.DictWriter(target, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert path.stat().st_size <= 1_000_000
    print(json.dumps(dict(cases=len(rows), logs=len(index), producers=dict(kinds), matched_fields=len(matched),
                          annotations=dict(annotations), paired_host_roots=len(plan['indices']),
                          write_observations=sum(audit.values()), verified_gain=0, linked_gain=0), sort_keys=True))


if __name__ == '__main__':
    main()
