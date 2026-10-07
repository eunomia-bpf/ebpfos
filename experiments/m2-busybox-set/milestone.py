#!/usr/bin/env python3
"""Report subsystem candidates from read-only LLVM structure/call censuses."""
import argparse
from collections import Counter, defaultdict, deque
import csv
import json
import os
from pathlib import Path
import shlex
import subprocess
import tarfile
from canonical import digest, selection
from closure_analysis import closure, admitted_closures
from call_targets import target_graph, run_targets
from assembly_calls import assembly_graph, run_assembly, named_dependencies

ROOT = Path(__file__).resolve().parents[2]
CANDIDATES = [
    {'name': 'pipes', 'tables': ['pipeanon_fops', 'pipefifo_fops'],
     'public_files': ['fs/pipe.c'], 'config': 'built-in', 'milestone_boundary': True},
    {'name': 'ramfs file operations', 'tables': ['ramfs_file_operations'],
     'public_files': [], 'config': 'built-in'},
    {'name': 'tmpfs file operations', 'tables': ['shmem_file_operations'],
     'public_files': [], 'config': 'CONFIG_TMPFS'},
    {'name': 'tty line discipline + console write',
     'tables': ['n_tty_ops', 'tty_fops', 'console_fops'], 'public_files': [],
     'console_tables': ['univ8250_console', 'vt_console_driver'], 'config': 'CONFIG_TTY'},
    {'name': 'ramfs construction + lifecycle', 'tables': [], 'public_files': [],
     'feature_files': ['fs/ramfs/'], 'config': 'built-in', 'milestone_boundary': True},
    {'name': 'tmpfs construction + lifecycle', 'tables': [], 'public_files': [],
     'feature_files': ['mm/shmem.c'], 'config': 'CONFIG_TMPFS', 'milestone_boundary': True},
    {'name': 'tty + console construction + lifecycle', 'tables': [], 'public_files': [],
     'feature_files': ['drivers/tty/'], 'config': 'CONFIG_TTY', 'milestone_boundary': True},
    {'name': 'eventfd', 'tables': ['eventfd_fops'],
     'public_files': ['fs/eventfd.c'], 'config': 'CONFIG_EVENTFD'},
]


def archived_json(archive, suffix):
    member = next(m for m in archive.getmembers() if m.name.endswith('/' + suffix))
    return json.load(archive.extractfile(member))


def entries(candidate, structure):
    found, missing, roots = [], [], set()
    for name in candidate['tables'] + candidate.get('console_tables', []):
        tables = [t for t in structure['interfaces'] if t['global'] == name or
                  t['global'].startswith(name + '.llvm.')]
        if not tables:
            missing.append(name)
        for table in tables:
            selected = table['entries']
            if name in candidate.get('console_tables', []):
                selected = [f for m in table['members'] if m['field'] == 'write' for f in m['entries']]
                if not selected:
                    raise ValueError(f'cannot resolve declared console write member: {name}')
            found.append({'table': table['global'], 'entries': selected})
            roots.update(selected)
    roots.update(f['function'] for f in structure['functions'] if
                 f['file'] in candidate['public_files'] and not f['local'] and not f['declaration'])
    scopes = candidate.get('feature_files', [])
    in_scope = lambda file: any(file.startswith(p) if p.endswith('/') else file == p for p in scopes)
    roots.update(f['function'] for f in structure['functions'] if
                 in_scope(f['file']) and not f['declaration'])
    for table in structure['interfaces']:
        if in_scope(table.get('file', '')):
            roots.update(table['entries'])
            found.append({'table': table['global'], 'entries': table['entries']})
    return sorted(roots), found, missing


def envelope(graph, structure, roots):
    """Include statically referenced callback registrations, not just direct calls."""
    functions = {f['function']: f for f in structure['functions']}
    tables = {t['global']: t for t in structure['interfaces']}
    seen, work, referenced = set(), list(roots), set()
    while work:
        name = work.pop()
        if name in seen:
            continue
        seen.add(name)
        work.extend(graph.get(name, {}).get('callees', []))
        for global_name in functions.get(name, {}).get('referenced_globals', []):
            if global_name in tables:
                referenced.add(global_name)
                work.extend(tables[global_name]['entries'])
    return seen, sorted(referenced)


