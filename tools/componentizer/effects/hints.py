#!/usr/bin/env python3
"""Check field proposals against the shared image's writes and initializers.

This checks source write obligations, not verifier admission. Even a complete
stored-value check grants no read fact, pointer lifetime or publication proof.
"""
import argparse
import collections
import csv
import json
from pathlib import Path

SUMMARY = ['kind', 'item', 'count', 'associated_functions', 'verified_gain', 'linked_gain', 'detail']
WRITES = ['btf_id', 'offset', 'property', 'function', 'instruction', 'bytes', 'minimum', 'maximum',
          'value_kind', 'result', 'read_promotion']


def rows(path):
    with Path(path).open() as stream:
        yield from csv.DictReader(stream)


def key(row):
    return (int(row['btf_id']), int(row['offset'])) if row.get('btf_id') and row.get('offset') else None


def maximum(prop):
    if prop == 'nonnull':
        return None
    prefix = 'unsigned_max='
    if not prop.startswith(prefix) or not prop[len(prefix):].isascii() or not prop[len(prefix):].isdigit():
        raise ValueError('unsupported field property: ' + prop)
    value = int(prop[len(prefix):])
    if value >= 1 << 64:
        raise ValueError('field maximum exceeds one unsigned word')
    return value


def proposals(image, frontier):
    """Propose source-observed facts; unresolved writers remain in the audit.

    A read association does not identify the failed PC. Loop/complexity stops
    are excluded: a field observation supplies no retry or list-walk bound.
    """
    uses = collections.defaultdict(set)
    names = {}
    source_functions = 0
    for row in rows(image):
        source_functions += row['kind'] == 'function'
        slot = key(row)
        if slot and row['kind'] == 'field_read' and frontier.get(row['function']) in (
                'pointer_may_be_NULL', 'pointer_origin', 'index_range'):
            uses[slot].add(row['function'])
            names[slot] = (row['type'], row['field'])
    pointer, scalar = set(), {}
    for row in rows(image):
        slot = key(row)
        if slot not in uses or row['kind'] not in ('field_write', 'initializer'):
            continue
        if row['source'] == 'source_pointer_writer':
            pointer.add(slot)
        if row['source'] == 'source_scalar_writer':
            fact = scalar.setdefault(slot, dict(widths=set(), maximum=None))
            if row['bytes']:
                fact['widths'].add(int(row['bytes']))
            if row['maximum']:
                value = int(row['maximum'])
                fact['maximum'] = value if fact['maximum'] is None else max(value, fact['maximum'])
    result = []
    for slot, readers in sorted(uses.items()):
        classes = {frontier[name] for name in readers}
        prop = None
        if slot in pointer and classes & {'pointer_may_be_NULL', 'pointer_origin'}:
            prop = 'nonnull'
        elif slot in scalar and 'index_range' in classes:
            fact = scalar[slot]
            if len(fact['widths']) == 1:
                width = next(iter(fact['widths']))
                bound = fact['maximum']
                # A word's representation width alone is not a useful hint.
                if width in (1, 2, 4, 8) and bound is not None and bound < (1 << (8 * width)) - 1:
                    prop = 'unsigned_max=' + str(bound)
        if prop:
            result.append(dict(btf_id=slot[0], offset=slot[1], property=prop))
    return result, uses, names, source_functions


