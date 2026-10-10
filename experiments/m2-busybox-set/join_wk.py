#!/usr/bin/env python3
"""Report WK's structured results; never compile or parse kernel source/IR."""
import argparse
from collections import Counter, defaultdict, deque
import csv
import gzip
import io
import json
from pathlib import Path
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORE_ARCHIVE = ROOT/'results/m2-core-wk-073245-20261010.tar.gz'


def admitted_functions(rows):
    admitted = set()
    for row in rows:
        if not row['admitted']: continue
        # WK's real hidden-root control loaded alongside another global without
        # independently verifying the named root. Program success alone is not
        # evidence for the image's per-function admission metric.
        body_checked = row.get('own_body_verdict') == 'admitted'
        legacy_loaded = 'own_body_verdict' not in row and row.get('rc') == 0
        # A later callee can reject BPF_PROG_LOAD after the stock verifier
        # independently accepted this named global body. Keep that gradient
        # separate from the conjunction over all callees below.
        if row.get('global_root_verified') is not True or not (body_checked or legacy_loaded):
            raise ValueError('admitted function lacks named global-root verification: '+row['function'])
        admitted.add(row['function'])
    return admitted


def closure_complete(rows, graph):
    admitted = admitted_functions(rows)
    reverse = defaultdict(set)
    blocked = set(graph) - admitted
    for name, record in graph.items():
        if int(record['indirect']): blocked.add(name)
        for callee in filter(None, record['callees'].split(',')):
            if callee not in graph: blocked.add(name)
            else: reverse[callee].add(name)
    pending = deque(blocked)
    while pending:
        for caller in reverse[pending.popleft()]:
            if caller not in blocked:
                blocked.add(caller); pending.append(caller)
    return (admitted & set(graph)) - blocked


def measure(rows, inventory, summary, core_names, auxiliary=(), image_names=None):
    names = [r['function'] for r in rows]
    all_rows = [*rows, *auxiliary]
    all_names = [r['function'] for r in all_rows]
    if len(set(all_names)) != len(all_names): raise ValueError('duplicate function result')
    graph = {r['function']: r for r in inventory}
    if len(graph) != len(inventory): raise ValueError('duplicate graph function')
    if not set(all_names) <= set(graph): raise ValueError('result function absent from batch graph')
    full = (not summary['diagnostic'] and len(rows) == summary['denominator']
            and summary['measured'] == len(rows) and summary.get('collection_complete', True))
    compiled = {r['function'] for r in all_rows if r['compiled']}
    admitted = admitted_functions(all_rows)
    if not admitted <= compiled: raise ValueError('admitted function has no compiled body')
    all_complete = closure_complete(all_rows, graph)
    complete = all_complete & set(names)
    image_names = set(names) if image_names is None else image_names
    failures = Counter((r['compiler_stage'] if not r['compiled'] else r['verification'],
                        r.get('compiler_cause', '').removeprefix(r['compiler_stage']+': ')
                        if not r['compiled'] else r.get('verifier_class', ''))
                       for r in rows if not r['admitted'])
    return {'full_batch': full, 'denominator': summary['denominator'], 'measured': len(rows),
            'compiled': len(compiled & set(names)), 'admitted': len(admitted & set(names)),
            'closure_complete': len(complete),
            'wk_reported_closure_complete': summary['closure_complete'],
            'wk_closure_count_agrees': (summary['closure_complete'] == len(complete)
                                       if summary['closure_complete'] is not None else None),
            'recovered_collection': summary.get('recovered_collection'),
            'shared_state_external': all(r.get('shared_state_external', False) for r in all_rows),
            'complete_functions': sorted(complete),
            'auxiliary': {'measured': len(auxiliary),
                          'compiled': sum(r['compiled'] for r in auxiliary),
                          'admitted': sum(r['admitted'] for r in auxiliary),
                          'closure_complete': len(all_complete - set(names))},
            'configured_image': {'total': len(image_names),
                                 'measured': len(image_names & set(all_names)),
                                 'admitted': len(image_names & admitted),
                                 'closure_complete': len(image_names & all_complete)},
            'failures': [{'stage': s, 'class': c, 'functions': n}
                         for (s, c), n in failures.most_common()],
            'core': {'total': len(core_names), 'measured': len(core_names & set(all_names)),
                     'compiled': len(core_names & compiled), 'admitted': len(core_names & admitted),
                     'closure_complete': len(core_names & all_complete),
                     'unmeasured': sorted(core_names - set(all_names))},
            'unmeasured_graph_nodes': len(set(graph)-set(all_names)),
            'wk_delta': summary.get('delta'), 'previous': summary.get('previous'),
            'measurement': summary.get('measurement', 'whole-load'),
            'measurement_protocol': summary.get('measurement_protocol', {}),
            'measurement_repair': summary.get('measurement_repair'),
            'attribution_delta': summary.get('attribution_delta')}