def shared_core(members, records, functions):
    categories = {
        'allocation/free': {'allocation', 'free'},
        'locking/IRQ': {'lock_acquire', 'lock_release', 'lock_interrupt_state', 'lock_bottom_half', 'interrupt_state'},
        'user copies': {'user_copy', 'user_copy_candidate'},
        'scheduling': set(), 'wait queues': set(),
    }
    result = {}
    for label, idioms in categories.items():
        matches = []
        for name in members:
            ids = set(records.get(name, {}).get('idioms', []))
            file = functions.get(name, {}).get('file', '')
            if (idioms & ids or
                (label == 'scheduling' and file.startswith('kernel/sched/')) or
                (label == 'wait queues' and (file == 'kernel/sched/wait.c' or
                 name.startswith(('prepare_to_wait', 'finish_wait', '__wake_up', 'add_wait_queue', 'remove_wait_queue'))))):
                matches.append(name)
        result[label] = sorted(matches)
    return result


def entry_frontiers(graph, structure, roots, records, qualified):
    """Attribute structural barriers to each entry; overlapping hubs are not gains."""
    functions = {f['function']: f for f in structure['functions']}
    tables = {t['global']: t for t in structure['interfaces']}
    adjacency = {name: set(node.get('callees', [])) for name, node in graph.items()}
    for name, function in functions.items():
        for global_name in function.get('referenced_globals', []):
            adjacency.setdefault(name, set()).update(tables.get(global_name, {}).get('entries', []))
    reached_by = defaultdict(set)
    entries = []
    parents = {}
    for root in roots:
        # Record the shortest witness, including callback-envelope edges.
        parent = {root: None}
        work = deque([root])
        while work:
            name = work.popleft()
            for callee in sorted(adjacency.get(name, [])):
                if callee not in parent:
                    parent[callee] = name
                    work.append(callee)
        members = set(parent)
        for name in members:
            reached_by[name].add(root)
        parents[root] = parent
        unavailable = sorted(n for n in members if n not in graph or graph[n]['declaration'])
        indirect = sorted(n for n in members if graph.get(n, {}).get('indirect_sites'))
        assembly = sorted(n for n in members if graph.get(n, {}).get('assembly_sites'))
        entries.append({'entry': root, 'known_direct_functions': len(closure(graph, root)),
                        'known_callback_envelope_functions': len(members),
                        'unavailable': unavailable, 'indirect_functions': indirect,
                        'assembly_functions': assembly,
                        'scoped_admitted_members': sorted(members & qualified),
                        'unproved_member_count': len(members - qualified),
                        'own_idiom_candidates': records.get(root, {}).get('idioms', []),
                        'structurally_closed': not (unavailable or indirect or assembly)})
    hubs = []
    for name, affected in reached_by.items():
        node = graph.get(name, {})
        classes = []
        if name not in graph or node['declaration']:
            classes.append('unavailable_body')
        if node.get('indirect_sites'):
            classes.append('unresolved_indirect')
        if node.get('assembly_sites'):
            classes.append('unclassified_inline_assembly')
        if not classes:
            continue
        root = min(affected)
        witness = [name]
        while parents[root][witness[-1]] is not None:
            witness.append(parents[root][witness[-1]])
        witness.reverse()
        witness_edges=[]
        for caller, callee in zip(witness, witness[1:]):
            direct=callee in graph.get(caller, {}).get('callees', [])
            callback_tables=[g for g in functions.get(caller, {}).get('referenced_globals', [])
                             if callee in tables.get(g, {}).get('entries', [])]
            witness_edges.append({'caller':caller, 'callee':callee,
                                  'kind':'direct' if direct else 'callback_envelope',
                                  'tables':[] if direct else sorted(callback_tables)})
        hubs.append({'function': name, 'classes': classes, 'entries_blocked': sorted(affected),
                     'witness': witness, 'witness_edges': witness_edges,
                     'own_idiom_candidates': [i for i in records.get(name, {}).get('idioms', [])
                                              if not i.startswith('native_effect:')]})
    return entries, sorted(hubs, key=lambda h: (-len(h['entries_blocked']), h['function']))


