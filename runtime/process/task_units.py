"""Prepare source changes at their task syscall roots.

Resident providers are immutable task targets, not additional global patches.
Every containing body must map to one root through the native manifests.
The default planner admits fully inlined units. The route planner also admits
closed private direct-call paths with unchanged read-only callers. Missing
source ranges remain refusals; the kernel checks actual syscall table slots.
"""
from collections import defaultdict

from runtime.link.link_units import units


def prepare_routes(inventory, changes, generations, contracts, manifests):
    """Close private direct-call paths compiled as separate native functions.

    The compiler permits only unchanged read-only forwarding callers. Each
    changed helper still needs its actual source effect contract. Final native
    definitions and every old containing body are checked here; the kernel
    checks the syscall slots, root prototypes and code lifetimes.
    """
    rows = units(inventory)
    by_source = defaultdict(list)
    definitions = defaultdict(list)
    for row in rows:
        by_source[row['source_name']].append(row)
        for symbol in row['native_definitions']:
            definitions[symbol].append(row)
    entries = defaultdict(list)
    for entry in inventory['entries']:
        entries[entry['symbol']].append(entry)
    failures, copies, roots = [], set(), set()
    requested = set(changes)
    if not requested or len(generations) != 2 or len(contracts) != 2:
        return dict(status='blocked', functions=sorted(requested), roots=[],
                    containing_bodies=[], refusals=[dict(reason='incomplete_route_generation')])
    bindings = {}
    resident = defaultdict(set)
    for index, manifest in enumerate(manifests):
        for line in manifest.splitlines():
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            fields = line.split()
            if len(fields) != 3:
                raise ValueError('native manifest needs three symbols per row')
            if index == 0:
                if fields[0] in bindings:
                    raise ValueError('duplicate route root')
                bindings[fields[0]] = fields[1:]
            else:
                resident[fields[0]].update(fields)
    members = set()
    helpers = []
    first_roots = set(generations[0].get('roots', []))
    for index, generation in enumerate(generations):
        if set(generation.get('changes', [])) != requested:
            failures.append(dict(reason='route_changes_differ'))
        current = set(generation.get('members', []))
        if members and members != current:
            failures.append(dict(reason='route_members_differ'))
        members.update(current)
        if set(generation.get('roots', [])) != first_roots:
            failures.append(dict(reason='route_roots_differ'))
        roots.update(generation.get('roots', []))
        if index >= len(contracts) or not contracts[index].get('allowed'):
            failures.append(dict(reason='route_source_contract_refused'))
        functions = {row['source']: row for row in generation.get('functions', [])}
        if not requested.issubset(functions) or not roots.issubset(functions):
            failures.append(dict(reason='route_definition_missing'))
        targets = {row['target'] for row in functions.values()}
        for name, row in functions.items():
            target = row['target']
            copies.add(target)
            if len(definitions[target]) != 1 or len(entries[target]) != 1:
                failures.append(dict(symbol=target, reason='missing_or_ambiguous_route_body'))
            if row.get('root') and (name not in bindings or bindings[name][index] != target):
                failures.append(dict(symbol=target, reason='route_root_binding_differs'))
            if name in requested:
                helpers.append(target)
            elif not row.get('forwarder') or len(row.get('callees', [])) != 1 or row['callees'][0] not in targets:
                failures.append(dict(symbol=target, reason='route_caller_not_forwarder'))
            for callee in row.get('callees', []):
                if callee in targets:
                    continue
                imports=by_source[callee]
                if len(imports)!=1 or imports[0].get('unresolved_native_ranges') or imports[0].get('unresolved_inline_records'):
                    failures.append(dict(function=callee, reason='unresolved_original_import_unit'))
                elif targets.intersection(imports[0]['native_copies']):
                    failures.append(dict(function=callee, reason='original_import_copied_into_route'))
    allowed = set()
    for root in roots:
        allowed.add(root)
        allowed.update(resident[root])
    for name in members:
        candidates = by_source[name]
        if len(candidates) != 1:
            failures.append(dict(function=name, reason='ambiguous_original_route_member'))
        else:
            allowed.update(candidates[0]['native_definitions'])
    for name in requested:
        candidates = by_source[name]
        if len(candidates) != 1:
            failures.append(dict(function=name, reason='missing_original_route_unit'))
            continue
        row = candidates[0]
        failures.extend(dict(function=name, **failure) for failure in row['refusals']
                        if failure['reason'] != 'missing_entry')
        copies.update(row['symbols'])
        for symbol in row['symbols']:
            if symbol not in allowed:
                failures.append(dict(symbol=symbol, reason='unmapped_original_route_body'))
    return dict(status='blocked' if failures else 'prepared', functions=sorted(requested),
                roots=sorted(roots), routing_members=sorted(members),
                containing_bodies=sorted(copies), native_helper_targets=helpers,
                refusals=failures, out_of_line_private_routes=True,
                scope='closed private helper paths through unchanged read-only callers; native source contracts and kernel syscall-slot checks required')


def prepare(inventory, changes, manifests):
    rows = units(inventory)
    by_name = {row['function']: row for row in rows}
    by_source = defaultdict(list)
    for row in rows:
        by_source[row['source_name']].append(row)
    owners = defaultdict(set)
    targets = {}
    for index, manifest in enumerate(manifests):
        for line in manifest.splitlines():
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            fields = line.split()
            if len(fields) != 3:
                raise ValueError('native manifest needs three symbols per row')
            root = fields[0]
            if index == 0:
                if root in targets:
                    raise ValueError('duplicate source in selected native manifest')
                targets[root] = fields[1:]
            for symbol in fields:
                owners[symbol].add(root)
    selected, roots, failures, copies = [], set(), [], set()
    for name in sorted(set(changes)):
        row = by_name.get(name)
        if row is None:
            candidates = by_source.get(name, [])
            if len(candidates) == 1:
                row = candidates[0]
            else:
                failures.append(dict(function=name, reason='missing_or_ambiguous_source_unit'))
                continue
        selected.append(row['function'])
        for symbol in row['native_definitions']:
            failures.append(dict(function=name, symbol=symbol,
                                 reason='out_of_line_internal_entry'))
        # Task selection changes a table, not these bodies' entry instructions.
        # A missing NOP is immaterial only after its entire containing body
        # has been accounted for by a unique task root below.
        failures.extend(dict(function=name, **failure) for failure in row['refusals']
                        if failure['reason'] != 'missing_entry')
        for symbol in row['symbols']:
            copies.add(symbol)
            candidates = owners[symbol]
            if len(candidates) != 1:
                failures.append(dict(function=name, symbol=symbol,
                                     reason='unmapped_or_ambiguous_task_body'))
            else:
                roots.update(candidates)
        row_roots = set().union(*(owners[symbol] for symbol in row['symbols']))
        for root in row_roots:
            if root not in targets or not set(targets[root]).issubset(row['symbols']):
                failures.append(dict(function=name, root=root,
                                     reason='target_omits_changed_source'))
    if not changes:
        failures.append(dict(reason='empty_source_selection'))
    return dict(functions=selected, roots=[] if failures else sorted(roots),
                containing_bodies=sorted(copies), refusals=failures,
                status='blocked' if failures else 'prepared',
                scope='fully inlined task source units; kernel syscall-slot checks and version contracts still required')
