#!/usr/bin/env python3
"""Report existing LLVM-census closures of Linux switching-related operations.

The operations are measurement examples, not a runtime API or native bindings.
"""
import argparse
from collections import Counter, deque
import json
from pathlib import Path
import tarfile
from canonical import digest, selection
from closure_analysis import admitted_closures, closure, dependency_order

OPERATIONS = {
    'task scheduling': ['schedule', '__schedule'],
    'RCU grace period': ['synchronize_rcu'],
    'timer effects': ['timer_init_key', '__mod_timer', 'timer_delete_sync', '__try_to_del_timer_sync'],
    'hrtimer effects': ['__hrtimer_setup', 'hrtimer_start_range_ns', 'hrtimer_cancel'],
    'work effects': ['queue_work_on', 'cancel_work_sync', '__flush_work'],
    'instruction publication': ['smp_text_poke_batch_finish', 'smp_text_poke_sync_each_cpu', 'bpf_arch_text_poke'],
    'storage allocation': ['__kmalloc_noprof', 'kfree'],
    'verification and JIT': ['bpf_check', 'bpf_int_jit_compile'],
}


def archived_json(path, suffix):
    with tarfile.open(path) as archive:
        members = [m for m in archive.getmembers() if m.name.endswith('/' + suffix)]
        if len(members) != 1:
            raise ValueError(f'expected one {suffix}: {path}')
        return json.load(archive.extractfile(members[0]))


def witness(graph, root, targets):
    """Retain a shortest direct-edge witness, including an unavailable endpoint."""
    parents, work = {root: None}, deque([root])
    while work:
        name = work.popleft()
        if name in targets:
            path = [name]
            while parents[path[-1]] is not None:
                path.append(parents[path[-1]])
            return list(reversed(path))
        for callee in sorted(graph.get(name, {}).get('callees', [])):
            if callee not in parents:
                parents[callee] = name
                work.append(callee)
    return []


def measure(graph, records, qualified, candidates, operations=OPERATIONS):
    rows = []
    for duty, roots in operations.items():
        for root in roots:
            members = closure(graph, root)
            unavailable = sorted(n for n in members if n not in graph or graph[n]['declaration'])
            indirect = sorted(n for n in members if graph.get(n, {}).get('indirect_sites'))
            assembly = sorted(n for n in members if graph.get(n, {}).get('assembly_sites'))
            unproved = members - qualified
            idioms = Counter(i for n in unproved for i in set(records.get(n, {}).get('idioms', []))
                             if not i.startswith('native_effect:'))
            layers, cyclic = dependency_order(graph, members)
            candidate_membership = []
            for candidate in candidates:
                if not candidate.get('configured'):
                    continue
                envelope = set(candidate['assembly_dependency_expansion']['members'])
                if root in envelope:
                    candidate_membership.append(candidate['name'])
            row = {'duty': duty, 'root': root, 'root_body_available': root in graph and not graph[root]['declaration'],
                   'known_direct_members': sorted(members), 'complete_closure_size': None,
                   'scoped_admitted_members': sorted(members & qualified),
                   'unproved_members': sorted(unproved), 'unavailable': unavailable,
                   'indirect_functions': indirect, 'assembly_functions': assembly,
                   'blocking_idiom_candidates': dict(sorted(idioms.items(), key=lambda item: (-item[1], item[0]))),
                   'dependency_layers': layers, 'cyclic_or_cycle_dependent': cyclic,
                   'candidate_envelopes_with_root': candidate_membership,
                   'witnesses': {kind: witness(graph, root, set(targets)) for kind, targets in
                       [('unavailable', unavailable), ('indirect', indirect), ('assembly', assembly)]}}
            if row['root_body_available'] and not (unavailable or indirect or assembly):
                row['complete_closure_size'] = len(members)
            rows.append(row)
    return rows