def json_gz(path):
    with gzip.open(path, 'rt') as stream: return json.load(stream)


def retained_run(run):
    """Locate the expanded batch or the archive produced by disk cleanup."""
    if run.exists(): return run
    sibling = run.with_name(run.name+'.tar.gz')
    return sibling if sibling.exists() else ROOT/'results/wk-history'/(run.name+'.tar.gz')


def iter_run_members(run, filenames):
    storage = retained_run(run)
    if storage.is_dir():
        for name in filenames:
            path = storage/name
            if path.exists():
                with path.open('rb') as stream: yield name, stream
    else:
        prefix = storage.name.removesuffix('.tar.gz')+'/'
        remaining = set(filenames)
        with tarfile.open(storage, 'r|gz') as archive:
            for member in archive:
                name = member.name.removeprefix(prefix)
                if member.isfile() and name in remaining:
                    yield name, archive.extractfile(member)
                    remaining.remove(name)
                    if not remaining: return


def read_run(run, comparison_only=False):
    """Read retained WK metadata without expanding archives onto shared disk."""
    filenames = ('summary.json.gz', 'per-function.jsonl.gz', 'functions.tsv.gz',
                 'auxiliary-functions.jsonl.gz')
    records = {}
    comparison_fields = ('function', 'admitted', 'own_body_verdict',
                         'global_root_verified', 'rc', 'closure_complete')
    report_fields = (*comparison_fields, 'compiled', 'compiler_stage',
                     'compiler_cause', 'verification', 'verifier_class',
                     'shared_state_external')
    def read_member(name, compressed):
        with gzip.GzipFile(fileobj=compressed) as data, io.TextIOWrapper(data) as stream:
            if name == 'summary.json.gz':
                records[name] = json.load(stream)
            elif name == 'functions.tsv.gz':
                records[name] = list(csv.DictReader(stream, delimiter='\t'))
            else:
                rows = []
                for line in stream:
                    if not line.strip(): continue
                    row = json.loads(line)
                    # Large dependency lists remain in WK's raw evidence; the
                    # report needs only verdicts and classifications per body.
                    fields = comparison_fields if comparison_only else report_fields
                    row = {key: row[key] for key in fields if key in row}
                    rows.append(row)
                records[name] = rows
    for name, stream in iter_run_members(run, filenames): read_member(name, stream)
    return (records['per-function.jsonl.gz'], records['functions.tsv.gz'],
            records['summary.json.gz'], records.get('auxiliary-functions.jsonl.gz', []))


def image_names(archive, filename='common-core.tsv'):
    with tarfile.open(archive) as stream:
        member = archive.name.removesuffix('.tar.gz')+'/'+filename
        with io.TextIOWrapper(stream.extractfile(member)) as data:
            return {r['function'] for r in csv.DictReader(data, delimiter='\t') if r['image_function']=='1'}


def current_common_core_names(inventory, image_functions):
    """Follow the selected preparation graph; only image membership is frozen."""
    graph = {r['function']: list(filter(None, r['callees'].split(','))) for r in inventory}
    seen, pending = set(), ['_raw_spin_lock']
    while pending:
        name = pending.pop()
        if name in seen: continue
        seen.add(name)
        pending.extend(graph.get(name, []))
    return seen & image_functions