def audit(image, contracts, output):
    facts = {}
    for contract in contracts:
        slot = (int(contract['btf_id']), int(contract['offset']))
        prop = contract['property']
        limit = maximum(prop)
        if slot[0] <= 0 or slot[1] < 0 or slot in facts:
            raise ValueError('invalid or duplicate declaring field')
        facts[slot] = dict(property=prop, maximum=limit, writes=0, initializers=0, checked=0,
                           violations=0, unknown_values=0, phases=0, closed_bound=False)
    unresolved = collections.Counter()
    module_assembly_seen = False
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=WRITES, lineterminator='\n')
        writer.writeheader()
        for row in rows(image):
            if row['read_promotion'] != '0':
                raise ValueError('the source inventory cannot supply a read promotion')
            if row['kind'] == 'unknown':
                # A missing/unsupported domain must never hide an effect.
                domain = 'scalar_fields' if row['detail'] == 'count_domain=scalar_fields' else 'all_fields'
                # The protocol inventory and writer inventory can both
                # describe the same module assembly. Count that source site
                # once. Other repeated unknowns (e.g. aggregate initializer
                # elements) remain separate unresolved source spans.
                if (row['function'], row['instruction'], row['operation']) == ('@module', 'assembly', 'module_assembly'):
                    if module_assembly_seen:
                        continue
                    module_assembly_seen = True
                unresolved[domain] += 1
            slot = key(row)
            if slot not in facts:
                continue
            fact = facts[slot]
            if row['kind'] == 'field_hint':
                detail = dict(part.split('=', 1) for part in row['detail'].split('; ') if '=' in part)
                closed = detail.get('writer_graph_closed') == '1' and detail.get('unknown') == '0'
                if closed and (row['property'] == fact['property'] or
                               fact['maximum'] is not None and row['property'].startswith('unsigned_max=') and
                               maximum(row['property']) <= fact['maximum']):
                    fact['closed_bound'] = True
            if row['kind'] == 'memory_effect' and 'phase_obligation=1' in row['detail'].split('; '):
                fact['phases'] += 1
            if row['kind'] not in ('field_write', 'initializer'):
                continue
            fact['writes' if row['kind'] == 'field_write' else 'initializers'] += 1
            verdict = 'unknown_value'
            if fact['maximum'] is None:
                if row['source'] == 'source_pointer_writer':
                    if row['value_kind'] == 'null':
                        verdict = 'out_of_range'
                    elif row['value_kind'] == 'verify_nonnull_pointee':
                        verdict = 'within_bound'
            elif row['source'] == 'source_scalar_writer' and row['minimum'] and row['maximum']:
                if row['bytes'] in ('1', '2', '4', '8'):
                    lo, hi = int(row['minimum']), int(row['maximum'])
                    if 0 <= lo <= hi < 1 << (8 * int(row['bytes'])):
                        # A conservative upper bound need not be reachable.
                        # Only values entirely outside the proposal refute it;
                        # an overlapping interval leaves a proof obligation.
                        verdict = 'within_bound' if hi <= fact['maximum'] else (
                            'out_of_range' if lo > fact['maximum'] else 'unproved_bound')
            fact[{'within_bound': 'checked', 'out_of_range': 'violations', 'unknown_value': 'unknown_values',
                  'unproved_bound': 'unknown_values'}[verdict]] += 1
            writer.writerow({**{name: row.get(name, '') for name in WRITES},
                             'property': fact['property'], 'result': verdict, 'read_promotion': '0'})
    for fact in facts.values():
        fact['unresolved'] = unresolved['all_fields'] + (unresolved['scalar_fields'] if fact['maximum'] is not None else 0)
        fact['source_writes_checked'] = bool(fact['writes'] and fact['closed_bound'] and
            not (fact['violations'] or fact['unknown_values'] or fact['phases'] or fact['unresolved']))
    return facts, unresolved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('image', 'writes', 'summary'):
        parser.add_argument('--' + name, type=Path, required=True)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--frontier', type=Path, help='propose from source reads associated with retained verifier stops')
    selection.add_argument('--contracts', type=Path, help='generated JSON fields: btf_id, offset, property')
    parser.add_argument('--proposals', type=Path, help='save generated proposals for replay')
    args = parser.parse_args()
    frontier, uses, names, functions = {}, {}, {}, None
    if args.frontier:
        frontier = {row['function']: row['stop_class'] for row in rows(args.frontier)}
        fields, uses, names, functions = proposals(args.image, frontier)
    else:
        data = json.loads(args.contracts.read_text())
        if data['format'] != 1:
            raise ValueError('unsupported field contract format')
        fields = data['fields']
    if args.proposals:
        args.proposals.parent.mkdir(parents=True, exist_ok=True)
        args.proposals.write_text(json.dumps(dict(format=1, fields=fields), indent=2) + '\n')
    facts, unresolved = audit(args.image, fields, args.writes)
    summary = []
    if functions is not None:
        summary.append(dict(kind='scope', item='source_functions', count=functions))
    for slot, fact in facts.items():
        label = ':'.join(map(str, (*slot, fact['property'])))
        detail = '; '.join(name + '=' + str(fact[name]) for name in
            ('writes', 'initializers', 'checked', 'violations', 'unknown_values', 'phases', 'unresolved', 'closed_bound'))
        if slot in names:
            detail = '.'.join(names[slot]) + '; ' + detail
        summary.append(dict(kind='field_write_contract', item=label, count=int(fact['source_writes_checked']),
                            associated_functions=len(uses.get(slot, [])), detail=detail + '; read_promotion=0'))
    selected = {name for slot in facts for name in uses.get(slot, [])}
    for category, count in sorted(collections.Counter(frontier.values()).items()):
        summary.append(dict(kind='retained_stop_class', item=category, count=count,
            associated_functions=sum(frontier[name] == category for name in selected), verified_gain=0, linked_gain=0,
            detail='source association only; no accepted read fact or admission/link run' if category not in
                ('loop_bounds', 'verifier_complexity') else 'excluded; no field establishes a loop or verifier-work bound'))
    summary.extend(dict(kind='unknown_writer_domain', item=domain, count=count) for domain, count in sorted(unresolved.items()))
    for prop, count in sorted(collections.Counter('nonnull' if fact['maximum'] is None else 'unsigned_max'
                                                 for fact in facts.values()).items()):
        summary.append(dict(kind='hint_proposals', item=prop, count=count))
    for label, member in [('checked_write_values', 'checked'), ('out_of_range_write_values', 'violations'),
                          ('unknown_write_values', 'unknown_values')]:
        summary.append(dict(kind='write_observations', item=label, count=sum(fact[member] for fact in facts.values())))
    summary.append(dict(kind='hint_proposals', item='disproved_by_recorded_write_or_initializer',
                        count=sum(fact['violations'] > 0 for fact in facts.values())))
    summary.append(dict(kind='delivered', item='accepted_field_read_facts', count=0))
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    with args.summary.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=SUMMARY, lineterminator='\n')
        writer.writeheader()
        writer.writerows(summary)
    print(json.dumps(dict(proposals=len(facts), source_writes_checked=sum(f['source_writes_checked'] for f in facts.values()),
                          accepted_read_facts=0, kvm_runs=0)))


if __name__ == '__main__':
    main()