def measure(candidate, census, structure, outcomes, proofs=(), targets=None, assembly=None):
    graph = {r['function']: r for r in census['call_graph']}
    records = {r['function']: r for r in census['functions']}
    functions = {f['function']: f for f in structure['functions']}
    roots, tables, missing = entries(candidate, structure)
    direct = set().union(*(closure(graph, n) for n in roots)) if roots else set()
    members, callbacks = envelope(graph, structure, roots)
    qualified = admitted_closures(graph, proofs)
    unavailable = sorted(n for n in members if n not in graph or graph[n]['declaration'])
    indirect = sorted(n for n in members if graph.get(n, {}).get('indirect_sites'))
    unmeasured = sorted(n for n in members if n not in outcomes)
    idioms = Counter(i for n in members - qualified for i in records.get(n, {}).get('idioms', [])
                     if not i.startswith('native_effect:'))
    frontiers, hubs = entry_frontiers(graph, structure, roots, records, qualified)
    target_expansion = None
    if targets is not None:
        expanded_graph = target_graph(census, targets)
        expanded, _ = envelope(expanded_graph, structure, roots)
        target_records = {r['function']:r for r in targets['functions']}
        known_sites = [{'function':n, **s} for n in sorted(expanded)
                       for s in target_records.get(n, {}).get('sites', []) if s['resolved']]
        target_expansion = {'members':sorted(expanded), 'additional_members':sorted(expanded-members),
                            'resolved_sites':known_sites,
                            'additional_member_idiom_candidates':{n:records.get(n, {}).get('idioms', []) for n in sorted(expanded-members)},
                            'shared_core':shared_core(expanded, records, functions),
                            'unavailable':sorted(n for n in expanded if n not in expanded_graph or expanded_graph[n]['declaration']),
                            'indirect_functions':sorted(n for n in expanded if expanded_graph.get(n, {}).get('indirect_sites'))}
    assembly_expansion = None
    if assembly is not None:
        combined = assembly_graph(target_graph(census,targets) if targets is not None else graph,assembly)
        expanded, _ = envelope(combined,structure,roots)
        named_sites = [s for s in assembly['inline_sites'] if s['function'] in expanded and named_dependencies(s)]
        assembly_expansion = {'members':sorted(expanded), 'additional_members':sorted(expanded-members),
            'named_sites':named_sites,
            'additional_member_idiom_candidates':{n:records.get(n,{}).get('idioms',[]) for n in sorted(expanded-members)},
            'shared_core':shared_core(expanded,records,functions),
            'unavailable':sorted(n for n in expanded if n not in combined or combined[n]['declaration']),
            'indirect_functions':sorted(n for n in expanded if combined.get(n,{}).get('indirect_sites')),
            'assembly_functions':sorted(n for n in expanded if combined.get(n,{}).get('assembly_sites'))}
    return {**candidate, 'entries': roots, 'entry_tables': tables, 'missing_tables': missing,
            'known_target_expansion':target_expansion,
            'assembly_dependency_expansion':assembly_expansion,
            'configured': bool(roots), 'known_direct_functions': len(direct),
            'known_callback_envelope_functions': len(members), 'members': sorted(members),
            'referenced_callback_tables': callbacks,
            'complete_closure_size': None if not roots or missing or unavailable or indirect or any(graph.get(n, {}).get('assembly_sites') for n in members) else len(members),
            'closure_complete_admitted': sorted(members & qualified),
            'legacy_compiled': sorted(n for n in members if outcomes.get(n, {}).get('compiler_emitted') == '1'),
            'legacy_loaded': sorted(n for n in members if n in outcomes and outcomes[n]['first_failure_stage'] in ('', 'workload')),
            'legacy_unmeasured': unmeasured, 'unavailable': unavailable, 'indirect_functions': indirect,
            'assembly_functions': sorted(n for n in members if graph.get(n, {}).get('assembly_sites')),
            'blocking_idiom_candidates': dict(idioms), 'shared_core': shared_core(members, records, functions),
            'entry_frontiers': frontiers, 'structural_hubs': hubs}


