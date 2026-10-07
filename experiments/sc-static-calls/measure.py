#!/usr/bin/env python3
"""Re-measure the compiler's bound-call graph with M2's measurement functions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'experiments/m2-busybox-set'))
from closure_analysis import admitted_closures, configured_barriers, configured_coverage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', type=Path, default=ROOT/'results/m2-closure-census-20261006.tar.gz')
    parser.add_argument('--lowered', type=Path, required=True)
    parser.add_argument('--previous-lowered', type=Path,
                        help='compare an earlier bound-call graph using the same admission snapshot')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--report', type=Path, default=Path(__file__).with_name('MEASUREMENT.md'))
    parser.add_argument('--outcomes', type=Path, default=ROOT/'experiments/m2-busybox-set/closure-outcomes.json')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(args.original) as archive:
        member = next(m for m in archive if m.name.endswith('/census.json'))
        baseline = json.load(archive.extractfile(member))
    lowered = json.loads(args.lowered.read_text())
    image = Counter(baseline['image_functions'])
    records = {r['function']: r for r in baseline['functions']}
    before = {r['function']: r for r in baseline['call_graph']}
    after = {r['function']: r for r in lowered['call_graph']}
    measurements = json.loads(args.outcomes.read_text())['results']
    old_qualified = admitted_closures(before, measurements)
    qualified = admitted_closures(after, measurements)
    old_classes, _ = configured_coverage(before, records, image, old_qualified)
    classes, _ = configured_coverage(after, records, image, qualified)
    old_barriers = configured_barriers(before, image, old_qualified)
    barriers = configured_barriers(after, image, qualified)
    changes = [{'function': n, 'before': old_barriers[n], 'after': barriers[n]}
               for n in sorted(image) if old_barriers[n] != barriers[n]]
    exits = [r for r in changes if r['before'] == 'closure_reaches_unavailable_body']
    destinations = Counter(r['after'] for r in exits)
    summary = {'denominator': sum(image.values()), 'before': old_classes, 'after': classes,
               'functions_leaving_unavailable': len(exits), 'next_barriers': dict(destinations),
               'before_headline': len(old_qualified & image.keys()),
               'headline': len(qualified & image.keys()), 'transitions': changes,
               'measurement_tool': 'experiments/m2-busybox-set/closure_analysis.py',
               'execution_credit_added': 0}
    comparison = []
    if args.previous_lowered:
        previous = json.loads(args.previous_lowered.read_text())
        previous_graph = {r['function']: r for r in previous['call_graph']}
        previous_qualified = admitted_closures(previous_graph, measurements)
        previous_barriers = configured_barriers(previous_graph, image, previous_qualified)
        previous_exits = sum(old_barriers[n] == 'closure_reaches_unavailable_body' and
                             previous_barriers[n] != old_barriers[n] for n in image)
        restored = sorted(n for n in image if
                          previous_barriers[n] == 'closure_reaches_unresolved_indirect_call' and
                          barriers[n] == 'closure_reaches_unavailable_body')
        summary['previous_lowering'] = {
            'graph': str(args.previous_lowered),
            'functions_leaving_unavailable': previous_exits,
            'functions_returning_to_unavailable': restored}
        comparison = ['', f'The earlier bound-call graph reported {previous_exits:,} functions '
                      f'leaving unavailable bodies. Following typed source field initializers '
                      f'and stores restores unavailable-body dependencies for {len(restored):,} '
                      'of those functions. The trampoline call remains lowered, but candidate '
                      'target closures can still reach missing bodies. Generic callback fields '
                      'and dynamic tracepoint registration conservatively connect candidate '
                      'functions across bindings; these open sets require source effect '
                      'information before they can be narrowed. The earlier graph omitted '
                      'these dependencies. Both graphs use the same frozen admission input.']
    (args.out/'measurement.json').write_text(json.dumps(summary, indent=2)+'\n')
    (args.out/'outcomes-input.json').write_bytes(args.outcomes.read_bytes())
    lines = ['# Static calls in the closure measurement', '',
             f"**{len(exits):,} functions leave the unavailable-body barrier. "
             f"The frozen admission headline remains {summary['headline']}/{summary['denominator']:,} "
             f"({100*summary['headline']/summary['denominator']:.4f}%).**", '',
             'This runs M2’s existing configured_coverage, configured_barriers and '
             'admitted_closures functions on the original and compiler-lowered graphs. '
             'The original saved image denominator is reused; the changed persistent '
             'ELF is not recounted. Source bodies and historical admission records '
             'are unchanged. Binding entries add candidate target edges and an open '
             'edge for every unresolved target set. The 374 original image trampoline '
             'symbols retain the no-root-IR-body classification: a compiler binding '
             'is not a compiled trampoline function.', '',
             '| First structural barrier | Original | With bound static calls |',
             '| --- | ---: | ---: |']
    for name in ('no_root_ir_body', 'closure_reaches_unavailable_body',
                 'closure_reaches_unresolved_indirect_call', 'closed_direct_graph_unverified',
                 'closed_direct_graph_admitted'):
        lines.append(f'| `{name}` | {old_classes.get(name, 0):,} | {classes.get(name, 0):,} |')
    lines += ['', '| Next barrier for functions leaving unavailable bodies | Functions |',
              '| --- | ---: |']
    lines += [f'| `{name}` | {count:,} |' for name, count in sorted(destinations.items())]
    lines += comparison
    lines += ['', 'The change removes an assembly-body obligation at the call site. '
              'It does not complete the mutable target set, admit a caller, prove '
              'tracepoint registration effects or implement runtime publication. '
              'NULL/RET0 and mismatched probe prototypes remain open. Compiler '
              'selection refuses such entries. Complete subsystem admissions and '
              'concurrent switches stay unchanged; all-eBPF boot and BusyBox remain untested.', '',
              f'Raw transitions and the frozen admission input: `{args.out}/`. '
              '[Discovery](DISCOVERY.md), [compiler representation](../../tools/componentizer/static_calls/README.md).']
    lines += ['', 'Reproduce this graph comparison with the frozen admission input:', '',
              '```sh', 'python3 experiments/sc-static-calls/measure.py \\',
              f'  --lowered {args.lowered} \\',
              *([f'  --previous-lowered {args.previous_lowered} \\'] if args.previous_lowered else []),
              f'  --outcomes {args.outcomes} \\', f'  --out {args.out}', '```']
    args.report.write_text('\n'.join(lines)+'\n')
    display = {k: v for k, v in summary.items() if k != 'transitions'}
    if 'previous_lowering' in display:
        display['previous_lowering'] = {**summary['previous_lowering'],
            'functions_returning_to_unavailable': len(restored)}
    print(json.dumps(display, indent=2))

if __name__ == '__main__':
    main()
