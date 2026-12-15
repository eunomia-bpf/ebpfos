# SPDX-License-Identifier: GPL-2.0-only
"""Measure the call boundary as successive groups of original bodies become local."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import run
from tools.eval.composition.version import defined_functions


def configurations(fair_only=False):
    plan = json.loads((run.HERE / 'scheduler.json').read_text())
    if fair_only:
        plan = {'fair': plan['fair']}
    # Paired runs compare both roots at the same depths.
    depth_limit = min(map(len, plan.values()))
    cases = {}
    for root, groups in plan.items():
        parent = root
        cases[root] = run.CASES[root]
        for depth, group in enumerate(groups[:depth_limit], 1):
            label = root + str(depth)
            cases[label] = dict(inputs=cases[parent]['inputs'] + group['inputs'],
                                blocked=group['blocked'], parent=parent)
            parent = label
    return cases


def bind_members(out, cases):
    # Include private bodies from the exact inputs passed to the linker.
    for case in cases.values():
        if 'parent' not in case:
            continue
        parent = cases[case['parent']]
        added = case['inputs'][len(parent['inputs']):]
        members = parent['members'] + added
        for name in added:
            functions = defined_functions(out / (name + '.bc'))
            assert name in functions
            members.extend(functions)
        case['members'] = list(dict.fromkeys(members))


def edges(work, variant):
    elf = run.ELF(work / (variant + '.o'), machine=247)
    return Counter((owner, name, local) for owner, name, local, *_ in run.calls(elf)
                   if name != 'bpf_ebpfos_warn_once')


def boundaries(out, cases):
    result = {}
    seen = {}
    for label, case in cases.items():
        work = out / label
        for variant in ('original', 'lowered'):
            run.object_counts(work, variant)
        current = edges(work, 'lowered')
        assert current == edges(work, 'original'), label
        manifest = json.loads((work / 'component.json').read_text())
        assert manifest['entry_points'] == [case['inputs'][0]]
        assert manifest['members'] == case['members']
        bodies = {name for _, name, local in current if local} | set(manifest['entry_points'])
        assert bodies == set(manifest['members']), (label, bodies ^ set(manifest['members']))
        if 'parent' in case:
            previous = seen[case['parent']]
            previous_case = cases[case['parent']]
            added = set(case['inputs']) - set(previous_case['inputs'])
            assert added <= {name for _, name, local in previous if not local}
            # Every earlier call must survive in the same caller. Only the
            # selected imports should change from undefined to defined.
            owners = {owner for owner, _, _ in previous}
            kept = Counter({k: v for k, v in current.items() if k[0] in owners})
            expected = Counter((owner, name, local or name in added)
                               for owner, name, local in previous.elements())
            assert kept == expected, (label, kept - expected, expected - kept)
        seen[label] = current
        external = [name for _, name, local in current.elements() if not local]
        result[label] = current.total() - len(external), len(external), ' '.join(sorted(set(external)))
    return result


if __name__ == '__main__':
    args = sys.argv[1:]
    fair_only = args[0] == '--fair'
    if fair_only:
        args = args[1:]
    cases = configurations(fair_only)
    if args[0] == '--report':
        _, job, output = args
        out = Path(output)
        bind_members(out, cases)
        counts = boundaries(out, cases)
        rows = list(run.measurements(out, cases))
        writer = csv.writer(sys.stdout, lineterminator='\n')
        writer.writerow(['case', 'variant', 'native_bytes', 'instruction_slots', 'warning_calls',
                         'published', 'first_diagnostic', 'local_calls', 'external_calls',
                         'external_targets', 'job'])
        for row in rows:
            writer.writerow((*row, *counts[row[0]], int(job)))
    else:
        tree, out = (Path(arg).resolve() for arg in args)
        out.mkdir()
        providers = run.prepare(tree, out, cases)
        bind_members(out, cases)
        run.package(tree, out, run.toolchain.path('native-component'), cases, providers)
        print(boundaries(out, cases))
        run.compare(tree, out, cases)
        for row in run.measurements(out, cases):
            print(*row)
