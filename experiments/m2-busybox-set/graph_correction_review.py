#!/usr/bin/env python3
"""Compare saved C++ census graphs and admission records; emit reports only."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from closure_analysis import admitted_closures, configured_barriers


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['previous','current','outcomes','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    previous=json.loads(args.previous.read_text())
    current=json.loads(args.current.read_text())
    results=json.loads(args.outcomes.read_text())['results']
    if previous['image_functions']!=current['image_functions']:
        raise ValueError('saved image denominator changed')
    if previous['functions']!=current['functions']:
        raise ValueError('source idiom records changed')
    graphs=[{r['function']:r for r in c['call_graph']} for c in [previous,current]]
    admitted=[admitted_closures(g,results) for g in graphs]
    barriers=[configured_barriers(g,current['image_functions'],a)
              for g,a in zip(graphs,admitted)]
    transitions=Counter((barriers[0][n],barriers[1][n]) for n in current['image_functions'])
    changes=[{'function':n,'previous':barriers[0][n],'current':barriers[1][n]}
             for n in sorted(current['image_functions']) if barriers[0][n]!=barriers[1][n]]
    report={'input_sha256':{name:hashlib.sha256(path.read_bytes()).hexdigest()
                            for name,path in [('previous',args.previous),('current',args.current),
                                              ('outcomes',args.outcomes)]},
            'previous_barriers':dict(Counter(barriers[0].values())),
            'current_barriers':dict(Counter(barriers[1].values())),
            'transitions':[{'previous':a,'current':b,'functions':n}
                           for (a,b),n in sorted(transitions.items())],
            'changed_roots':changes,'admitted_added':sorted(admitted[1]-admitted[0]),
            'admitted_removed':sorted(admitted[0]-admitted[1]),
            'scope':'Structured compiler dependency correction; source idioms and saved denominator unchanged. No fresh compilation, verifier admission or execution inferred.'}
    args.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['changed_roots','input_sha256']}))


if __name__=='__main__':main()
