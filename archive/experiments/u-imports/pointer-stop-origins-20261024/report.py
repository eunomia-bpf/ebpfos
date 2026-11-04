#!/usr/bin/env python3
"""Inspect executed verifier-log definitions; never execute or type bytecode."""
import collections
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-pointer-stop-origins-20261024'
FIELDS = ROOT / 'results/u-stack-field-writers-20261024'
spec = importlib.util.spec_from_file_location('nullable_log_reader', ROOT / 'archive/experiments/u-imports/field-stop-origins-20261024/report.py')
nullable = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nullable)
DESTINATION = re.compile(r'[rw](\d+)\s*(?:=|[+*/%&|^<>-]+=)')
COPY = re.compile(r'r(\d+) = r(\d+)$')
LOAD = re.compile(r'[rw](\d+)\s*=\s*\*\(u(8|16|32|64)\s*\*\)\(r(\d+)\s*([+-]\d+)\)')
IMMEDIATE_UPDATE = re.compile(r'r(\d+)\s+([+*/%&|^<>-]+=)\s+(-?(?:0x[0-9a-f]+|[0-9]+))$')


def opened(path):
    return path.open() if path.exists() else gzip.open(str(path) + '.gz', 'rt')


def records(path):
    with opened(path) as source:
        yield from csv.DictReader(source, delimiter='\t')


def defines(op, reg):
    match = DESTINATION.match(op)
    return bool(match and int(match[1]) == reg) or (op.startswith('call ') and reg <= 5)


def reported_state(lines, before, reg):
    """Only use explicit current states, never precision/backtracking history."""
    for index in range(before - 1, -1, -1):
        line = lines[index]
        if line.startswith(('mark_precise:', 'force_precise:')):
            continue
        instruction = nullable.INSTRUCTION.match(line)
        text = line.partition(';')[2] if instruction else line
        observed = nullable.states(text)
        if reg in observed:
            return observed[reg]
        if line.startswith('from '):
            return ''
        if instruction and defines(instruction[3].partition(';')[0].strip(), reg):
            return ''
    return ''


def decode_name(name):
    if name.startswith('__wk_btf_'):
        try:
            return bytes.fromhex(name[len('__wk_btf_'):]).decode()
        except (ValueError, UnicodeDecodeError):
            pass
    return name


def producer(row, log):
    checked = nullable.trace(row, log)
    if 'instruction' not in checked:
        return dict(origin=checked['origin'])
    end = log.rfind('\n' + row['verifier_message'])
    body = log[:end]
    lines = body[body.rfind('\nValidating '):].splitlines()
    executed = [(index, match) for index, line in enumerate(lines)
                if (match := nullable.INSTRUCTION.match(line))]
    failed_line = executed[-1][0]
    register, cursor = checked['register'], failed_line
    copies, operations = [], []
    result = dict(register=register, state=checked.get('state', ''),
                  failed_instruction=checked['instruction'])
    while cursor >= 0:
        found = False
        for index in range(cursor - 1, -1, -1):
            line = lines[index]
            if line.startswith('from '):
                return dict(result, origin='path_restore', copies=';'.join(copies), operations=';'.join(operations))
            instruction = nullable.INSTRUCTION.match(line)
            if not instruction:
                continue
            pc, op = int(instruction[1]), instruction[3].partition(';')[0].strip()
            if not defines(op, register):
                continue
            match = COPY.fullmatch(op)
            if match:
                copies.append(str(pc) + ':' + op)
                register, cursor, found = int(match[2]), index, True
                break
            update = IMMEDIATE_UPDATE.fullmatch(op)
            if update:
                operations.append(str(pc) + ':' + op)
                cursor, found = index, True
                break
            result.update(producer_pc=pc, producer_instruction=op,
                          copies=';'.join(copies), operations=';'.join(operations))
            if op.startswith('call '):
                if register != 0:
                    return dict(result, origin='call_clobber')
                callee = op.removeprefix('call ')
                for after in lines[index + 1:cursor]:
                    match = re.search(r"Func#\d+ \('([^']+)'\) is global", after)
                    if match:
                        callee = decode_name(match[1])
                        break
                return dict(result, origin='scalar_read_helper' if callee.startswith('__ebpfos_read_') else 'call_result', callee=callee)
            load = LOAD.fullmatch(op)
            if load:
                base = int(load[3])
                return dict(result, origin='stack_load' if base == 10 else 'memory_load',
                            base_register=base, base_state=reported_state(lines, index, base),
                            load_offset=int(load[4]), load_bits=int(load[2]))
            if re.fullmatch(r'[rw]\d+ = -?(?:0x[0-9a-f]+|[0-9]+)', op):
                return dict(result, origin='integer_constant')
            return dict(result, origin='other_definition')
        if not found:
            initial = next((nullable.states(line) for line in lines[2:]
                            if nullable.states(line) and not nullable.INSTRUCTION.match(line)), {})
            return dict(result, origin='incoming_value' if 1 <= register <= 5 and register in initial else 'unresolved_definition',
                        argument=register if 1 <= register <= 5 else '',
                        copies=';'.join(copies), operations=';'.join(operations))
    return dict(result, origin='unresolved_definition')