def view_milestone():
    return ['## Per-process part of the first milestone', '',
        'P10 requires two complete compiled pipe variants running concurrently in two kernel views: one process creates pipes through the specialized variant while another uses the compiled Linux variant. Change the first process\'s view at its task quiescent point while the other retains its view. Both variants, their entire callee closures and the compiled entry/object-binding, migration, rollback and independent handover runtime must be stock-admitted in their real contexts. Native Linux runs separately as the differential oracle; it is not the other runtime view.', '',
        '| Binding or difference | Required evidence |', '| --- | --- |',
        '| Task entries | Per-task syscall/fault entry bindings; fork inheritance and explicit exec selection; quiescent view change without retagging existing objects |',
        '| Object operations | A pipe keeps its creating implementation behind file/inode/buffer operations, including inherited or passed descriptors used by another view; complete live-object, frame and code-reference discovery |',
        '| Registered callbacks | Wait/timer/work/IRQ effects retain the registering version, including taskless dispatch; rebind and retirement only after their complete domain drains |',
        '| Same-source specialization (level 1) | Source-semantic refinement under recorded assumptions; retire/recompile affected variants when assumptions change |',
        '| Private algorithm/layout (level 2) | Ownership/reachability proof for each affected object domain; all layout users move together, migration preserves abstract state and inverse/abort retains progress |',
        '| Shared global state (level 3) | One implementation for all views by default; different concurrent implementations require the same layout/lock protocol and a proof preserving the common invariants under arbitrary interleaving |', '',
        'The four-vCPU KVM test must include concurrent identified operations, blocked readers/writers, partial transfers, descriptor inheritance/passing, callbacks, one-process view change, a real private layout migration and switch back, and abort during publication. Compare complete ordered outputs, returns/errors and abstract final state with the separately run native oracle; no torn call or lost/duplicated operation. Other-view bindings and progress must survive. Test-only trace labels do not implement per-call dispatch.', '',
        'Current complete pipe admissions / concurrent two-view tests / task-view switches: **0/0/0**. Scoped leaf fixtures, source grouping and BTF names do not establish view-private reachability or shared-state interleaving. The [view census](VIEWS.md) records candidates and open ownership obligations; the [switching design](../../docs/idioms/component-switching.md#kernel-views-and-object-owned-implementations) separates task-view changes from object-domain retirement. The configured-function denominator counts original source functions once, not view-specific clones.', '']


