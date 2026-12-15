# SPDX-License-Identifier: GPL-2.0-only
"""Measure the call boundary as successive groups of original bodies become local."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import run


def configurations():
    cases = {}
    for root, groups in json.loads((run.HERE / 'scheduler.json').read_text()).items():
        case = cases[root] = run.CASES[root]
        for depth, group in enumerate(groups, 1):
            inputs = group['inputs']
            case = dict(inputs=case['inputs'] + inputs,
                        members=case['members'] + inputs + group.get('bundled', []))
            cases[root + str(depth)] = case
    return cases


def edges(work, variant):
    elf = run.ELF(work / (variant + '.o'), machine=247)
    return Counter((owner, name, local) for owner, name, local, *_ in run.calls(elf)
                   if name != 'bpf_ebpfos_warn_once')


def boundaries(out, cases):
    result = {}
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
        if label not in run.CASES:
            added = set(case['inputs']) - set(previous_case['inputs'])
            assert added <= {name for _, name, local in previous if not local}
            # Every earlier call must survive in the same caller. Only the
            # selected imports should change from undefined to defined.
            owners = {owner for owner, _, _ in previous}
            kept = Counter({k: v for k, v in current.items() if k[0] in owners})
            expected = Counter((owner, name, local or name in added)
                               for owner, name, local in previous.elements())
            assert kept == expected, (label, kept - expected, expected - kept)
        previous_case, previous = case, current
        external = [name for _, name, local in current.elements() if not local]
        result[label] = current.total() - len(external), len(external), ' '.join(sorted(set(external)))
    return result


if __name__ == '__main__':
    cases = configurations()
    if sys.argv[1] == '--report':
        _, _, job, output = sys.argv
        out = Path(output)
        counts = boundaries(out, cases)
        rows = list(run.measurements(out, cases))
        writer = csv.writer(sys.stdout, lineterminator='\n')
        writer.writerow(['case', 'variant', 'native_bytes', 'instruction_slots', 'warning_calls',
                         'published', 'first_diagnostic', 'local_calls', 'external_calls',
                         'external_targets', 'job'])
        for row in rows:
            writer.writerow((*row, *counts[row[0]], int(job)))
    else:
        tree, out = (Path(arg).resolve() for arg in sys.argv[1:])
        out.mkdir()
        run.build(tree, out, run.toolchain.path('native-component'), cases)
        print(boundaries(out, cases))
        run.compare(tree, out, cases)
        for row in run.measurements(out, cases):
            print(*row)
