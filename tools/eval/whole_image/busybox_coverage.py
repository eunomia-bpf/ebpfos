"""Join canonical BusyBox trace names to measured whole-image closure flags."""
from collections import Counter
import csv
from pathlib import Path

from reachability import Reachability


def trace_names(path):
    with Path(path).open() as stream:
        return {row['function'] for row in csv.DictReader(stream, delimiter='\t')}


def measure(rows, graph, names):
    from report import cause, owner
    names = set(names)
    by_name = {row['function']: row for row in rows}
    closed = {name for name in names if name in by_name
              and by_name[name]['compiled'] and by_name[name]['admitted']
              and by_name[name]['closure_complete'] and not by_name[name].get('native_entry')}
    reach = Reachability(graph)
    blocked = Counter(); unavailable_verdicts = Counter(); details = {}
    for root in sorted(names - closed):
        members, external, _ = reach(root)
        for name in external:
            blocked[name] += 1
            details[name] = ('unavailable body or binding', 'unavailable body or binding', 'SC')
        for name in members:
            row = by_name.get(name)
            if row is None:
                # Compact historical tables may omit auxiliary verdicts. An
                # absent retained verdict is not an observed rejection.
                unavailable_verdicts[name] += 1
                continue
            if row.get('native_entry'):
                continue
            if name in details:
                blocked[name] += 1
                continue
            if int(graph[name]['indirect']):
                state, diagnostic, lane = 'indirect source edge', 'unresolved indirect source edge', 'SC'
            elif not row['compiled']:
                state, diagnostic = 'not compiled', cause(row)
                lane = owner(diagnostic, [])
            elif not row['admitted']:
                state, diagnostic = row.get('own_body_verdict', 'not checked'), cause(row)
                lane = owner(diagnostic, [])
            else:
                continue
            blocked[name] += 1
            details[name] = (state, diagnostic, lane)
    denominator = len(names)
    target = (4 * denominator + 4) // 5
    return dict(denominator=denominator, matched=len(names & by_name.keys()),
        compiled=sum(by_name[n]['compiled'] for n in names & by_name.keys()),
        own_body_admitted=sum(by_name[n]['admitted'] for n in names & by_name.keys()),
        closure_complete=len(closed), percent=100*len(closed)/denominator if denominator else 0,
        target_minimum=target, remaining=max(0, target-len(closed)),
        unmatched=sorted(names-by_name.keys()),
        blocking_callees=[dict(callee=name, functions=count, state=details[name][0],
            cause=details[name][1], owner=details[name][2])
            for name,count in sorted(blocked.items(), key=lambda item: (-item[1], item[0]))],
        retained_auxiliary_verdicts_unavailable=[dict(callee=name, functions=count)
            for name,count in sorted(unavailable_verdicts.items(), key=lambda item: (-item[1], item[0]))],
        scope='unique trace functions; recorded native imports are satisfied; replacement execution untested')


def line(data):
    blockers = '; '.join(f"`{d['callee']}` {d['functions']}" for d in data['blocking_callees'][:3])
    return (f"BusyBox paths: **{data['closure_complete']}/{data['denominator']:,} ({data['percent']:.2f}%) "
            f"admitted with closure**; 80% target {data['target_minimum']}, gap {data['remaining']}. "
            f"Largest path blockers (overlapping): {blockers}. "
            "Recorded native imports satisfy dependencies; replacement/boot execution remains untested.")