def markdown(rows, manifest, raw, confirmed=0, denominator=21462, file_assembly=None, compiled_rows=None):
    available = [r for r in rows if r['configured']]
    envelope_size = lambda r: len(r['assembly_dependency_expansion']['members']) if r.get('assembly_dependency_expansion') is not None else r['known_callback_envelope_functions']
    smallest = min([r for r in available if r.get('milestone_boundary')], key=lambda r: (envelope_size(r), r['known_direct_functions']))
    lines = ['# First complete BusyBox subsystem: candidates', '',
        f"Matching minimal configuration: `{manifest['cohort']}` ([inputs](canonical.json)); original LLVM18.1.3 linked IR. Headline: **{confirmed}/{denominator:,} confirmed closure-complete** (checked entry contexts). No complete candidate subsystem has a completed end-state closure admission test.", '',
        *view_milestone(),
        *(['## Recorded compiler graph envelope', '',
           'This supplement joins typed static-call target bindings and the selected lifted assembly bodies with the original graph. The current lifted-body set is recorded in IDIOMS.md. All permitted binding targets remain dependencies and incomplete target sets stay open. Counts below exclude compiler binding nodes and generated dispatch helpers from source-function counts, while retaining every dependency and verification obligation. The original-IR rows below and VIEWS.md retain their original graph scope. No subsystem is admitted; fixture leaf admissions do not establish their caller contexts.', '',
           '| Candidate | Known direct source functions | Compiler callback source envelope | Scoped admitted members | Unavailable bodies / unresolved source callers / unresolved bindings |',
           '| --- | ---: | ---: | ---: | --- |',
           *[f"| {r['name']} | {r['direct_source_functions']} | {r['envelope_source_functions']} | {r['scoped_admitted_members']} | {r['unavailable_bodies']} / {r['unresolved_source_callers']} / {r['unresolved_bindings']} |" for r in compiled_rows], '',
           'The compiler envelope is a separate graph: original known-target/MC site inventories cannot be applied as if those call sites were unchanged after lowering. They remain obligations in the original-IR tables below. The original MC construction/lifecycle ranking recommends pipes, with exact complete closure unresolved. Full compiler-envelope sets and idiom/shared-core lists are in compiled-milestone.json. These counts are structural obligations, not verifier outcomes.', ''] if compiled_rows else []),
        '## Size and admission evidence', '',
        'The exact complete closure is **unresolved** whenever an indirect target, unavailable body or opaque assembly remains. Known direct counts include unavailable function names. They omit unresolved call targets. The callback envelope additionally includes every callback in a statically referenced table, recursively; it can include unused callbacks and is not an exact dynamic call set. It still cannot resolve callbacks supplied at run time or calls hidden in assembly. An absent feature is N/A, never a zero-sized winning candidate.', '',
        '| Candidate | Entries | Known direct closure | Static callback envelope | Exact complete closure | Confirmed compiled + admitted closure members | Legacy individually emitted / loaded / unmeasured | Unavailable / indirect functions |',
        '| --- | ---: | ---: | ---: | --- | ---: | --- | --- |']
    for r in rows:
        if not r['configured']:
            lines.append(f"| {r['name']} | — | — | — | N/A: {r['config']}=n | — | — | — |")
            continue
        exact = r['complete_closure_size'] if r['complete_closure_size'] is not None else 'Unresolved'
        lines.append(f"| {r['name']} | {len(r['entries'])} | {r['known_direct_functions']} | {r['known_callback_envelope_functions']} | {exact} | {len(r['closure_complete_admitted'])} | {len(r['legacy_compiled'])} / {len(r['legacy_loaded'])} / {len(r['legacy_unmeasured'])} | {len(r['unavailable'])} / {len(r['indirect_functions'])} |")
    lines += ['',
        'Legacy counts project the previous-cohort whole-round records by exact function name; they are not current-pin or end-state admissions, and may include test-entry plumbing. They cannot be subtracted from the closure as completed work. Unmeasured includes shared helpers outside that old census. Confirmed member counts join completed leaf closures in their checked fixture-entry contexts; they do not establish those leaves in this candidate caller context, or subtract them as completed subsystem work. A complete candidate needs every body, dependency and its linked entries admitted together with no native imports.', '',
        '## Recommendation', '',
        f"**{smallest['name']} is the recommended full-feature candidate to resolve: it has the smallest measured dependency envelope among construction/lifecycle boundaries ({envelope_size(smallest)} function names including supplementary MC-observed targets; original static callback envelope {smallest['known_callback_envelope_functions']}, direct lower bound {smallest['known_direct_functions']}).** It is not yet a proven smallest complete closure. The exact ranking cannot be established until the open targets/bodies below are resolved. Eventfd is disabled and therefore not a BusyBox dependency of this image.", '',
        'Requested ramfs/tmpfs file-operation rows are supplemented with conservative construction/lifecycle boundaries: every defined function and declared callback table in fs/ramfs/, mm/shmem.c or drivers/tty/, respectively. This avoids recommending an isolated file-ops slice as a complete filesystem. Pipes include both ops tables and every nonlocal fs/pipe.c definition, including construction, buffer management and syscall entries. TTY requested path includes n_tty_ops, tty_fops, console_fops and the configured VT/8250 console write callbacks; the lifecycle row includes the configured tty driver bodies too. Source-scope seeding may include helpers unreachable from public entries; whole-subsystem entry/assembly resolution is still required.', '',
        '## Entry definitions', '',
        '| Candidate | Declared tables/members | Source entries (first 30 for lifecycle scopes) |', '| --- | --- | --- |']
    for r in rows:
        tables = '; '.join(t['table']+': '+', '.join(t['entries']) for t in r['entry_tables'][:8])
        if len(r['entry_tables']) > 8:
            tables += f"; … ({len(r['entry_tables'])} tables, complete list in raw JSON)"
        table_entries = {f for t in r['entry_tables'] for f in t['entries']}
        lines.append(f"| {r['name']} | {tables or 'Absent'} | {', '.join([n for n in r['entries'] if n not in table_entries][:30]) or 'None'} |")
    lines += ['', '## Smallest entry envelopes', '',
        'Each row is one selected source entry, not the complete subsystem. Counts use the same original direct graph and static callback envelope as above. Scoped member admissions cannot be subtracted as caller-context proofs. Missing bodies, unresolved calls and opaque assembly overlap. The smallest eight entries per candidate are shown; every entry and barrier list is in the raw JSON.', '',
        '| Candidate | Source entry | Direct / callback envelope | Scoped admitted members | Unavailable / indirect / assembly bodies | Own idiom candidates |',
        '| --- | --- | ---: | ---: | ---: | --- |']
    for r in available:
        for entry in sorted(r['entry_frontiers'], key=lambda e: (e['known_callback_envelope_functions'], e['entry']))[:8]:
            ids=[i for i in entry['own_idiom_candidates'] if not i.startswith('native_effect:')]
            no_idiom=('None detected; private fixture admitted, subsystem caller unmeasured'
                      if entry['entry'] in entry['scoped_admitted_members'] else
                      'None detected; entry proof unmeasured')
            lines.append(f"| {r['name']} | `{entry['entry']}` | {entry['known_direct_functions']} / {entry['known_callback_envelope_functions']} | {len(entry['scoped_admitted_members'])} | {len(entry['unavailable'])} / {len(entry['indirect_functions'])} / {len(entry['assembly_functions'])} | {', '.join(ids) or no_idiom} |")
    lines += ['', '## Structural blocker hubs by entries affected', '',
        'A root is affected if its known callback envelope reaches the named barrier, including through a cycle. These counts rank attribution, not functions newly admitted by fixing one hub: other barriers and the entire caller-context proof remain. Witnesses are shortest paths in the direct-plus-static-callback graph; a callback edge records a possible referenced registration, not an observed invocation. Assembly counts include all inline assembly recorded by the census, which does not classify its semantics or already-supported compiler barriers; they are not verifier rejection counts. Top three hubs in each class per candidate are shown; complete counts, affected entry names and full witnesses are in raw JSON.', '',
        '| Candidate | Structural barrier class | Blocking function | Entries affected / selected | Witness |',
        '| --- | --- | --- | ---: | --- |']
    for r in available:
        for kind in ['unavailable_body', 'unresolved_indirect', 'unclassified_inline_assembly']:
            for hub in [h for h in r['structural_hubs'] if kind in h['classes']][:3]:
                path=hub['witness']
                witness=' → '.join(path if len(path)<=8 else path[:3]+['…']+path[-3:])
                expansions=[edge for edge in hub['witness_edges'] if edge['kind']=='callback_envelope']
                if expansions:
                    witness+='; possible table edges: '+', '.join(edge['caller']+' → '+edge['callee']+' via '+','.join(edge['tables']) for edge in expansions)
                lines.append(f"| {r['name']} | {kind} | `{hub['function']}` | {len(hub['entries_blocked'])} / {len(r['entries'])} | {witness} |")
    if any(r.get('known_target_expansion') is not None for r in available):
        lines += ['', '## Read-only known-target expansion', '',
            'The additional C++ target census resolves complete PHI/select alternatives and immutable initializer loads, without changing IR or generating dispatch. This expands the static callback envelope and removes only sites with every target known. All possible targets are included. Mutable tables, partial/cyclic flows and unknown callbacks stay open. It is a supplementary dependency view, not a compilation, stock admission or exact dynamic closure; the main admission/idiom joins remain on the original conservative graph. [Per-site census and unknown reasons](CALL-TARGETS.md).', '',
            '| Candidate | Expanded envelope | Additional names | Resolved formerly indirect sites | Unavailable / still indirect functions |',
            '| --- | ---: | ---: | ---: | --- |']
        for r in available:
            expansion = r.get('known_target_expansion')
            if expansion is not None:
                lines.append(f"| {r['name']} | {len(expansion['members'])} | {len(expansion['additional_members'])} | {len(expansion['resolved_sites'])} | {len(expansion['unavailable'])} / {len(expansion['indirect_functions'])} |")
    if any(r.get('assembly_dependency_expansion') is not None for r in available):
        lines += ['', '## MC-observed assembly dependencies', '',
            'LLVM MC identifies calls and branches hidden from the IR call graph. The supplement adds observed external named transfers to the known-target/static-callback envelope, including literal targets from partial or unexpanded templates. Local labels and unnamed/register/memory/arithmetic targets do not supply a function edge. All assembly sites remain open; no byte sequence is certified, and module assembly remains separately unattributed. These are possible additional obligations, not exact closures or admissions. [Census, opcodes and limits](ASSEMBLY-CALLS.md).', '',
            '| Candidate | Expanded names | Added names | Named transfer sites | Unavailable / indirect / assembly functions | Added dependencies |',
            '| --- | ---: | ---: | ---: | --- | --- |']
        for r in available:
            extra = r.get('assembly_dependency_expansion')
            if extra is not None:
                lines.append(f"| {r['name']} | {len(extra['members'])} | {len(extra['additional_members'])} | {len(extra['named_sites'])} | {len(extra['unavailable'])} / {len(extra['indirect_functions'])} / {len(extra['assembly_functions'])} | {', '.join(extra['additional_members']) or 'None'} |")
    lines += ['', '## Blocking idiom candidates in the remaining envelope', '',
        'Counts include every body in the static envelope, not merely BusyBox-traced roots. Native_effect:* descriptions are excluded: actual callee code must compile. These are observed idiom candidates, not exhaustive causal proofs of every rejection.', '',
        '| Candidate | Idiom → number of bodies |', '| --- | --- |']
    for r in available:
        lines.append(f"| {r['name']} | {'; '.join(i+': '+str(c) for i,c in sorted(r['blocking_idiom_candidates'].items(), key=lambda x: (-x[1],x[0])))} |")
    lines += ['', '## Shared core pulled into each envelope', '',
        'API/debug-scope classifications come from IDIOMS.md\'s C++ census. Scheduling and waits additionally use LLVM debug source paths and named wait APIs. A function can appear in several categories. Full lists, not just these examples, are in the raw JSON.', '',
        '| Candidate | Class | Bodies | Examples |', '| --- | --- | ---: | --- |']
    for r in available:
        for kind, names in r['shared_core'].items():
            lines.append(f"| {r['name']} | {kind} | {len(names)} | {', '.join(names[:12])} |")
    lines += ['', '## Open dependencies', '',
        '| Candidate | Unavailable bodies (first 20) | Functions with unresolved indirect calls (first 20) | Opaque assembly functions |', '| --- | --- | --- | ---: |']
    for r in available:
        lines.append(f"| {r['name']} | {', '.join(r['unavailable'][:20])} | {', '.join(r['indirect_functions'][:20])} | {len(r['assembly_functions'])} |")
    lines += ['',
        'The [known inline-owner census](INLINE-OWNERS.md) adds positive containing-function obligations when replacing inlined source implementations. It is partial original-IR attribution, not additional callees, admitted bodies, live frames or measured calls. Candidate counts remain unchanged; later compiler inlining needs retained lineage too.', '',
        'The supplementary [file-assembly frontier](FILE-ASSEMBLY.md) attributes unavailable image bodies without granting compilation or admission credit. Linux mutable static-call entries require exhaustive compiled targets and source updater/publication semantics; their initial decoded jumps do not resolve runtime target sets.', '']
    if file_assembly is not None:
        from file_assembly_frontier import candidate_table
        lines += ['## File-assembly attribution of unavailable names', '',
                  candidate_table(file_assembly['candidates']), '',
                  'Counts use the supplementary MC dependency envelopes. Categories partition unavailable names, not all blocking functions. A matching assembled object is still uncompiled/unadmitted in these candidate contexts. None of these measurements removes a structural barrier or establishes a complete closure.', '']
    lines += [
        f"Raw: `results/{raw.name}.tar.gz` retains exact entry/table selection, all closure members and blockers, configured feature evidence and legacy outcomes. Original graph/ELF census: `results/m2-closure-census-20261006.tar.gz`; original source-structure inventory: `results/m2-switching-design-20261006.tar.gz`. Product-path inventory is a read-only C++ LLVM pass; Python only orchestrates and reports. No native binding, substitution, fallback or generator is used. Admission columns join recorded end-state closure outcomes (caller-checked fixture scopes), not a fresh candidate compile/load. KVM switching remains untested.", '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--census-archive', type=Path, default=ROOT/'results/m2-closure-census-20261006.tar.gz')
    parser.add_argument('--reuse-structure', action='store_true')
    parser.add_argument('--reuse-call-targets', action='store_true')
    parser.add_argument('--reuse-assembly', action='store_true')
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--closure-outcomes', type=Path, default=Path(__file__).with_name('closure-outcomes.json'))
    parser.add_argument('--file-assembly-census', type=Path,
                        help='optional structured P-ASM census; attribution only, no admission credit')
    parser.add_argument('--compiled-census', type=Path,
                        help='structured compiler graph supplement; original-IR rows remain separate')
    args = parser.parse_args()
    raw = args.out.resolve(); raw.mkdir(parents=True, exist_ok=True)
    manifest, _ = selection()
    if digest(Path(manifest['ir'])) != manifest['ir_sha256']:
        raise SystemExit('matching linked IR changed')
    with tarfile.open(args.census_archive) as archive:
        census = archived_json(archive, 'census.json')
        table = next(m for m in archive.getmembers() if m.name.endswith('/latest-end-to-end.tsv'))
        text = archive.extractfile(table).read().decode()
    outcomes = {r['function']: r for r in csv.DictReader(text.splitlines(), delimiter='\t')}
    (raw/'legacy-outcomes.tsv').write_text(text)
    (raw/'canonical.json').write_text(json.dumps(manifest, indent=2)+'\n')
    config = Path(manifest['config']).read_text()
    (raw/'kernel.config').write_text(config)
    if not args.reuse_structure:
        build = ROOT/'.build/m2-idiom-census'; build.mkdir(parents=True, exist_ok=True)
        plugin = build/'structure.so'
        flags = shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','analysis','passes'],text=True))
        commands = [['clang++-18','-fPIC','-shared',str(ROOT/'tools/componentizer/idioms/structure.cpp'),'-o',str(plugin),*flags,'-Wl,-z,defs'],
                    ['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-structure-census','-disable-output',manifest['ir']]]
        (raw/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        for command in commands:
            with (raw/('build.log' if command[0]=='clang++-18' else 'structure.log')).open('w') as log:
                subprocess.run(command,env={**os.environ,'EBPFOS_STRUCTURE_OUT':str(raw/'structure.json')},stdout=log,stderr=subprocess.STDOUT,check=True)
    structure = json.loads((raw/'structure.json').read_text())
    if not args.reuse_call_targets:
        run_targets(raw, manifest)
    targets = json.loads((raw/'call-targets.json').read_text())
    if not args.reuse_assembly:
        run_assembly(raw,manifest)
    assembly = json.loads((raw/'assembly-calls.json').read_text())
    proofs=[]
    if args.closure_outcomes.exists():
        supplied=json.loads(args.closure_outcomes.read_text())
        if supplied['canonical_cohort']!=manifest['cohort'] or supplied['execution_form']!='component_closure':
            raise ValueError('closure outcomes do not use the matching source cohort/component form')
        proofs=supplied['results']
    qualified=admitted_closures({r['function']:r for r in census['call_graph']},proofs)
    rows = [measure(c, census, structure, outcomes, proofs, targets, assembly) for c in CANDIDATES]
    (raw/'milestone.json').write_text(json.dumps(rows,indent=2)+'\n')
    file_assembly=None
    if args.file_assembly_census:
        from file_assembly_frontier import measure as measure_file_assembly
        payload=args.file_assembly_census.read_bytes()
        file_assembly=measure_file_assembly(census,json.loads(payload),rows)
        (raw/'assembly-census.json').write_bytes(payload)
        (raw/'file-assembly-frontier.json').write_text(json.dumps(file_assembly,indent=2)+'\n')
    compiled_rows=None
    if args.compiled_census:
        compiled=json.loads(args.compiled_census.read_text())
        graph={r['function']:r for r in compiled['call_graph']}
        bindings={n for n,r in graph.items() if r.get('binding')}
        generated=bindings | {n for n,r in graph.items() if r.get('compiler_generated')}
        compiled_qualified=admitted_closures(graph,proofs)
        detailed=[measure(c,compiled,structure,outcomes,proofs) for c in CANDIDATES]
        (raw/'compiled-milestone.json').write_text(json.dumps(detailed,indent=2)+'\n')
        compiled_rows=[]
        for r in detailed:
            if not r['configured']: continue
            direct=set().union(*(closure(graph,n) for n in r['entries']))
            expanded={'members':r['members'], 'unavailable':r['unavailable'],
                      'indirect_functions':r['indirect_functions']}
            compiled_rows.append({'name':r['name'],'direct_source_functions':len(direct-generated),
                'envelope_source_functions':len(set(expanded['members'])-generated),
                'scoped_admitted_members':len(set(expanded['members']) & compiled_qualified),
                'unavailable_bodies':len(expanded['unavailable']),
                'unresolved_source_callers':len(set(expanded['indirect_functions'])-generated),
                'unresolved_bindings':len(set(expanded['indirect_functions']) & bindings)})
        (raw/'compiled-milestone-summary.json').write_text(json.dumps(compiled_rows,indent=2)+'\n')
        qualified=compiled_qualified
    report = markdown(rows, manifest, raw, sum(n in qualified for n in census['image_functions']), len(census['image_functions']), file_assembly, compiled_rows)
    (raw/'MILESTONE.md').write_text(report)
    if args.publish:
        Path(__file__).with_name('MILESTONE.md').write_text(report)
    print(json.dumps([{k:r[k] for k in ['name','configured','known_direct_functions','known_callback_envelope_functions','complete_closure_size']} for r in rows]))


if __name__ == '__main__':
    main()
