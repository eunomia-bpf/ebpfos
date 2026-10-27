"""Prepare fully inlined source changes at their task syscall roots.

Resident providers are immutable task targets, not additional global patches.
Every containing body must map to one root through the native manifests.
Out-of-line internal entries and missing source ranges remain refusals. The
kernel still checks that each requested root is an actual syscall table slot.
"""
from collections import defaultdict

from runtime.link.link_units import units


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
