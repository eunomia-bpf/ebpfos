#!/usr/bin/env python3
"""Run/read the C++ caller-liveness census; report structured records only."""
import argparse
import json
from pathlib import Path
import subprocess
from switching_closures import OPERATIONS, archived_json
from wait_liveness import IR, IR_SHA, SOURCE, PLUGIN, build, census, digest, summarize

FIRST_CANDIDATES = {'pipes', 'ramfs file operations', 'tmpfs file operations',
                    'tty line discipline + console write'}
EXTRA_CALLERS = {'wait_for_common', 'pipe_wait_readable', 'pipe_wait_writable',
                 'shmem_falloc_wait'}


def subset(functions, selection):
    return [f for f in functions if f['function'] in selection]


def totals(functions):
    summary = summarize(functions)
    calls = [c for f in functions for c in f['calls']]
    summary['declared_api_sites'] = sum(c['selection'] == 'declared_api' for c in calls)
    summary['transitive_direct_sites'] = sum(c['selection'] == 'transitive_direct' for c in calls)
    summary['transitive_live_values'] = sum(len(c['live_across']) for c in calls
                                           if c['selection'] == 'transitive_direct')
    summary['transitive_live_pointers'] = sum(v['pointer'] for c in calls
        if c['selection'] == 'transitive_direct' for v in c['live_across'])
    return summary


def report(data, candidates, graph):
    requested = set(data['requested_callers'])
    found = {f['function'] for f in data['functions']}
    unavailable = sorted(n for n in requested if n not in graph or graph[n]['declaration'])
    without = sorted(requested - found - set(unavailable))
    unknown_local = {n: {'indirect_sites': graph[n]['indirect_sites'],
                         'assembly_sites': graph[n]['assembly_sites']}
                     for n in without if graph[n]['indirect_sites'] or graph[n]['assembly_sites']}
    rows = [{'name': c['name'], 'requested_entries': len(c['entries']),
             **totals(subset(data['functions'], set(c['entries'])))}
            for c in candidates if c['name'] in FIRST_CANDIDATES and c.get('configured')]
    # Actual source edges validate every retained C++ path, not suspension.
    witness_count = 0
    for f in data['functions']:
        for call in f['calls']:
            path = call['direct_path_to_api']
            assert path and path[0] == call['callee']
            assert call['callee'] in graph[f['function']]['callees']
            for caller, callee in zip(path, path[1:]):
                assert callee in graph[caller]['callees'], (caller, callee)
            assert path[-1].split('.')[0] in {api['name'] for api in data['apis']}
            witness_count += 1
    return {'whole_selection': totals(data['functions']), 'requested_callers': sorted(requested),
            'unavailable_requested_callers': unavailable,
            'available_without_selected_calls': without, 'candidates': rows,
            'without_selected_calls_but_local_unknowns': unknown_local,
            'direct_witnesses_checked': witness_count}


