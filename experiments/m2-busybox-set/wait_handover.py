#!/usr/bin/env python3
"""Report wait handover premises and saved C++ direct-call closure evidence."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from canonical import digest, selection
from closure_analysis import admitted_closures
from switching_closures import archived_json, measure

OPERATIONS = {
    'register/cleanup': ['prepare_to_wait_event', 'finish_wait', 'remove_wait_queue'],
    'wake dispatch': ['__wake_up_common', 'autoremove_wake_function', 'default_wake_function'],
    'task readiness': ['try_to_wake_up', 'wake_up_process'],
    'woken-bit protocol': ['wait_woken', 'woken_wake_function'],
}
ROOT = Path(__file__).resolve().parents[2]


def markdown(rows, queries, configured_admitted, raw):
    lines = ['# Wait wakeup handover: source obligations — 2026-10-07', '',
             f'**Headline unchanged: {configured_admitted}/21,462 confirmed closure-complete.** '
             'No wait/restart/handover closure or concurrent KVM switch is admitted by this report. '
             'Complete subsystem admissions / switches remain **0 / 0**.', '',
             'The [handover argument](../../docs/idioms/wait-handover.md) distinguishes '
             'coalescible task-readiness notifications from conserved source inputs and '
             'completed operation progress. It preserves the source predicate check, task '
             'state and registration protocol; it does not generate a replacement wait queue.', '',
             f"Z3 {queries['solver']} returns **{queries['unsat_queries']} UNSAT conditional queries "
             f"and {queries['sat_missing_premise_controls']} SAT missing-premise controls**. "
             'These sequential linearization/Boolean formulas assume source ordering, '
             'compatible non-exclusive wakeups, stable synchronized notification handover and '
             'serialized resume ownership. They do not prove Linux memory ordering, fairness, '
             'exclusive wake selection, arbitrary callback keys, code lowering or a KVM switch.', '',
             '## Original source-operation direct envelopes', '',
             'The original saved canonical LLVM census supplies these counts; source files '
             'at the exact pinned kernel commit are archived for human review. Every known '
             'direct callee is included. Callback targets/assembly/unknown indirect edges '
             'remain obligations, so open rows have no exact complete-closure size. '
             'Scoped admitted members are private-leaf evidence, not admission of these callers.', '',
             '| Source operation | Known direct names | Scoped admitted members | Unavailable | Indirect functions | Assembly functions |',
             '| --- | ---: | ---: | ---: | ---: | ---: |']
    for row in rows:
        lines.append('| `' + row['root'] + '` | ' + ' | '.join(str(len(row[k])) for k in
            ['known_direct_members','scoped_admitted_members','unavailable','indirect_functions','assembly_functions']) + ' |')
    lines += ['', '## Source closure witnesses', '',
              '| Root | Structural witness | Top unresolved idiom candidates |', '| --- | --- | --- |']
    for row in rows:
        paths = '; '.join(kind + ': ' + ' → '.join('`'+n+'`' for n in path)
                         for kind,path in row['witnesses'].items() if path)
        idioms = ', '.join(f'{name} ({count})' for name,count in list(row['blocking_idiom_candidates'].items())[:5])
        lines.append(f"| `{row['root']}` | {paths or 'No recorded structural barrier'} | {idioms or 'None detected'} |")
    lines += ['', 'Rows overlap. A missing body or target is a structural obligation, not a '
              'measured load failure. No native callback registration, dispatcher, per-call '
              'switch counter or product-path Python is introduced. The runtime still needs '
              'the complete compiled synchronization, scheduler, wait-state migration, '
              'frame/registration discovery and publication/handover closures.', '',
              '[Current STATUS](STATUS.md), [subsystem candidates](MILESTONE.md), '
              '[wait operands](WAIT-EFFECTS.md), [component switching](../../docs/idioms/component-switching.md).', '',
              f'Raw: `{raw}.tar.gz`; solver formulas/countermodels, exact report scripts, '
              'pinned source files and complete direct-closure JSON are retained. Payloads '
              'are independently read back before deleting own expanded results. Python '
              'orchestrates/reports structured LLVM-census data only; no source/IR parsing.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--census-archive', type=Path, default=ROOT/'results/m2-closure-census-20261006.tar.gz')
    parser.add_argument('--milestone-archive', type=Path, default=ROOT/'results/m2-coupled-shift-round-20261007.tar.gz')
    parser.add_argument('--outcomes', type=Path, default=Path(__file__).with_name('closure-outcomes.json'))
    args = parser.parse_args()
    raw = args.out; raw.mkdir(parents=True, exist_ok=True)
    manifest, _ = selection()
    census = archived_json(args.census_archive, 'census.json')
    supplied = json.loads(args.outcomes.read_text())
    if supplied['canonical_cohort'] != manifest['cohort'] or supplied['execution_form'] != 'component_closure':
        raise ValueError('wrong cohort/closure form')
    graph = {r['function']: r for r in census['call_graph']}
    records = {r['function']: r for r in census['functions']}
    qualified = admitted_closures(graph, supplied['results'])
    candidates = archived_json(args.milestone_archive, 'milestone.json')
    rows = measure(graph, records, qualified, candidates, OPERATIONS)
    subprocess.run([sys.executable, str(Path(__file__).with_name('check-wait-handover-lemmas.py')),
                    '--out', str(raw/'solver')], check=True)
    queries = json.loads((raw/'solver/queries.json').read_text())
    source = raw/'pinned-source'; source.mkdir(exist_ok=True)
    kernel_revision = manifest['kernel_gitlink']
    source_records = []
    for path in ['kernel/sched/wait.c', 'kernel/sched/core.c', 'include/linux/wait.h']:
        output = source/path; output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(subprocess.check_output(['git','-C',str(ROOT/'kernel'),'show',kernel_revision+':'+path]))
        source_records.append({'kernel_path':path,'sha256':digest(output)})
    configured_admitted = sum(n in qualified for n in census['image_functions'])
    (raw/'operations.json').write_text(json.dumps(rows, indent=2)+'\n')
    (raw/'input.json').write_text(json.dumps({'canonical_cohort':manifest['cohort'],
        'kernel_revision':kernel_revision,'source_files':source_records,
        'original_ir_sha256':manifest['ir_sha256'],'census_archive_sha256':digest(args.census_archive),
        'milestone_archive_sha256':digest(args.milestone_archive),
        'closure_outcomes_sha256':digest(args.outcomes),'configured_admitted':configured_admitted}, indent=2)+'\n')
    document = markdown(rows, queries, configured_admitted, raw)
    (raw/'WAIT-HANDOVER.md').write_text(document)
    for name in ['wait_handover.py','check-wait-handover-lemmas.py','switching_closures.py']:
        shutil.copy2(Path(__file__).with_name(name), raw/name)
    if args.publish:
        Path(__file__).with_name('WAIT-HANDOVER.md').write_text(document)
    print(json.dumps([{'root':r['root'],'direct_names':len(r['known_direct_members']),
                      'scoped_admitted':len(r['scoped_admitted_members']),
                      'complete_size':r['complete_closure_size']} for r in rows]))


if __name__ == '__main__':
    main()
