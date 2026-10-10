#!/usr/bin/env python3
"""Extract the rearm/stop observations without rewriting raw output."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
import statistics

p=argparse.ArgumentParser()
p.add_argument('raw_dir',type=Path)
p.add_argument('--csv',required=True,type=Path)
args=p.parse_args()
raw=gzip.decompress((args.raw_dir/'console.log.gz').read_bytes()).decode(errors='replace')
assert 'PX1_EXIT=0' in raw and 'PX1_FAILURE' not in raw
assert not any(s in raw for s in ('WARNING:','Oops:','kernel BUG'))
fields=('index policy first_tid second_tid initial_blocked blocked_after_action checked_allow '
        'stop_after_gate attempted skipped rearm_rc rearm_errno entered completed retained exited '
        'first_before_tag first_after_tag second_before_tag second_after_tag after_action_remaining_ns '
        'after_first_remaining_ns after_window_remaining_ns action_ns rearm_ns first_exit_after_action_ns '
        'observation_ns stop_tid stop_contended stop_wait_ns timer_deleted error').split()
rows=[]
for line in raw.splitlines():
    if line.startswith('PX1_REARM '):
        pairs=re.findall(r'(\w+)=(-?\d+)',line)
        row={k:int(v) for k,v in pairs}
        assert len(pairs)==len(fields) and set(row)==set(fields),line
        rows.append(row)
assert len(rows)==raw.count('PX1_REARM ')==30
for index,row in enumerate(rows):
    policy=index//6
    assert row['index']==index and row['policy']==policy
    assert row['initial_blocked']==row['timer_deleted']==1
    assert row['blocked_after_action']==int(policy not in (1,4))
    assert row['checked_allow']==int(policy!=3)
    assert row['stop_after_gate']==int(policy in (2,3))
    assert row['attempted']==int(policy!=3) and row['skipped']==int(policy==3)
    for key in ('error','rearm_rc','rearm_errno','after_action_remaining_ns','after_window_remaining_ns'):
        assert row[key]==0
    assert row['entered']==row['completed']==row['retained']==row['exited']
    assert row['entered'] in (1,2)
    assert row['first_before_tag']==row['first_after_tag']==0x12340000+index
    assert row['first_tid']>0 and row['observation_ns']>=250000000
    if row['entered']==2:
        assert row['second_before_tag']==row['second_after_tag']==0x12340000+index
        assert row['second_tid']>0 and row['second_tid']!=row['first_tid']
    else:
        assert row['second_before_tag']==row['second_after_tag']==row['second_tid']==0
    if policy==1:
        assert row['first_exit_after_action_ns']<0
    else:
        assert row['first_exit_after_action_ns']>0
    assert row['rearm_ns']>0 if policy!=3 else row['rearm_ns']==0
    if policy==4:
        assert row['stop_contended']==1 and row['stop_tid']>0
        assert 5000000<=row['stop_wait_ns']<=row['action_ns']
    else:
        assert row['stop_tid']==row['stop_contended']==row['stop_wait_ns']==0
assert raw.count('PX1_RESULT ')==1
assert f"PX1_RESULT cases=30 entries={sum(r['entered'] for r in rows)} completions={sum(r['completed'] for r in rows)} timers_deleted=30 error=0" in raw
with args.csv.open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert args.csv.stat().st_size<=1000000
def stats(values):
    return dict(n=len(values),min_ns=min(values),median_ns=statistics.median(values),max_ns=max(values))
groups={}
for policy in range(5):
    group=[r for r in rows if r['policy']==policy]
    groups[policy]=dict(cases=len(group),entries=sum(r['entered'] for r in group),
                        second_callbacks=sum(r['entered']-1 for r in group),
                        armed_after_first=sum(r['after_first_remaining_ns']>0 for r in group),
                        attempts=sum(r['attempted'] for r in group),skips=sum(r['skipped'] for r in group))
    for key in ('action_ns','rearm_ns','first_exit_after_action_ns','observation_ns','after_first_remaining_ns'):
        groups[policy][key]=stats([r[key] for r in group])
    if policy==4:
        groups[policy]['stop_wait_ns']=stats([r['stop_wait_ns'] for r in group])
report=dict(cases=30,entries=sum(r['entered'] for r in rows),timers_deleted=30,
            csv_bytes=args.csv.stat().st_size,parsing_repairs=[],by_policy=groups,
            guest_identity=[line for line in raw.splitlines() if 'Linux version ' in line or line.startswith('Linux (none)')],
            runtime=[line for line in raw.splitlines() if line.startswith('PX1_RUNTIME ')],
            clock_notices=[line for line in raw.splitlines() if 'clocksource:' in line and
                           any(s in line for s in ('unstable','watchdog','Switched'))])
(args.raw_dir/'analysis.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