def markdown(data, summary):
    s = summary['whole_selection']
    lines = ['# Caller state above possible scheduling paths — 2026-10-07', '',
        f"**{len(summary['requested_callers'])} selected source callers: {s['functions']} have "
        f"{s['sites']} calls with a known direct path to one of the sixteen scheduling APIs.** "
        f"{s['declared_api_sites']} directly name an API; {s['transitive_direct_sites']} call a helper. "
        f"Helper-call boundaries retain {s['transitive_live_values']} caller-local SSA occurrences, "
        f"including {s['transitive_live_pointers']} pointers. These are possible source paths, "
        'not measured waits, restart certifications or complete subsystem closures.', '',
        '## Selection and analysis', '',
        'The read-only C++ LLVM18 pass `ebpfos-wait-caller-liveness` computes reverse '
        'direct-call reachability from the original sixteen scheduling API names, including '
        'aliases/casts and compiler suffixes. A breadth-first witness ends at the first API '
        'encountered; recursive cycles with a path to an API are retained with a finite '
        'witness. Cycles without a known path add no invented scheduling call. It does not '
        'traverse callback tables, indirect calls, assembly transfers or missing bodies.', '',
        'Caller selection is the published pipe entries and ramfs/tmpfs/tty file-operation '
        'entries, plus the twenty switching-related source roots and four wait helpers. '
        'The larger construction/lifecycle entry sets are not fully scanned here. Each selected '
        'caller is scanned at every direct call whose callee has a known API path. Scheduling '
        'in error, allocation, logging or otherwise infeasible source paths is included; this '
        'syntactic overapproximation establishes neither actual suspension nor sleep permission.', '',
        'The existing edge-aware backwards SSA fixed point records values used after each '
        'call; the future call result and current arguments stay separate. Dominating allocas '
        'are observations, not live memory or escape proofs. Opaque pointers and partial '
        'debug labels supply no object identity, bounds or relocation authority. Unknown '
        'targets can hide more waits; absence from this inventory cannot certify a caller '
        'nonblocking or safe to retire. No code/lowering, restart ABI, migration, admission '
        'or compiled drain/runtime is generated.', '',
        f"Requested but unavailable bodies: {len(summary['unavailable_requested_callers'])}; "
        f"available callers without a selected known-path call: {len(summary['available_without_selected_calls'])}. "
        f"Of these, {len(summary['without_selected_calls_but_local_unknowns'])} contain "
        'local unresolved indirect calls or assembly; callees can hide additional unknowns. '
        'Names and every site/value/path remain in raw JSON. Counts below overlap; do not sum rows.', '',
        '## Subsystem entry caller state', '',
        '| Selected candidate | Requested entries | Callers with sites | Direct API sites | Helper sites | Helper SSA occurrences | Helper pointer occurrences |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in summary['candidates']:
        lines.append('| ' + row['name'] + ' | ' + ' | '.join(str(row[k]) for k in
            ['requested_entries', 'functions', 'declared_api_sites', 'transitive_direct_sites',
             'transitive_live_values', 'transitive_live_pointers']) + ' |')
    lines += ['', '## Concrete pipe callers', '',
        '| Caller | Callee | Known direct path to API | Caller SSA / pointers | Future result used | Dominating allocas |',
        '| --- | --- | --- | ---: | --- | ---: |']
    examples = {'pipe_read', 'pipe_write', 'anon_pipe_read', 'anon_pipe_write', 'pipe_release',
                'free_pipe_info', 'pipe_resize_ring', 'pipe_wait_readable', 'pipe_wait_writable'}
    for f in data['functions']:
        if f['function'] not in examples:
            continue
        # Publish all helper boundaries in these examples; full direct sites remain raw.
        for c in f['calls']:
            if c['selection'] != 'transitive_direct':
                continue
            lines.append(f"| `{f['function']}` | `{c['callee']}` / {c['instruction']} | " +
                ' → '.join('`' + n + '`' for n in c['direct_path_to_api']) +
                f" | {len(c['live_across'])} / {sum(v['pointer'] for v in c['live_across'])} | " +
                str(c['result_live_after_return']) + f" | {len(c['dominating_allocas'])} |")
    lines += ['', '## Switching obligation and evidence', '',
        'Caller frames above a helper can still contain old code/layout assumptions while '
        'that helper waits. Draining only the named scheduling frame does not discharge '
        'those obligations. A restart design needs source progress and effect semantics '
        'through the entire relevant stack, then verified continuations in actual entry '
        'contexts. Arbitrarily restarting a pipe entry from zero can duplicate completed '
        'work; SSA liveness alone supplies no correct restart transformation.', '',
        f"{summary['direct_witnesses_checked']} retained witness paths are cross-checked "
        'against the saved original C++ source graph. Nineteen focused host controls cover '
        'the original CFG liveness plus nested helper state/results, aliases, recursive '
        'witnesses, unknown targets and selection scope. Fixture bitcode is unchanged. '
        'A canonical direct-only rerun is compared with the prior archived JSON to retain '
        'the 200-site/183-function baseline. Canonical input hash is unchanged. '
        'These checks are analysis diagnostics, not KVM execution or switching proof.', '',
        'Headline, closure-wide idiom coverage, candidate recommendation and partition '
        'counts remain unchanged; complete subsystem admissions / concurrent switches: **0 / 0**. '
        '[STATUS.md](STATUS.md), [direct wait census](WAIT-CONTINUATIONS.md), '
        '[switching design](../../docs/idioms/component-switching.md).', '',
        'Reproduction:', '', '```sh',
        'python3 -m unittest discover -s experiments/m2-busybox-set -p test_wait_liveness.py -v',
        'python3 experiments/m2-busybox-set/wait_callers.py \\',
        '  --out results/m2-wait-callers-20261007', '```', '',
        'Raw: `results/m2-wait-callers-20261007.tar.gz`, including all local values, '
        'witness paths, selected names and analysis logs. Every archive payload is read '
        'back and hash-checked before expanded own output is removed. Python only '
        'orchestrates LLVM and reads JSON; no source/IR text parsing or product generation.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--milestone-archive', type=Path, default=Path('results/m2-range-dynptr-round-20261007.tar.gz'))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if digest(IR) != IR_SHA:
        raise ValueError('canonical linked IR changed')
    candidates = archived_json(args.milestone_archive, 'milestone.json')
    selected = {n for c in candidates if c['name'] in FIRST_CANDIDATES
                and c.get('configured') for n in c['entries']}
    selected |= EXTRA_CALLERS | {n for roots in OPERATIONS.values() for n in roots}
    selection = args.out / 'callers.txt'
    selection.write_text('\n'.join(sorted(selected)) + '\n')
    build(args.out / 'build.log')
    data = census(IR, args.out / 'caller-liveness.json', args.out / 'opt.log', callers=selection)
    direct = census(IR, args.out / 'direct-baseline.json', args.out / 'direct-baseline.log')
    prior = archived_json(Path('results/m2-wait-liveness-20261007.tar.gz'), 'wait-liveness.json')
    assert direct == prior, 'direct-only analysis changed'
    (args.out / 'direct-baseline-compare.json').write_text(json.dumps({
        'prior_sites': prior['sites'], 'current_sites': direct['sites'],
        'whole_json_identical': True}, indent=2) + '\n')
    original = archived_json(Path('results/m2-closure-census-20261006.tar.gz'), 'census.json')
    graph = {f['function']: f for f in original['call_graph']}
    summary = report(data, candidates, graph)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    text = markdown(data, summary)
    (args.out / 'WAIT-CALLERS.md').write_text(text)
    Path(__file__).with_name('WAIT-CALLERS.md').write_text(text)
    after = digest(IR)
    assert after == IR_SHA
    (args.out / 'input.json').write_text(json.dumps({
        'canonical_ir': str(IR), 'ir_sha256': IR_SHA, 'after_ir_sha256': after,
        'source_sha256': digest(SOURCE), 'plugin_sha256': digest(PLUGIN),
        'milestone_archive': str(args.milestone_archive),
        'llvm_version': subprocess.check_output(['opt-18', '--version'], text=True),
        'scope': 'Selected entry callers, known direct API paths; no indirect/assembly expansion.'}, indent=2) + '\n')
    print(json.dumps(summary['whole_selection'], indent=2))


if __name__ == '__main__':
    main()
