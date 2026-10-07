#!/usr/bin/env python3
"""Run the read-only C++ census and report its join to completed KVM outcomes."""
import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tarfile

from canonical import digest, selection
from closure_analysis import historical_status

ROOT = Path(__file__).resolve().parents[2]


def archived_table(archive, suffix):
    matches = [member for member in archive.getmembers() if member.name.endswith('/' + suffix)]
    if len(matches) != 1:
        raise ValueError(f'expected one recorded {suffix}, found {len(matches)}')
    return archive.extractfile(matches[0]).read().decode()


def crosscheck(record, outcome):
    """Compare only diagnoses that identify an idiom; keep ambiguous logs unknown."""
    if not outcome or outcome['first_failure_stage'] != 'load':
        return {'status': 'not_load_rejection'}
    failure, detail = outcome['first_failure'], outcome['detail']
    ids = set(record['idioms'])
    expected = set()
    if failure == 'native_kfunc_permission':
        # These are verifier log messages, never source/IR text.
        match = re.search(r'calling kernel function (\S+) is not allowed', detail)
        if not match:
            return {'status': 'unclassified', 'reason': 'denied callee absent from diagnostic'}
        callee = match[1]
        calls = [call for call in record['native_calls'] if call['callee'] == callee]
        return {'status': 'agreement' if calls else 'disagreement', 'callee': callee,
                'reason': 'denied callee in direct native-call census' if calls else
                          'denied callee not in direct native-call census; closure, inlining or cohort drift may explain it',
                'effects': sorted({effect for call in calls for effect in call['effects']})}
    if failure == 'typed_container_offset':
        expected = {'container_of_candidate', 'list_or_tree'}
    elif failure == 'native_readonly_access':
        expected = {'kernel_field_write', 'kernel_global_write', 'allocation_escape', 'native_effect:may_write'}
    elif failure == 'pointer_integer_operation':
        expected = {'tagged_pointer_candidate', 'container_of_candidate'}
    elif failure == 'bounds_or_loop' and ('loop' in detail.lower() or 'back-edge' in detail.lower()):
        expected = {'loop_no_static_bound'}
    else:
        return {'status': 'unclassified', 'reason': 'message does not uniquely identify a measured idiom'}
    return {'status': 'agreement' if expected & ids else 'disagreement',
            'expected_any': sorted(expected), 'observed': sorted(expected & ids),
            'reason': 'structural family association, not a causal proof'}


def compiler_obligations(row):
    if row['compiler_substage']!='mc_lowering':
        return row['detail']
    return (', '.join(k+': '+str(v) for k,v in row['unsupported_site_clusters'].items())+
            '; machine dependencies: '+', '.join(row['native_machine_dependencies'])+
            '; complete machine closure unresolved')


def compiler_fixture_report(fixtures):
    if not fixtures:
        return []
    return ['## Compiler fixtures outside the configured denominator', '',
            'These test call lowering on artificial bodies. They supply zero configured Linux admissions, headline paired cases or general idiom coverage. Separate native/BPF guests and a fresh canonical stock load are retained in [compiler-fixture-diagnostics.json](compiler-fixture-diagnostics.json).', '',
            '| Fixture selection | Admitted fixture bodies | Paired cases / differences | Scope |',
            '| --- | ---: | ---: | --- |',
            *[f"| {r['selection']} | {len(r['admitted_bodies'])} | {r['paired_cases']} / {r['differences']} | {r['scope']} |" for r in fixtures], '',
            'The nested C-call fixture has byte-identical source/MC/final-IR/object replay and independently checked forty-word states. Its recorded scheduling-thunk control refused an unbound clear-direction-flag contract. V subsequently derived that state from selected original C callers; the complete scheduler/current-CPU/storage closure remains open and adds no admission. [Fixture review](ASSEMBLY-CALL-REVIEW.md), [source caller-state result](../v-verifier/TYPE-CLOSURE-RCU-DF.md).', '']


