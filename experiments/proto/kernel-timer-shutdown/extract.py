#!/usr/bin/env python3
"""Extract every kernel timer control without changing its raw log."""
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
assert 'PX1_EXIT=0' in raw
assert not any(s in raw for s in ('WARNING:','Oops:','kernel BUG'))
fields=('index policy api_rc callback_cpu active_after_api pending_after_api function_after_api '
        'api_returned_at_release callback_function_at_release callback_rearm_rc callback_pending_after_rearm '
        'active_before_late_arm late_rearm_rc pending_after_late_arm function_after_late_arm future_callbacks '
        'first_before_tag first_after_tag future_tag callback_hold_ns api_ns callback_finish_after_api_ns '
        'producer_arm_ns observation_ns final_entries final_active final_pending final_function error').split()
rows=[]
for line in raw.splitlines():
    marker='PX1_SHUTDOWN '
    if marker in line:
        payload=line.split(marker,1)[1]
        pairs=re.findall(r'(\w+)=(-?\d+)',payload)
        row={k:int(v) for k,v in pairs}
        assert len(pairs)==len(fields) and set(row)==set(fields),line
        rows.append(row)
assert len(rows)==raw.count('PX1_SHUTDOWN ')==24
for index,row in enumerate(rows):
    policy=index//6
    sync=policy%2
    shutdown=policy>=2
    assert row['index']==index and row['policy']==policy
    assert row['callback_cpu']==0
    assert row['active_after_api']==row['api_returned_at_release']==1-sync
    assert row['function_after_api']==row['function_after_late_arm']==int(not shutdown)
    assert row['api_rc'] in (0,1) and row['callback_rearm_rc'] in (0,1)
    assert row['late_rearm_rc'] in (0,1)
    assert row['callback_function_at_release']==int(policy!=2)
    assert row['future_callbacks'] in (0,1)
    assert row['final_entries']==1+row['future_callbacks']
    assert row['first_before_tag']==row['first_after_tag']==0x12340000+index
    assert row['future_tag']==(0x12340000+index if row['future_callbacks'] else 0)
    for key in ('pending_after_api','active_before_late_arm','final_active','final_pending','final_function','error'):
        assert row[key]==0
    assert (row['callback_finish_after_api_ns']<0)==bool(sync)
    assert row['callback_hold_ns']>0 and row['api_ns']>0 and row['observation_ns']>0
assert raw.count('PX1_RESULT ')==1
assert 'PX1_RESULT cases=24 expected_cases=24 final_active=0 final_pending=0 final_function=0 error=0' in raw
with args.csv.open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert args.csv.stat().st_size<=1000000
def stats(values):
    return dict(n=len(values),min_ns=min(values),median_ns=statistics.median(values),max_ns=max(values))
groups={}
for policy in range(4):
    group=[r for r in rows if r['policy']==policy]
    groups[policy]=dict(cases=len(group),api_rc=[r['api_rc'] for r in group],
                        callback_pending=[r['callback_pending_after_rearm'] for r in group],
                        late_rearm_rc=[r['late_rearm_rc'] for r in group],
                        late_pending=sum(r['pending_after_late_arm'] for r in group),
                        future_callbacks=sum(r['future_callbacks'] for r in group))
    for key in ('callback_hold_ns','api_ns','callback_finish_after_api_ns','producer_arm_ns','observation_ns'):
        groups[policy][key]=stats([r[key] for r in group])
report=dict(cases=24,callback_entries=sum(r['final_entries'] for r in rows),
            csv_bytes=args.csv.stat().st_size,parsing_repairs=[],by_policy=groups,
            guest_identity=[line for line in raw.splitlines() if 'Linux version ' in line or line.startswith('Linux (none)')],
            clock_notices=[line for line in raw.splitlines() if 'clocksource:' in line and
                           any(s in line for s in ('unstable','watchdog','Switched'))])
(args.raw_dir/'analysis.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