def match_field(result, fields):
    state = result.get('base_state', '')
    if result.get('origin') != 'memory_load' or 'var_off=' in state:
        return None
    spelling = state.partition('(')[0]
    prefixes = ('trusted_ptr_', 'untrusted_ptr_', 'rcu_ptr_', 'ptr_', 'percpu_ptr_',
                'percpu_untrusted_ptr_', 'rdonly_ptr_')
    names = {spelling[len(prefix):] for prefix in prefixes if spelling.startswith(prefix)}
    offset = result['load_offset']
    if match := re.search(r'\boff=(-?\d+)', state):
        offset += int(match[1])
    candidates = [row for (name, at), rows in fields.items() if name in names and at == offset for row in rows]
    return candidates[0] if len(candidates) == 1 else None


def main():
    rows = json.loads((RAW / 'rows.json').read_text())
    index = json.loads((RAW / 'log-index.json').read_text())
    fields = collections.defaultdict(list)
    names = {}
    for row in records(FIELDS / 'image.hints.writers.tsv'):
        if row['field']:
            names[(row['btf_id'], row['offset'])] = row['field']
    for row in records(FIELDS / 'image.hints.writers.tsv.fields.tsv'):
        key = row['btf_id'], row['offset']
        if key in names:
            fields[(row['type'], int(row['offset']))].append(dict(row, field=names[key]))
    output, matched, kinds = [], {}, collections.Counter()
    for row in rows:
        path = RAW / 'logs' / f"{row['id']}.log.gz"
        result = producer(row, gzip.decompress(path.read_bytes()).decode(errors='replace')) if path.exists() else dict(origin='missing_log')
        field = match_field(result, fields)
        if field:
            key = field['btf_id'], field['offset']
            matched[key] = field
            result.update(btf_id=field['btf_id'], type=field['type'], field=field['field'], offset=field['offset'])
        kinds[result['origin']] += 1
        output.append(dict(kind='saved_pointer_origin', id=row['id'], function=row['function'], recorded_pc=row.get('verifier_instruction'),
                           message=row['verifier_message'], source=index.get(str(row['id']), {}).get('source', ''), **result))
    assert len(rows) == 177 and sum(kinds.values()) == 177
    for key, row in sorted(matched.items()):
        assert row['writer_graph_closed'] == row['read_promotion'] == '0'
        output.append(dict(kind='whole_image_field_writers', btf_id=row['btf_id'], type=row['type'], field=row['field'],
                           offset=row['offset'], writes=row['writes'], initializers=row['initializers'], maximum=row['maximum'],
                           unproved_value=row['unproved_value'], unknown_writers=row['unknown_writers'],
                           unknown_scalar_spans=row['unknown_scalar_spans'], read_promotion=0))
    audit = collections.Counter()
    zero_bounds = unbounded = 0
    for row in records(FIELDS / 'image.hints.writers.tsv'):
        key = row['btf_id'], row['offset']
        if key not in matched:
            continue
        phase = 'initializer' if row['instruction'] == 'initializer' else 'write'
        audit[(key, phase)] += 1
        zero_bounds += row['maximum'] == '0'
        unbounded += not row['maximum']
        output.append(dict(kind='field_write_audit', function=row['function'], ir_instruction=row['instruction'],
                           btf_id=row['btf_id'], type=row['type'], field=row['field'], offset=row['offset'],
                           maximum=row['maximum'], evidence=row['evidence'], read_promotion=0))
    for key, row in matched.items():
        assert audit[(key, 'write')] == int(row['writes'])
        assert audit[(key, 'initializer')] == int(row['initializers'])
    for kind, count in sorted(kinds.items()):
        output.append(dict(kind='origin_count', origin=kind, count=count))
    frontier = json.loads((FIELDS / 'retained-frontier.json').read_text())
    for category, count in sorted(frontier['counts'].items()):
        output.append(dict(kind='saved_stop_class', origin=category, count=count, verified_gain=0, linked_gain=0, source=frontier['source']))
    for item in ('accepted_field_read_facts', 'new_KVM_runs', 'delivered_verified_gain', 'delivered_linked_gain'):
        output.append(dict(kind='delivered', origin=item, count=0))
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
                           message='ready; load objects byte-identical; fresh field authority absent; no KVM or runtime-link claim'))
    for item, count in [('field_write_observations', sum(audit.values())), ('zero_bound_observations', zero_bounds),
                        ('unbounded_value_observations', unbounded), ('producer_controls', 15), ('NULL_controls', 13)]:
        output.append(dict(kind='check', origin=item, count=count))
    assert 'Ran 15 tests' in (RAW / 'controls.log').read_text() and 'OK' in (RAW / 'controls.log').read_text()
    assert 'Ran 13 tests' in (RAW / 'nullable-controls.log').read_text() and 'OK' in (RAW / 'nullable-controls.log').read_text()
    columns = ['kind', 'id', 'function', 'recorded_pc', 'origin', 'count', 'register', 'state', 'failed_instruction',
               'producer_pc', 'producer_instruction', 'ir_instruction', 'evidence', 'argument', 'copies', 'operations', 'callee',
               'base_register', 'base_state', 'load_offset', 'load_bits', 'btf_id', 'type', 'field', 'offset',
               'writes', 'initializers', 'maximum', 'unproved_value', 'unknown_writers', 'unknown_scalar_spans',
               'read_promotion', 'verified_gain', 'linked_gain', 'message', 'source']
    path = Path(__file__).with_name('results.csv')
    with path.open('w') as target:
        writer = csv.DictWriter(target, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert path.stat().st_size <= 1_000_000
    print(json.dumps(dict(cases=len(rows), recovered_logs=len(index), producers=dict(kinds), matched_fields=len(matched),
                          accepted_read_facts=0, verified_gain=0, linked_gain=0), sort_keys=True))


if __name__ == '__main__':
    main()