def markdown(rows):
    lines = ['# Switching source-operation closure obligations — 2026-10-07', '',
        'These are **measured Linux source operations related to switching duties**, '
        'not a selected runtime implementation, complete prerequisite set or native-call API. '
        'The future runtime and every callee must themselves be compiled and admitted. '
        'Existing scoped leaf admissions do not admit these untested callers. '
        'No execution, admission, code patch, effect reversal or component switch is added.', '',
        'Inputs are the original saved canonical LLVM call/idiom census and the current '
        'same-program closure ledger. The milestone archive supplies incomplete candidate '
        'envelopes with known MC dependencies. Each row follows all known direct source '
        'edges, including unavailable endpoints. Indirect functions and assembly functions '
        'are counted separately; these obligations overlap. Callback target expansion is '
        'not included in this direct closure count. Unknown targets can make the actual '
        'closure larger. No exact complete size is assigned to an open row.', '',
        '## Source operation counts', '',
        '| Duty / original root | Known direct names | Scoped admitted members | Unproved names | Unavailable | Indirect functions | Assembly functions |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in rows:
        lines.append(f"| {row['duty']} / `{row['root']}` | " + ' | '.join(str(len(row[k])) for k in
            ['known_direct_members', 'scoped_admitted_members', 'unproved_members',
             'unavailable', 'indirect_functions', 'assembly_functions']) + ' |')
    common = [row['root'] for row in rows
              if row['known_direct_members'] == rows[0]['known_direct_members']]
    lines += ['', 'Exact member-set comparison finds the same ' +
              str(len(rows[0]['known_direct_members'])) + '-name direct envelope for ' +
              ', '.join('`' + root + '`' for root in common) +
              '. Shared dependencies are counted once within each row; these six '
              'rows are not six independent populations. This equality does not '
              'resolve the recorded unknown targets or admit any root.']
    lines += ['', 'Counts are distinct function names per row, not disjoint populations, '
        'measured failures or predicted gains. Scoped admitted members remain tied to their '
        'private entry contexts. A source operation having no admitted root is unmeasured '
        'as a whole closure, not established rejected. A missing root may be absent or '
        'represented by another inline/alias form; this report supplies no substitution.', '',
        '## Blocking idiom candidates and direct witnesses', '',
        '| Root | Top closure-wide unproved idiom candidates (functions) | First structural witness |',
        '| --- | --- | --- |']
    for row in rows:
        candidates = ', '.join(f'{name} ({count})' for name, count in
                               list(row['blocking_idiom_candidates'].items())[:6]) or 'No detected idiom'
        paths = '; '.join(kind + ': ' + ' → '.join('`' + name + '`' for name in path)
                          for kind, path in row['witnesses'].items() if path)
        lines.append(f"| `{row['root']}` | {candidates} | {paths or 'No structural barrier in recorded direct graph'} |")
    lines += ['', 'Raw `operations.json` retains every member, unproved member, idiom count, '
        'candidate-envelope membership, shortest witness, leaf-first layer and residual '
        'cycle/dependent set. Source effect labels are descriptive; they are not independent '
        'design targets or permission to call native code. All callees must be compiled too.', '',
        '## Switching interpretation and limits', '',
        '- Scheduling/RCU code must have admitted closures in the actual entry contexts. '
        'An RCU grace period alone is not a certificate that suspended task/interrupt frames '
        'or layout/code references are gone. The SSA wait census is partial caller-local state.',
        '- Timer/work cancellation or flushing does not by itself establish an inverse '
        'effect. Callback identity, the owning registration, pending/fired state and already '
        'committed output must be accounted for. Drain progress and arrivals survive an abort; '
        'rollback cannot erase work that committed before the migration checkpoint.',
        '- Instruction publication requires a verified compiled protocol and single-instruction '
        'KOperation semantics with CPU visibility and context arguments. Existing Linux text '
        'routines are source measurements only; no native patch path or post-codegen admission '
        'repair is built or proposed.',
        '- Allocation closure size does not establish owned live-object enumeration, escaped '
        'reference migration or abstract-state preservation. The current generator theorem '
        'covers supported retained scalar values conditionally, not every kernel object.',
        '- The stock verifier and JIT must eventually be compiled components themselves. '
        'Source graph sizes do not prove that bootstrap, self-admission or independent handover '
        'works. No custom verifier, interpreter, JIT or code cache is introduced.', '',
        'The runtime implementation has not been selected/generated here. Additional '
        'hardware-entry, migration, input parking, object/reference discovery, effect ledger '
        'and handover functions are still missing, so a complete runtime dependency closure '
        'cannot yet be measured. This table is an evidence-backed diagnostic of known source '
        'work, not a claim that compiling its roots would suffice for safe switching.', '',
        'Complete subsystem admissions / concurrent KVM switches: **0 / 0**. '
        'The current [STATUS.md](STATUS.md) headline and [MILESTONE.md](MILESTONE.md) '
        'candidate recommendation retain their scoped evidence. '
        '[Component-switching design](../../docs/idioms/component-switching.md), '
        '[effect catalog](../../docs/idioms/effect-ledger-catalog.md), '
        '[wait obligations](WAIT-CONTINUATIONS.md).', '',
        'Raw: `results/m2-switching-operation-closures-20261007.tar.gz`; Python reads '
        'structured C++ census output only. No source/IR text parsing or product lowering. '
        'Archive payloads are read back and hash-checked before expanded own output is removed.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--census-archive', type=Path, default=Path('results/m2-closure-census-20261006.tar.gz'))
    parser.add_argument('--milestone-archive', type=Path, default=Path('results/m2-range-dynptr-round-20261007.tar.gz'))
    parser.add_argument('--outcomes', type=Path, default=Path(__file__).with_name('closure-outcomes.json'))
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    manifest, _ = selection()
    census = archived_json(args.census_archive, 'census.json')
    supplied = json.loads(args.outcomes.read_text())
    if supplied['canonical_cohort'] != manifest['cohort'] or supplied['execution_form'] != 'component_closure':
        raise ValueError('wrong source cohort or execution form')
    graph = {f['function']: f for f in census['call_graph']}
    records = {f['function']: f for f in census['functions']}
    qualified = admitted_closures(graph, supplied['results'])
    candidates = archived_json(args.milestone_archive, 'milestone.json')
    rows = measure(graph, records, qualified, candidates)
    (args.out / 'operations.json').write_text(json.dumps(rows, indent=2) + '\n')
    document = markdown(rows)
    (args.out / 'SWITCHING-CLOSURES.md').write_text(document)
    (args.out / 'input.json').write_text(json.dumps({
        'canonical_ir_sha256': manifest['ir_sha256'],
        'census_archive': str(args.census_archive), 'census_archive_sha256': digest(args.census_archive),
        'milestone_archive': str(args.milestone_archive), 'milestone_archive_sha256': digest(args.milestone_archive),
        'closure_outcomes_sha256': digest(args.outcomes), 'configured_admitted': len(qualified),
        'graph_scope': 'Recorded direct calls only; unknown indirect/assembly/callback targets stay open.'}, indent=2) + '\n')
    if args.publish:
        Path(__file__).with_name('SWITCHING-CLOSURES.md').write_text(document)
    print(json.dumps([{'root': r['root'], 'direct_names': len(r['known_direct_members']),
                      'admitted_members': len(r['scoped_admitted_members']),
                      'complete_size': r['complete_closure_size']} for r in rows], indent=2))


if __name__ == '__main__':
    main()