def report(census, manifest, names, outcomes, prior, raw, closure_results=(), access=None, controls=(), diagnostics=(), compilation_attempts=(), fixtures=()):
    from closure_analysis import analyze, conditional_greedy
    by_name = {r['function']: r for r in census['functions']}
    old = {r['function']: r for r in outcomes}
    records = []
    for name in names:
        record = dict(by_name[name])
        record['outcome'] = old.get(name, {})
        record['crosscheck'] = crosscheck(record, old.get(name))
        records.append(record)
    loads = [r for r in records if r['outcome'].get('first_failure_stage') == 'load']
    rejected = [r for r in records if r['outcome'].get('first_failure_stage') not in (None, '', 'workload')]
    supported = Counter(r['crosscheck']['status'] for r in loads)
    counts = Counter(i for r in records for i in r['idioms'])
    measured = analyze(census, names, old, closure_results)
    graph_overlay = measured['compilation_graph']
    admitted = measured['confirmed_closure_complete']
    share = 100 * admitted / measured['denominator']
    traced_coverage = conditional_greedy(measured['cohort_closures'])
    coverage = measured['configured_conditional_coverage']
    rows = {r['function']: r for r in measured['cohort_closures']}
    summary = {'cohort': manifest['cohort'], 'cohort_functions': len(names),
               'census_functions': len(by_name), 'joined': sum(bool(r['outcome']) for r in records),
               'unmeasured': [r['function'] for r in records if not r['outcome']],
               'load_rejected': len(loads), 'crosscheck': dict(supported),
               'image_functions': measured['denominator'],
               'confirmed_closure_complete': measured['confirmed_closure_complete'],
               'closure_tests_completed': measured['closure_tests_completed'],
               'configured_first_structural_barrier': measured['configured_first_structural_barrier'],
               'compilation_graph': graph_overlay,
               'rejected_fixture_contexts': len(controls),
               'fixture_first_stages': dict(Counter(r['first_failure_stage'] for r in controls)),
               'closure_compilation_attempts': len(compilation_attempts),
               'compiler_substages': dict(Counter(r['compiler_substage'] for r in compilation_attempts)),
               'compiler_fixture_selections': len(fixtures),
               'compiler_fixture_paired_cases': sum(r['paired_cases'] for r in fixtures),
               'uncredited_diagnostic_closures':len(diagnostics),
               'traced_conditional_coverage': traced_coverage,
               'conditional_coverage': coverage}
    for filename, value in [('joined-idioms.json', records), ('summary.json', summary),
                            ('closures.json', measured), ('greedy.json', coverage)]:
        (raw / filename).write_text(json.dumps(value, indent=2) + '\n')
    with (raw / 'per-function.tsv').open('w') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(['function', 'closure_size', 'unavailable_bodies', 'indirect_functions',
                         'closure_idioms', 'closure_compiled_admitted', 'historical_stage'])
        for r in measured['cohort_closures']:
            writer.writerow([r['function'], r['size'], ','.join(r['external_or_missing']),
                             ','.join(r['unresolved_indirect']), ','.join(r['requirements']),
                             'confirmed' if r['closure_compiled_admitted'] else 'unmeasured',
                             old.get(r['function'], {}).get('first_failure_stage', 'unmeasured')])
    compared = supported['agreement'] + supported['disagreement']
    agreement = f"{supported['agreement']}/{compared} ({100 * supported['agreement'] / compared:.1f}%)" if compared else 'unmeasured'
    overlay_lines = ([
        '## Recorded compiler graph', '',
        f"The original source census has {graph_overlay['original_linked_ir_definitions']:,} IR definitions and {graph_overlay['original_image_names_without_ir_body']} image names without original IR. This measurement joins {graph_overlay['compiler_binding_nodes']} typed compiler binding nodes, {graph_overlay.get('compiler_helper_nodes',0)} generated dispatch helpers and read-only lifted-body idioms for {', '.join('`'+n+'`' for n in graph_overlay['lifted_assembly_functions'])}. Binding nodes and generated helpers retain every dependency and verification obligation; they are not original source-function admissions or denominator entries. Every unresolved target remains open. Original source idiom rows are unchanged; no caller gains admission from a leaf or binding. The graph has {measured['linked_ir_definitions']:,} available source bodies and {len(measured['image_names_without_ir_definition'])} image names still without an available body.", '',
        'The original-IR candidate, partition and view inventories retain their stated scopes; [MILESTONE.md](MILESTONE.md) additionally reports the compiler graph envelope. Known-target/MC supplements preserve incomplete target and assembly obligations. The changed persistent ELF is not recounted.', '',
    ] if graph_overlay else [])
    lines = ['# Closure-complete kernel idiom census', '',
        f"**Confirmed closure-complete: {admitted}/{measured['denominator']:,} configured-image function symbols ({share:.4f}% established; {measured['closure_tests_completed']} end-state closure admission results supplied).** This is an evidence lower bound, not {measured['denominator'] - admitted:,} measured rejections. Boot/BusyBox as an all-eBPF kernel is untested.", '',
        f"Configuration and original LLVM18.1.3 linked IR: `{manifest['cohort']}`, [persistent inputs](canonical.json). The image has {measured['unique_image_names']:,} unique function names. Defined ELF STT_FUNC symbols are the headline denominator; labels/data are excluded, duplicate local symbols remain separate. IR-only helper bodies are still closure dependencies. All {len(names)} BusyBox-traced roots have IR measurements.", '',
        f"Raw: `results/{raw.name}.tar.gz`: per-root closure members, external/indirect barriers, dependency layers, leaf ranking and recorded verifier diagnostics. Original idioms/graph/ELF census input: `results/m2-closure-census-20261006.tar.gz`. [Retired results](../../docs/history/m2-busybox-native-route-measurements.md) contain the previous running and D_L-era measurements.", '',
        'The [subsystem milestone census](MILESTONE.md), [partition diagnostic](PARTITION.md), [known-target census](CALL-TARGETS.md), [MC assembly census](ASSEMBLY-CALLS.md) and [file-assembly frontier](FILE-ASSEMBLY.md) retain their measured scopes. Matching assembly bytes and known target symbols alone earn no admission credit. The [switching protocol](../../docs/idioms/component-switching.md) is a design with open proof/runtime obligations, not a generally handled idiom.', '',
        *overlay_lines,
        *([access, ''] if access else []),
        '## What counts', '',
        'A root counts only after its full reachable closure is compiled, linked and admitted in its execution form, with no external native implementation. A native kfunc/helper that implements a Linux callee is an external dependency, regardless of whether the old loader admitted it. Only KOperations are the machine-code exception. Indirect targets must be resolved exhaustively; absence of a direct edge is not closure completeness. The original graph is conservative: no edge is dropped on the assumption that future optimization removes it.', '',
        'Independent native-caller admission, paired in-place pilots and name-projected results do not establish component closure admission or verified compiled-to-compiled links. Their designs are not credited as generally handled idioms. Only explicitly supplied end-state component closure results qualify; this round supplies none. Native Linux remains a separately executed differential oracle.' if not closure_results else
        'Supplied component closure results are in closure-outcomes.json. Native-caller/probe results are excluded. Native Linux remains a separately executed differential oracle.', '',
        'Kernel views do not multiply the original configured-function denominator. Different linked code instances, task entries and object-operation domains require their own actual caller-context evidence; the private fixture admissions do not establish cross-view object use or a view switch. [Switching obligations](../../docs/idioms/component-switching.md#kernel-views-and-object-owned-implementations).', '',
        '## Detection and limits', '',
        'The read-only C++ LLVM pass measures linked-IR definitions and returns PreservedAnalyses::all(). Calls are resolved structurally through pointer casts and aliases. Direct callees, unresolved indirect sites, inline assembly sites and LLVM intrinsics are separate. Inline assembly and intrinsics still need semantically correct compilation; they are not certified KOperations by this census. File assembly/ELF-only functions need lifting and an explicit body census/admission join.', '',
        'Idiom candidates use API families, inlined debug scopes, typed GEPs, SSA value flow, parsed assembly output constraints and ScalarEvolution. Allocation sinks track selected values and GEP bases, excluding conditions/indexes. Lists/container offsets, RCU contexts, tags and unknown constant loop bounds are candidates, not complete ownership/lifetime proofs. Unknown untyped stores and erased macro evidence can be missed. See instruction locations and allocation sinks in census.json.', '',
        'The [known inline-owner census](INLINE-OWNERS.md) records positive original-IR source/containing-function obligations for replacement and drain. Distinct static source scopes are not merged by display name; missing metadata cannot exclude an owner. This partial attribution does not change call-closure coverage, grant admission or measure runtime call frequency. Later BPF inlining requires its own retained compiler lineage.', '',
        'Native-effect labels describe immediate callee bodies, not an independent lowering target. They are excluded from design bundles: the actual callee body and its own callees must be compiled and verified. No runtime native imports or fallback are proposed.', '',
        '## First structural barriers in the configured image', '',
        'These disjoint classes are call-graph obligations, not verifier rejections. Missing root body takes precedence, then a missing callee body, then an unresolved indirect call. An unverified closed direct graph still lacks compilation, linking and admission evidence.', '',
        '| First structural barrier | Function symbols |', '| --- | ---: |',
        *[f"| {name} | {count} |" for name, count in measured['configured_first_structural_barrier'].items()], '',
        '## Completed source closure pilots', '',
        *[f"- `{name}`: source body and complete direct closure present in one admitted program; see closure-outcomes.json for caller/context restrictions." for name in measured['qualified_functions']], '',
        'Admission was repeated on the canonical image. Paired execution used the producers’ separately identified stock-verifier test beds (the canonical image has CONFIG_NET=n and does not support this test_run). Source callees inlined by ordinary optimization require surviving instruction/debug-scope evidence in verified subprograms. A measured root that is entirely inlined additionally requires replay of the original canonical extraction and recorded compiler chain through the exact admitted object; inline scope rows alone cannot qualify it. These scoped pilots do not mark an idiom generally handled in every caller. The conditional idiom table remains a design ranking; it does not project pilot success into arbitrary pointer/lifetime contexts.', '',
        *(['## Executed diagnostics outside the confirmed headline', '',
           'These results remain visible without entering the admitted-function set or conditional idiom coverage. Ordinary inlining is part of the design; the current body-evidence join cannot qualify a source root supported only by inline debug scopes. This is an accounting limitation, not a stock-verifier rejection or permission to infer an omitted source body. [Records](closure-diagnostics.json) retain the exact scope and reason.', '',
           '| Source root | Paired cases / differences | Why uncredited | Evidence |',
           '| --- | ---: | --- | --- |',
           *[f"| `{r['function']}` | " +
             (f"{r['paired_cases']} native pairs; {r['bpf_execution_cases']} BPF arithmetic cases / {r['numeric_review_differences']} numeric differences"
              if r.get('same_function_native_differential') is False else f"{r['paired_cases']} / {r['differences']}") +
             f" | {r['reason']} | `" +
             (r['canonical_admission_evidence'] if r.get('same_function_native_differential') is False else r['source_evidence']) +
             "` |" for r in diagnostics], '',
           *(['A stock-admitted arithmetic diagnostic without a successful original native oracle supplies no qualified root or paired cases. The earlier compiler failure remains historical. See [folded assembly review](FOLDED-BLAKE-REVIEW.md).', ''] if any(r.get('same_function_native_differential') is False for r in diagnostics) else []),
           *(['Diagnostic rows with the same shared_case_group use the same paired inputs and must not be summed as separate cases. The two wait/swait constructor rows share one 1,024-case fixture selection. Previous tree diagnostics remain in the ledger history.', ''] if any(r.get('shared_case_group') for r in diagnostics) else [])] if diagnostics else []),
        *compiler_fixture_report(fixtures),
        *(['## Source-selection compiler failures', '',
           'These composed attempts stop during compilation, before stock admission and BPF KVM execution. Their compiler substage distinguishes MC lowering from BPF aggregate-ABI code generation. Count selections, not each selected root or unsupported instruction as an independent failure. They supply no admissions or paired cases and do not enter the fixture load-control count. [Records](closure-compilation-attempts.json) retain source projection checks, command return codes and diagnostic clusters.', '',
           '| Recorded selection / source group | First stage / diagnosis | Obligations in this attempt | Evidence |',
           '| --- | --- | --- | --- |',
           *[f"| {r['selection']}: {', '.join('`'+n+'`' for n in r['functions'])} | {r['first_failure_stage']}/{r['compiler_substage']}/{r['diagnosis']} | {compiler_obligations(r)} | `{r['source_evidence']}` |" for r in compilation_attempts], '',
           'A selected C-level IR graph is not a complete closure when calls remain inside assembly. RCU exposes two scheduler-thunk edges; user-memory exposes the alternative copy callee and fault fixups. Historical attempts remain separate from retries. [RCU first attempt](RCU-COMPILATION.md) and [user-memory/retry review](USER-MEMORY-COMPILATION.md) preserve the actual pass order and limits: intrinsic-loop native code generation after a failed MC attempt is not BPF admission. No unsupported instruction is discarded based on an expected fixture counter or valid-only input, and no native wrapper supplies closure credit.', ''] if compilation_attempts else []),
        '## Rejected fixture contexts', '',
        'These are current-pin source tests on the separately identified stock-verifier execution image. Count contexts, not additional rejected kernel functions: a different context of the same root may pass. These records neither reduce a confirmed private-context admission nor establish a generally handled idiom. Exact diagnoses and image identities are in [closure-controls.json](closure-controls.json).', '',
        '| Root | First stage / diagnosis | Checked context / raw failure | Evidence |',
        '| --- | --- | --- | --- |',
        *[f"| `{r['function']}` | {r['first_failure_stage']}/{r['diagnosis']} | {r['scope']}; `{r['detail']}` | `{r['source_evidence']}` |" for r in controls], '',
        '## Smallest closures missing one or two function proofs', '',
        'Search covers every configured image function, including bodies outside the BusyBox trace. Below are direct closures with one or two unadmitted source bodies. Previously admitted leaves do not establish their admission in an untested caller context; the whole caller closure still needs linking and admission together. Legacy independent-load progress is diagnostic only. Singleton leaves omit the compiled-call obligation. These examples are not one missing compiler fix away from admission.', '',
        '| Root | Full closure | Missing function proofs | Own/closure idiom blockers | Fixture context / legacy outcome |',
        '| --- | --- | ---: | --- | --- |']
    small = sorted(measured['configured_small_closures'],
                   key=lambda r: (len(r['requirements']), r['size'], r['function'] not in names, r['function']))
    almost=[r for r in small if set(r['members']) & set(measured['qualified_functions'])]
    if almost:
        def current_context(name):
            failures=[r for r in controls if r['function']==name]
            return '; '.join(r['first_failure_stage']+'/'+r['diagnosis']+' in '+r['scope'] for r in failures) if failures else 'Callee has a scoped closure admission; caller remains unmeasured in this execution form'
        lines += [f"| `{r['function']}` | {', '.join('`'+n+'`' for n in r['members'])} | {len(r['missing_function_proofs'])} | {', '.join(r['requirements']) or 'None detected'}; missing `{', '.join(r['missing_function_proofs'])}` and its caller-context/compiled-link proof | {current_context(r['function'])} |" for r in almost]
    for r in small[:12]:
        lines.append(f"| `{r['function']}` | {', '.join('`'+n+'`' for n in r['members'])} | {len(r['missing_function_proofs'])} | {', '.join(r['requirements']) or 'None detected; compilation/link/entry proof absent'} | {'; '.join(n+': '+historical_status(n, old) for n in r['members'])} |")
    lines += ['', 'Smallest nontrivial closures (two bodies) for compiled-call pilots:', '',
              '| Root | Callee | Blocking idioms |', '| --- | --- | --- |']
    for r in (v for v in small if v['size'] == 2):
        if len(r['requirements']) > 1:
            continue
        lines.append(f"| `{r['function']}` | {', '.join(n for n in r['members'] if n != r['function'])} | {', '.join(r['requirements']) or 'None detected; compilation/link/typed-entry admission unmeasured'} |")
    lines += ['', '## Per-idiom counts in traced roots', '',
        'These remain own-body counts. Closure coverage below unions every callee body, including functions outside the trace cohort.', '',
        '| Observed idiom/effect | Current traced roots | Historical load rejections |', '| --- | ---: | ---: |']
    for idiom, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| `{idiom}` | {count} | {sum(idiom in r['idioms'] for r in loads)} |")
    lines += ['', '## Closure-complete conditional idiom coverage', '',
        f"The whole configured image has {coverage['eligible']} unique function names with closed direct graphs. {len(coverage['initial_idiom_free_closures'])} of those closures have no detected idiom. They are **not** inferred compiled/admitted. Separately, {traced_coverage['eligible']}/{len(names)} traced roots have closed direct graphs; {traced_coverage['excluded_open_closures']} reach missing/external bodies or unresolved indirect targets. Previously scoped native-caller pilots contribute zero end-state coverage.", '',
        'Conditional model: handle S → N additional roots have all observed idioms handled in every member of their full direct closure. Requirements exclude native_effect:* descriptions and include the callee idioms themselves. This is a closure-wide design-work ranking, not predicted verifier admission: assembly/intrinsic lowerings, entries, linking, context types, recursion, hidden idioms and compilation failures remain obligations. No coverage is claimed for an unresolved graph. Empty observed sets never count as admitted.', '',
        '| Round | Added idiom set | More whole closures covered by S | Cumulative |', '| --- | --- | ---: | ---: |',
        f"| 0 | No detected idioms (unverified) | {len(coverage['initial_idiom_free_closures'])} | {len(coverage['initial_idiom_free_closures'])} |"]
    for index, step in enumerate(coverage['steps'], 1):
        lines.append(f"| {index} | {', '.join('`'+i+'`' for i in step['added'])} | {step['more_functions']} | {step['covered']} |")
    lines += ['', '## Bottom-up dependency ranking', '',
        'Leaf bodies first. Rank is distinct rejected traced callers that reach the leaf; direct callers are listed separately. This is potential design reach, **not confirmed callers unblocked** (zero). A caller still needs every other dependency and its own idioms handled and the complete component admitted. Scoped accepted leaves are listed separately above; caller-context admission is not inferred. Raw closures.json retains all callers. Leaves with unresolved indirect sites are excluded. Cycles and functions depending on cycles are explicit residuals rather than falsely ordered leaves.', '',
        '| Leaf callee | Rejected callers reaching it | Direct rejected callers | Historical compilation/load | Own idioms |', '| --- | ---: | ---: | --- | --- |']
    for r in measured['leaf_candidates'][:30]:
        lines.append(f"| `{r['function']}` | {r['rejected_callers_reached']} | {r['direct_rejected_callers']} | {r['legacy_status']} | {', '.join(r['own_idioms']) or 'None detected'} |")
    lines += ['', '## Cross-check with recorded first verifier failures', '',
        f"Old native-coexistence load diagnoses: **{agreement}** structurally agree; {supported['disagreement']} disagree and {supported['unclassified']} are ambiguous/unclassified. These {len(loads)} name-projected load rejections are not current closure tests. Exact denied callee matching is retained only as a diagnostic; no permission registration fix is proposed.", '',
        '| First failure | Disagreeing roots |', '| --- | --- |']
    for failure in sorted({r['outcome']['first_failure'] for r in loads if r['crosscheck']['status'] == 'disagreement'}):
        lines.append(f"| {failure} | {', '.join(r['function'] for r in loads if r['outcome']['first_failure'] == failure and r['crosscheck']['status'] == 'disagreement')} |")
    lines += ['', '## Every rejected traced root: closure idioms and direct dependencies', '',
        'Direct callee status uses the last recorded whole-cohort output by name (previous kernel); outside-cohort helpers are unmeasured. No fresh compile/load result is inferred. Raw per-function.tsv and closures.json retain the full closure sets and leaf-first layers; only the first two layers are rendered here to keep large closures readable. All residual cycles are preserved in raw output.', '',
        '| Rejected root | Legacy first stage | Own idioms | Full closure idiom set | Direct callees (legacy status) | Leaf-first start / open barriers |', '| --- | --- | --- | --- | --- | --- |']
    for record in rejected:
        r = rows[record['function']]
        deps = '; '.join(n+': '+status for n, status in r['historical_callees'].items()) or 'Leaf'
        def preview(items):
            return ', '.join(items[:3]) + (f' … ({len(items)} total; full list in raw)' if len(items) > 3 else '')
        order = ' → '.join(preview(layer) for layer in r['leaf_first'][:2])
        if r['cycle_or_cycle_dependent']:
            order += f"; cyclic/dependent residual {len(r['cycle_or_cycle_dependent'])}"
        if r['external_or_missing']:
            order += '; external/missing: ' + preview(r['external_or_missing'])
        if r['unresolved_indirect']:
            order += '; indirect: ' + preview(r['unresolved_indirect'])
        outcome = record['outcome']
        own = ', '.join(i for i in record['idioms'] if not i.startswith('native_effect:')) or 'None detected'
        lines.append(f"| `{r['function']}` ({r['size']}) | {outcome['first_failure_stage']}/{outcome['first_failure']} | {own} | {', '.join(r['requirements']) or 'None detected'} | {deps} | {order} |")
    lines += ['', '## Unmeasured current traced roots', '', ', '.join(summary['unmeasured']), '',
              'No source lowering, rollout or verifier change occurred in this measurement. The all-eBPF boot and whole-kernel differential oracle remain pending; canonical admission and scoped paired source-closure results are recorded above.', '']
    return summary, '\n'.join(lines)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canonical-manifest', type=Path, default=Path(__file__).with_name('canonical.json'))
    parser.add_argument('--outcomes-archive', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--build', type=Path, default=ROOT / '.build/m2-idiom-census')
    parser.add_argument('--reuse-census', action='store_true')
    parser.add_argument('--compiled-census', type=Path,
                        help='structured source census plus explicit compiler graph overlays')
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--closure-outcomes', type=Path, default=Path(__file__).with_name('closure-outcomes.json'),
                        help='completed component closure admissions; no native callers/imports')
    parser.add_argument('--closure-controls', type=Path, default=Path(__file__).with_name('closure-controls.json'),
                        help='recorded rejected fixture contexts, never function-wide admission verdicts')
    parser.add_argument('--access-census-archive', type=Path,
                        help='recorded source-BTF access/partition diagnostic; supplies no admissions')
    parser.add_argument('--local-layouts-archive', type=Path,
                        help='recorded debug aggregate/containment diagnostic; supplies no admissions')
    args = parser.parse_args()
    manifest, names = selection(args.canonical_manifest)
    if not args.reuse_census:
        for key in ('ir', 'vmlinux'):
            if digest(Path(manifest[key])) != manifest[key + '_sha256']:
                raise SystemExit(f'canonical {key} changed; cannot measure the matching image')
    raw = args.out.resolve(); raw.mkdir(parents=True, exist_ok=True)
    with tarfile.open(args.outcomes_archive) as archive:
        outcome_text = archived_table(archive, 'report/end-to-end.tsv')
        prior = json.loads(archived_table(archive, 'report/summary.json'))
    outcomes = list(csv.DictReader(outcome_text.splitlines(), delimiter='\t'))
    (raw / 'latest-end-to-end.tsv').write_text(outcome_text)
    (raw / 'latest-summary.json').write_text(json.dumps(prior, indent=2) + '\n')
    (raw / 'canonical.json').write_text(json.dumps(manifest, indent=2) + '\n')
    if not args.reuse_census:
        args.build.mkdir(parents=True, exist_ok=True)
        plugin = args.build.resolve() / 'census.so'
        flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs', 'core', 'analysis', 'passes', 'object'], text=True))
        command = ['clang++-18', '-fPIC', '-shared', str(ROOT / 'tools/componentizer/idioms/census.cpp'), '-o', str(plugin), *flags, '-Wl,-z,defs']
        with (raw / 'build.log').open('w') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        (raw / 'selection.txt').write_text('\n'.join(names) + '\n')
        env = {**os.environ, 'EBPFOS_IDIOM_COHORT': str(raw / 'selection.txt'),
               'EBPFOS_IDIOM_NATIVE_SYMBOLS': manifest['native_addresses'],
               'EBPFOS_IDIOM_OUT': str(raw / 'census.json'),
               'EBPFOS_IDIOM_WHOLE_KERNEL': '1', 'EBPFOS_IDIOM_ELF': manifest['vmlinux']}
        command = ['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-idiom-census', '-disable-output', manifest['ir']]
        (raw / 'census-command.json').write_text(json.dumps(command, indent=2) + '\n')
        with (raw / 'census.log').open('w') as log:
            subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    census = json.loads((args.compiled_census or raw / 'census.json').read_text())
    if census.get('schema') != 2 or not census.get('image_functions'):
        raise SystemExit('whole-kernel schema2 census with matching ELF functions required')
    closure_results = []
    if args.closure_outcomes and args.closure_outcomes.exists():
        supplied = json.loads(args.closure_outcomes.read_text())
        if supplied['canonical_cohort'] != manifest['cohort'] or supplied['execution_form'] != 'component_closure':
            raise SystemExit('closure outcomes must use the matching cohort and end-state component form')
        closure_results = supplied['results']
        (raw / 'closure-outcomes.json').write_text(json.dumps(supplied, indent=2) + '\n')
    access=None
    if args.access_census_archive:
        with tarfile.open(args.access_census_archive) as archive:
            access_manifest=json.loads(archived_table(archive, 'canonical.json'))
            if any(access_manifest[key+'_sha256']!=manifest[key+'_sha256'] for key in ('btf','ir')):
                raise SystemExit('layout-user BTF identities belong to another source image')
            partition=json.loads(archived_table(archive, 'partition.json'))
        users=partition['btf_layout_users']
        crossing=sum(bool(row['writers'] and set(row['reader_components'])-set(row['writer_components']))
                     for row in users['fields'])
        access=(f"The source-BTF access census identifies nominal readers, writers and containing layouts: {users['mapped_read_sites']:,}/{users['read_sites']:,} mapped reads, {users.get('access_layout_count',len(users['layouts'])):,} read/write layouts, and {crossing:,} written member declarations with readers outside writer groups. The {users['unresolved_read_sites']:,} unresolved reads and unresolved address/escape uses prevent a complete migration-user set. No pointer trust, bounds, lifetime, general idiom coverage or admission follows. Raw: `{args.access_census_archive}`; mapping scope is recorded in [PARTITION.md](PARTITION.md) and that archive.")
        if 'address_sites' in users:
            access += (f" The address-reference inventory maps {users['mapped_address_sites']:,}/{users['address_sites']:,} sites to nominal layouts; combined lists cover {len(users['layouts']):,} layouts. It adds {users['address_only_function_layout_pairs']:,} function/layout obligations across {users['address_only_function_count']:,} functions omitted by read/write lists; {users['unresolved_address_sites']:,} sites stay unresolved and {users['stack_address_sites']:,} have alloca bases. Pointer passing is a potential layout obligation, not proof of an escape or layout-sensitive execution. Negative offsets retain a nominal root without bounds or container-of inference. Stack layouts, sizeof-only constants and assembly remain outside the resolved inventory.")
        if 'btf_embedding_updates' in partition:
            embedding=partition['btf_embedding_updates']
            access += (f" By-value BTF containment has {len(embedding['records']):,} struct/union records and {len(embedding['embedding_edges']):,} member edges. Expanding users to transitive enclosing layouts adds {embedding['additional_function_layout_pairs']:,} potential function/layout obligations across {embedding['additional_function_count']:,} functions; {embedding['layouts_with_additional_known_users']:,} layout candidates gain known users. Pointer members do not embed their referents. These are conservative type-update obligations, not actual edit impact, complete live-root/user sets, field authority or admissions.")
        if 'code_references' in partition:
            code=partition['code_references']
            access += (f" The code-address inventory records {len(code['initializer_slots']):,} non-metadata initializer slots in {code['initializer_globals']:,} globals and {len(code['instruction_sites']):,} instruction operand sites, retaining {len(code['targets']):,} known target names. {code['store_unknown_residences']:,} store bases and {code['unknown_declared_callback_sites']:,} declared callback operand sites with no known target remain unresolved. This partial residence inventory does not establish live registrations, inverse effects, complete retirement/rebinding sets or admission.")
            if code.get('memory_transfers'):
                access += (f" The intrinsic-copy census records {len(code['memory_transfers']):,} transfers, with {code['transfer_sites_with_initializer_intersections']:,} sites intersecting {code['initializer_copy_intersections']:,} declared address slots ({code['partial_initializer_copy_intersections']:,} partial). {code['dynamic_or_oversized_transfer_sites']:,} lengths, {code['transfer_unknown_source_bases']:,} source bases and {code['transfer_unknown_destination_bases']:,} destination bases remain unresolved for this accounting. Every runtime copy target set remains incomplete; source declarations do not become runtime values or closure/admission credit.")
        (raw/'access-census-input.json').write_text(json.dumps({'archive':str(args.access_census_archive)},indent=2)+'\n')
    if args.local_layouts_archive:
        with tarfile.open(args.local_layouts_archive) as archive:
            local_manifest=json.loads(archived_table(archive,'canonical.json'))
            local=json.loads(archived_table(archive,'summary.json'))
        if any(local_manifest[key+'_sha256']!=manifest[key+'_sha256'] for key in ('ir','btf')):
            raise SystemExit('local layout census belongs to another source image')
        access=(access or '')+(f" The supplementary [local aggregate inventory](LOCAL-LAYOUTS.md) matches {local['mapped_variables']:,}/{local['aggregate_variables']:,} debug variables in {local['mapped_function_count']:,} functions to {local['direct_local_layouts']:,} unique complete BTF layouts; {local['unresolved_variables']:,} remain unresolved. Joining local/containing layouts adds {local['additional_required_pairs']:,} potential type-update pairs across {local['additional_required_function_count']:,} functions beyond the earlier containment-expanded users. Debug locations can be scalarized, fragmented or optimized out; these are not live objects, complete drain sets, authority or admission. Raw:`{args.local_layouts_archive}`.")
        (raw/'local-layouts-input.json').write_text(json.dumps({'archive':str(args.local_layouts_archive)},indent=2)+'\n')
    controls=[]
    if args.closure_controls.exists():
        supplied=json.loads(args.closure_controls.read_text())
        if supplied['canonical_cohort']!=manifest['cohort']:
            raise SystemExit('fixture control source uses another cohort')
        controls=supplied['results']
        (raw/'closure-controls.json').write_text(json.dumps(supplied,indent=2)+'\n')
    diagnostics=[]
    diagnostic_file=Path(__file__).with_name('closure-diagnostics.json')
    if diagnostic_file.exists():
        supplied=json.loads(diagnostic_file.read_text())
        if supplied['canonical_cohort']!=manifest['cohort']:
            raise SystemExit('diagnostic source uses another cohort')
        diagnostics=supplied['results']
        (raw/'closure-diagnostics.json').write_text(json.dumps(supplied,indent=2)+'\n')
    compilation_attempts=[]
    compilation_file=Path(__file__).with_name('closure-compilation-attempts.json')
    if compilation_file.exists():
        supplied=json.loads(compilation_file.read_text())
        if supplied['canonical_cohort']!=manifest['cohort']:
            raise SystemExit('compiler attempt source uses another cohort')
        compilation_attempts=supplied['results']
        (raw/'closure-compilation-attempts.json').write_text(json.dumps(supplied,indent=2)+'\n')
    fixtures=[]
    fixture_file=Path(__file__).with_name('compiler-fixture-diagnostics.json')
    if fixture_file.exists():
        supplied=json.loads(fixture_file.read_text())
        if any(not row['compiler_fixture_only'] or row['configured_function_credit'] != 0 for row in supplied['results']):
            raise SystemExit('compiler fixtures cannot supply configured function credit')
        fixtures=supplied['results']
        (raw/'compiler-fixture-diagnostics.json').write_text(json.dumps(supplied,indent=2)+'\n')
    summary, markdown = report(census, manifest, names, outcomes, prior, raw, closure_results, access, controls, diagnostics, compilation_attempts, fixtures)
    (raw / 'IDIOMS.md').write_text(markdown)
    if args.publish:
        Path(__file__).with_name('IDIOMS.md').write_text(markdown)
    print(json.dumps({k: summary[k] for k in ['cohort_functions', 'census_functions', 'image_functions', 'confirmed_closure_complete', 'joined', 'unmeasured', 'crosscheck']}))


if __name__ == '__main__':
    main()
