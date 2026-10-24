#!/usr/bin/env python3
"""Trace saved nullable pointer identities; never grant a field or entry fact."""
import collections
import csv
import gzip
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-field-stop-origins-20261024'
INSTRUCTION = re.compile(r'^\s*(\d+): \(([0-9a-f]{2})\) (.*)$')


def states(text):
    return {int(m[1]): m[2] for m in re.finditer(r'\bR(\d+)=([^\s]+)', text)}


def identity(text):
    match = re.search(r'\bid=(\d+)', text)
    return (text.split('(')[0], match[1]) if match else None


def trace(row, log):
    """Require the actual own-body validation, diagnostic, PC and pointer ID.

    Nullable BTF loads receive fresh IDs in mark_btf_ld_reg; an unchanged
    entry ID identifies a derived incoming pointer, not a field-load result.
    This diagnoses only this stopped path. It cannot justify nonnull entry
    contracts or prove the absence of later field failures.
    """
    result = dict(id=row['id'], function=row['function'],
                  message=row['verifier_message'], pc=row.get('verifier_instruction'))
    def unresolved(reason):
        return dict(result, origin=reason)
    end = log.rfind('\n' + result['message'])
    if end < 0:
        return unresolved('unmatched_message')
    body = log[:end]
    start = body.rfind('\nValidating ')
    if start < 0:
        return unresolved('missing_validation')
    body = body[start:].splitlines()
    name = re.search(r'Validating (.*?)\(', body[1])
    expected = '__wk_btf_' + row['function'].encode().hex()
    if not name or name[1] not in (row['function'], expected):
        return unresolved('other_validation')
    match = re.match(r'R(\d+) ', result['message'])
    trusted = re.fullmatch(r'Possibly NULL pointer passed to trusted arg(\d+)', result['message'])
    if not match and not trusted:
        return unresolved('no_failing_register')
    register = int(match[1]) if match else int(trusted[1]) + 1
    entry, current, pre = {}, {}, {}
    last_instruction = None
    started = False
    for line in body[2:]:
        instruction = INSTRUCTION.match(line)
        if instruction:
            started = True
            pc = int(instruction[1])
            op = instruction[3].partition(';')[0].strip()
            last_instruction, pre = (pc, op), current.copy()
            destination = re.match(r'[rw](\d+)\s*(?:=|[+*/%&|^<>-]+=)', op)
            if destination:
                current.pop(int(destination[1]), None)
            if op.startswith('call '):
                for reg in range(6):
                    current.pop(reg, None)
            current.update(states(line.partition(';')[2]))
            continue
        if line.startswith('from '):
            current = {}
        if line.startswith(('mark_precise:', 'force_precise:')):
            continue
        observed = states(line)
        if observed:
            if not started and not entry:
                entry = observed.copy()
            current.update(observed)
    if not last_instruction or last_instruction[0] != result['pc']:
        return unresolved('unmatched_pc')
    # A PC and register name alone do not identify a frame. A validation can
    # descend into static callees, restore callers and revisit queued paths.
    # Keep these logs unresolved until their actual frame is established.
    if any(line.startswith(('caller:', 'callee:')) for line in body):
        return unresolved('nested_frame')
    # Failed operations have no post-state, including failed calls/assignments.
    state = pre.get(register, '')
    ident = identity(state)
    result.update(register=register, state=state, instruction=last_instruction[1])
    incoming = [reg for reg, value in entry.items()
                if 1 <= reg <= 5 and ident and identity(value) == ident]
    if incoming:
        return dict(result, origin='incoming_argument', argument=min(incoming))
    return dict(result, origin='non_entry_pointer' if ident else 'unresolved_identity')


def main():
    rows = json.loads((RAW / 'rows.json').read_text())
    index = json.loads((RAW / 'log-index.json').read_text())
    frontier = json.loads((ROOT / 'results/u-array-field-annotations-20261024/retained-frontier.json').read_text())
    output = []
    for category, count in sorted(frontier['counts'].items()):
        output.append(dict(kind='saved_stop_class', stop_class=category, count=count,
                           verified_gain=0, linked_gain=0, source=frontier['source']))
    traced = []
    for row in rows:
        if 'null' not in row.get('verifier_message', '').lower():
            continue
        path = RAW / 'logs' / f"{row['id']}.log.gz"
        if path.exists():
            result = trace(row, gzip.decompress(path.read_bytes()).decode(errors='replace'))
            result['source'] = index[str(row['id'])]['source']
        else:
            result = dict(id=row['id'], function=row['function'], message=row['verifier_message'],
                          pc=row.get('verifier_instruction'), origin='missing_log')
        traced.append(result)
        output.append(dict(kind='nullable_origin', stop_class='pointer_may_be_NULL', **result))
    assert len(traced) == frontier['counts']['pointer_may_be_NULL']
    for origin, count in sorted(collections.Counter(r['origin'] for r in traced).items()):
        output.append(dict(kind='origin_count', stop_class='pointer_may_be_NULL', origin=origin, count=count))
    for item in ('new_KVM_runs', 'new_relinks', 'accepted_field_read_facts'):
        output.append(dict(kind='delivered', origin=item, count=0))
    fields = ['kind', 'stop_class', 'count', 'id', 'function', 'pc', 'origin', 'argument',
              'register', 'state', 'instruction', 'message', 'verified_gain', 'linked_gain', 'source']
    path = Path(__file__).with_name('results.csv')
    with path.open('w') as target:
        writer = csv.DictWriter(target, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert path.stat().st_size <= 1_000_000
    print(json.dumps(dict(nullable_cases=len(traced), origins=dict(collections.Counter(r['origin'] for r in traced)),
                          verified_gain=0, linked_gain=0), sort_keys=True))


if __name__ == '__main__':
    main()