def status(result, run):
    if not result['full_batch']: raise ValueError('diagnostic/incomplete batch cannot replace whole-image headline')
    n = result['denominator']; c = result['core']; a = result['auxiliary']; image = result['configured_image']
    raw = str(run.relative_to(ROOT)) if run.is_relative_to(ROOT) else str(run)
    grouped = defaultdict(Counter)
    for failure in result['failures']:
        grouped[failure['stage']][failure['class']] += failure['functions']
    stage_rows = []
    for stage, classes in sorted(grouped.items(), key=lambda pair: -sum(pair[1].values())):
        leading, count = classes.most_common(1)[0]
        detail = f'{leading or "—"}: {count:,}'
        if stage == 'libbpf_failure' and leading != 'elf_section' and classes['elf_section']:
            detail += f"; elf_section: {classes['elf_section']:,}"
        stage_rows.append(f'| {stage} | {sum(classes.values()):,} | {detail} |')
    stages = '\n'.join(stage_rows)
    comparison_option = ' --skip-comparison' if result.get('comparison_skipped') else ''
    comparison_note = ('Prior-batch comparison was skipped; the net change is WK-reported.\n'
                       if result.get('comparison_skipped') else '')
    comparison = result.get('batch_comparison')
    delta = (f"{comparison['admissions_added']} gained, {comparison['admissions_removed']} lost; "
             f"net {comparison['admission_net']:+d}. No per-rule attribution."
             if comparison else
             'WK-reported net admission change: '+str(result['wk_delta']['admitted'])
             if result.get('wk_delta') and 'admitted' in result['wk_delta'] else
             'Not established: needs two comparable full batches.')
    agreement = result['wk_closure_count_agrees']
    agreement = 'WK summary not yet published' if agreement is None else str(agreement)
    collection = result.get('recovered_collection')
    recovery = (f"Recovered {collection['collected']}/{collection['candidates']} prepared stock outcomes; "
                f"{len(collection['repairs'])} serial frames repaired, "
                f"{len(collection['diagnostic_gaps'])} outcomes with recorded diagnostic gaps. "
                if collection else '')
    recovery_option = ' --recover-saved' if collection else ''
    output = result.get('join_archive', 'results/m2-wk-join-20261007.tar.gz').removesuffix('.tar.gz')
    state_limitation = ('' if result['shared_state_external'] else
                        'Baseline limitation: isolated mutable globals could be folded during O2. '
                        'Counts describe this compiler output; source-equivalent admission is not established.\n')
    if comparison and comparison['shared_state_visibility_changed']:
        state_limitation = ('Current run preserves shared-state visibility; the prior private-global baseline '
                            'and multiple compiler changes prevent per-rule attribution.\n')
    if result.get('measurement_repair'):
        state_limitation += ('WK measurement repair: '+result['measurement_repair']+'. '
                             'This delta includes the repair.\n')
    if result.get('measurement_protocol', {}).get('verifier_log_level') == 1:
        state_limitation += ('Stock log level 1 discards earlier successes; '
                             'missing named checks remain unmeasured.\n')
    admission_label = 'Stock own-body admitted' if result['measurement'] == 'per-subprogram' else 'WK stock-admitted'
    metric_label = 'Own-body admitted' if result['measurement'] == 'per-subprogram' else 'Stock-admitted'
    change_row = f'| Whole-batch change | {delta} | Owner\'s representative native/BPF KVM test required |'
    if result.get('attribution_delta'):
        correction = result['attribution_delta']
        change_row = (f"| Saved-log attribution correction | {correction['admitted']:+d} recorded bodies; "
                      f"{correction['closure_complete']:+d} closures. No compiler gain. "
                      "| Saved stock checks; ambiguous BTF names excluded; no new execution |")
    guest = result.get('guest')
    guest_description = (f"Stock verifier on guest image SHA256 `{guest['image_sha256'][:12]}`, "
                         f"BTF `{guest['btf_sha256'][:12]}`; unchanged limits.\n"
                         f"Guest build: `{guest['kernel_build']}`."
                         if guest else
                         'Stock verifier with unchanged limits; guest identity in raw WK records.')
    return f'''# BusyBox kernel: whole-image measurement

**{admission_label} {result['admitted']:,}/{n:,} ({100*result['admitted']/n:.2f}%);
closure-complete {result['closure_complete']:,}/{n:,} ({100*result['closure_complete']/n:.2f}%)
over the last completed batch's recorded graph.** All-eBPF boot/BusyBox untested.
{state_limitation}

| Metric | Last completed batch (`{run.name}`) |
| --- | ---: |
| Original IR functions measured / compiled | {result['measured']:,} / {result['compiled']:,} |
| {metric_label} / closure-complete | {result['admitted']} / {result['closure_complete']} |
| Auxiliary measured / compiled / admitted | {a['measured']} / {a['compiled']} / {a['admitted']} |
| Common-core measured / compiled / admitted / closure-complete (of {c['total']}) | {c['measured']} / {c['compiled']} / {c['admitted']} / {c['closure_complete']} |

Compiler: `{result.get('llvm_identity', 'see raw identity')}`. {guest_description}
Source IR/BTF: `/workspaces/canonical/20261006-2d3e88d9f/`;
[WK report](../wk-whole-kernel/STATUS.md) carries active partial results;
they do not replace these completed stock verdicts.
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete {image['closure_complete']:,}/{image['total']:,} ({100*image['closure_complete']/image['total']:.2f}%),
including auxiliaries. {image['measured']:,} image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading classes |
| --- | ---: | --- |
{stages}

Loads require compiled callees. Classes are diagnostic observations.
Stock checks a named global body even if a later callee rejects its load.
Unchecked bodies add no admission. Load entries are never executed;
source equivalence remains untested.

## Core and closure join

[CORE.md](CORE.md) tracks this completed graph's dependencies; this batch uses {c['total']:,} core functions.
Coverage conjoins all reachable source and auxiliary bodies through cycles;
missing bodies and open targets block callers.
WK/M2 closure count agreement: {agreement}. Historical fixtures add no coverage.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 results join; no compiler change | 0 | Report arithmetic / saved KVM verdict comparison; no new execution |
{change_row}

{recovery}Raw WK rows/graph/KVM logs:`{raw}`; [M2 join](../../{result.get('join_archive', 'results/m2-wk-join-20261007.tar.gz')}).
{comparison_note}Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run {raw} --out {output}{recovery_option}{comparison_option} --publish`.
[Previous reports](../../docs/history/2026-10-10-m2-busybox-set-rounds.md) and
[historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--publish', action='store_true')
    p.add_argument('--skip-comparison', action='store_true',
                   help='recompute current counts when the prior WK raw batch is unavailable')
    p.add_argument('--recover-saved', action='store_true', help='recover completed guest frames after WK collection errors')
    args = p.parse_args(); run = args.run.resolve()
    if args.recover_saved:
        from wk_collection import recover_run
        rows, inventory, summary, auxiliary = recover_run(run)
    else:
        rows, inventory, summary, auxiliary = read_run(run)
    identities = {}
    for name, stream in iter_run_members(run, ('identity.json.gz',)):
        with gzip.GzipFile(fileobj=stream) as data: identities[name] = json.load(data)
    identity = identities['identity.json.gz']
    run = retained_run(run)
    canonical = json.loads((HERE/'canonical.json').read_text())
    # The persistent ELF already drifted; never join another source image to
    # the frozen core or its configured-function denominator.
    if identity['input']['linked-ir.bc'] != canonical['ir_sha256']:
        raise ValueError('WK source IR differs from the recorded core image')
    archive = CORE_ARCHIVE
    frozen_image = image_names(archive, 'ranked-functions.tsv')
    result = measure(rows, inventory, summary,
                     current_common_core_names(inventory, frozen_image), auxiliary,
                     frozen_image)
    result['llvm_identity'] = next(line.strip() for line in identity['llvm'].splitlines() if line.strip())
    result['guest'] = {'image_sha256': identity['input']['image.bzImage'],
                       'btf_sha256': identity['input']['vmlinux.btf'],
                       'kernel_build': identity.get('kernel_build') or str(Path(canonical['image']).parent)}
    result['wk_run'] = str(run)
    result['core_archive'] = str(archive.relative_to(ROOT))
    result['join_archive'] = str(args.out.with_suffix('.tar.gz'))
    if args.skip_comparison: result['comparison_skipped'] = True
    args.out.mkdir(parents=True, exist_ok=True)
    if result['full_batch'] and summary.get('previous') and not args.skip_comparison:
        previous_run = Path(summary['previous'])
        if not previous_run.is_absolute(): previous_run = ROOT/previous_run
        previous_rows, _, previous_summary, _ = read_run(previous_run, comparison_only=True)
        if (previous_summary['diagnostic'] or len(previous_rows) != len(rows)
                or {r['function'] for r in previous_rows} != {r['function'] for r in rows}):
            raise ValueError('previous batch is not a complete matching source cohort')
        old_admitted = admitted_functions(previous_rows); new_admitted = admitted_functions(rows)
        old_complete = {r['function'] for r in previous_rows if r['closure_complete']}
        new_complete = set(result['complete_functions'])
        comparison = {'admissions_added': len(new_admitted-old_admitted),
                      'admissions_removed': len(old_admitted-new_admitted),
                      'admission_net': len(new_admitted)-len(old_admitted),
                      'closures_added': len(new_complete-old_complete),
                      'closures_removed': len(old_complete-new_complete),
                      'shared_state_visibility_changed':
                          result['shared_state_external'] != previous_summary.get('shared_state_external', False)}
        if summary.get('delta') and comparison['admission_net'] != summary['delta']['admitted']:
            raise ValueError('WK admission delta disagrees with per-function comparison')
        result['batch_comparison'] = comparison
        with (args.out/'changed-functions.tsv').open('w') as stream:
            writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
            writer.writerow(['function', 'metric', 'change'])
            for metric, before, after in [('admission',old_admitted,new_admitted),
                                          ('closure',old_complete,new_complete)]:
                writer.writerows((name,metric,'gained') for name in sorted(after-before))
                writer.writerows((name,metric,'lost') for name in sorted(before-after))
    (args.out/'joined-summary.json').write_text(json.dumps(result, indent=2)+'\n')
    if args.recover_saved:
        for filename, records in [('recovered-per-function.jsonl.gz', rows), ('recovered-auxiliary.jsonl.gz', auxiliary)]:
            with gzip.open(args.out/filename, 'wt') as stream:
                for row in records: stream.write(json.dumps(row, sort_keys=True)+'\n')
    if args.publish:
        (HERE/'STATUS.md').write_text(status(result, run))
    printable = {k:v for k,v in result.items() if k not in ['complete_functions','core','failures','recovered_collection']}
    if result.get('recovered_collection'):
        collection = result['recovered_collection']
        printable['collection'] = {key:len(value) if isinstance(value,list) else value
                                   for key,value in collection.items()}
    print(json.dumps(printable))


if __name__ == '__main__': main()
