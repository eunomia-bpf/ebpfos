#!/usr/bin/env python3
"""Use M2's existing closure accounting for the indirect-call compiler graph."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/m2-busybox-set'))
from closure_analysis import admitted_closures, configured_barriers, configured_coverage


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--before', type=Path, required=True)
    p.add_argument('--after', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--original', type=Path, default=ROOT/'results/m2-closure-census-20261006.tar.gz')
    p.add_argument('--outcomes', type=Path, required=True)
    p.add_argument('--report', type=Path, default=Path(__file__).with_name('INDIRECT-MEASUREMENT.md'))
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with tarfile.open(args.original) as archive:
        member = next(m for m in archive if m.name.endswith('/census.json'))
        original = json.load(archive.extractfile(member))
    image = Counter(original['image_functions'])
    records = {r['function']:r for r in original['functions']}
    evidence = json.loads(args.outcomes.read_text())['results']
    before,after = [json.loads(path.read_text()) for path in (args.before,args.after)]
    graphs = [{r['function']:r for r in data['call_graph']} for data in (before,after)]
    admitted = [admitted_closures(g,evidence) for g in graphs]
    classes = [configured_coverage(g,records,image,a)[0] for g,a in zip(graphs,admitted)]
    barriers = [configured_barriers(g,image,a) for g,a in zip(graphs,admitted)]
    transitions = [{'function':n,'before':barriers[0][n],'after':barriers[1][n]}
                   for n in sorted(image) if barriers[0][n]!=barriers[1][n]]
    exits = [r for r in transitions if r['before']=='closure_reaches_unresolved_indirect_call']
    destinations = Counter(r['after'] for r in exits)
    summary = {'denominator':sum(image.values()),'before':classes[0],'after':classes[1],
               'functions_leaving_indirect':len(exits),'next_barriers':dict(destinations),
               'headline':len(admitted[1]&image.keys()),'execution_credit_added':0,
               'direct_source_indirect_sites_before':sum(r['indirect_sites'] for r in graphs[0].values()
                                                        if not r.get('binding')),
               'direct_source_indirect_sites_after':sum(r['indirect_sites'] for r in graphs[1].values()
                                                       if not r.get('binding')),
               'measurement_tool':'experiments/m2-busybox-set/closure_analysis.py','transitions':transitions}
    (args.out/'measurement.json').write_text(json.dumps(summary,indent=2)+'\n')
    (args.out/'outcomes-input.json').write_bytes(args.outcomes.read_bytes())
    lines = ['# Indirect calls in the closure measurement','',
             f"**{len(exits):,} configured-image functions leave the indirect-call barrier. "
             f"The frozen admission headline is {summary['headline']}/{sum(image.values()):,} "
             f"({100*summary['headline']/sum(image.values()):.4f}%).**",'',
             'This uses M2’s configured_coverage, configured_barriers and admitted_closures '
             'on the static-call-lowered graph before and after indirect-call lowering. The '
             'saved canonical image denominator and one frozen admission input are used '
             'for both. No new source admission is inferred from a direct call or dispatch.', '',
             f"The pass lowers {summary['direct_source_indirect_sites_before']-summary['direct_source_indirect_sites_after']} "
             'closed target flows in this comparison. Their dispatch bodies retain '
             'every candidate as an actual direct call; source call metadata also retains '
             'the whole set. Canonical field sets remain open because unattributed '
             'writes (including integer representations), copies, opaque call effects and '
             'incomplete registration effects still need to be resolved. No source field '
             'is encoded in the canonical image. Resolving a call still retains all '
             'of its targets’ transitive dependencies. Private callback parameter '
             'producers and readers use the same encoded representation.', '',
             '| First structural barrier | Before indirect lowering | After |','| --- | ---: | ---: |']
    for name in ('no_root_ir_body','closure_reaches_unavailable_body','closure_reaches_unresolved_indirect_call',
                 'closed_direct_graph_unverified','closed_direct_graph_admitted'):
        lines.append(f'| `{name}` | {classes[0].get(name,0):,} | {classes[1].get(name,0):,} |')
    lines += ['','| Next barrier for departing functions | Functions |','| --- | ---: |']
    lines += [f'| `{name}` | {count:,} |' for name,count in sorted(destinations.items())]
    if not destinations: lines.append('| None | 0 |')
    lines += ['',f'Raw per-function transitions and frozen input: `{args.out}/`.', '',
              '[Discovery](INDIRECT.md), [compiler representation](../../tools/componentizer/indirect_calls/README.md).', '',
              'Reproduce:', '', '```sh','python3 experiments/sc-static-calls/measure-indirect.py \\',
              f'  --before {args.before} \\',f'  --after {args.after} \\',
              f'  --outcomes {args.outcomes} \\',f'  --out {args.out}', '```']
    args.report.write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='transitions'},indent=2))


if __name__=='__main__': main()
