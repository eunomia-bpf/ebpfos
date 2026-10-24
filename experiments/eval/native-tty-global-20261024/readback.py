#!/usr/bin/env python3
"""Extract a small independent rerun receipt; keep its full table compressed."""
import argparse,csv,gzip,io,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();out=a.out.resolve()
def obj(path):return json.loads(gzip.decompress(path.read_bytes()))
assert obj(raw/'suite-exit.json.gz')['returncode']==0
assert obj(raw/'audit.json.gz')['returncode']==0
assert obj(raw/'report.json.gz')['returncode']==0
path=raw/'analysis/results.csv';compressed=path.with_suffix('.csv.gz')
if path.exists():payload=path.read_bytes()
else:payload=gzip.decompress(compressed.read_bytes())
rows=list(csv.DictReader(io.StringIO(payload.decode())));extract=[]
def add(kind,metric,value,source=raw,**kw):extract.append(dict(kind=kind,metric=metric,value=value,source=str(source),**kw))
for row in rows:
 if row['kind']in ['scope','summary','guest','runner','build']:
  add(row['kind'],row['metric'],row['value'],row['source'],backend=row['backend'],run=row['run'],elapsed_ns=row['elapsed_ns'])
for backend in ['native','livepatch']:
 for phase in ['native','before','fixed','restored']:
  group=[x for x in rows if x['kind']=='case'and x['backend']==backend and x['phase'].startswith(phase+'-')]
  add('behavior',phase+'_mismatches',sum(int(x['mismatches'])for x in group),backend=backend)
  add('behavior',phase+'_pairs',sum(int(x['repeats'])for x in group),backend=backend)
for backend in ['native','livepatch']:
 switches=[x for x in rows if x['kind']=='switch'and x['backend']==backend]
 add('switch',backend+'_recorded_calls',len(switches),backend=backend)
 if backend=='native':values=[int(x['wall_ns'])for x in switches if x['from']!=x['to']and x['operation']not in ['prepare','close']]
 else:values=[int(x['completion_ns'])for x in switches if x['operation']=='install']
 add('switch','completion_min_ns',min(values),backend=backend);add('switch','completion_max_ns',max(values),backend=backend)
add('suite','elapsed_ns',obj(raw/'suite-exit.json.gz')['elapsed_ns'])
fields=['kind','backend','run','metric','value','elapsed_ns','source'];out.mkdir(parents=True,exist_ok=True)
with(out/'results.csv').open('w',newline='')as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(extract)
scope={x['metric']:int(x['value'])for x in rows if x['kind']=='scope'};assert scope['KVM_attempts']==6 and scope['ioctl_pairs']==189072 and scope['new_agent_decisions']==0
text=f"The single command `python3 experiments/eval/native-tty-global-20261024/suite.py --work /var/tmp/wk-native-tty-suite-20261024-01 --out results/wk-native-tty-suite-20261024-01 --jobs 8` rebuilds the comparison image, runs the smoke pair and two priced backend orders, and independently audits all outputs. It finishes six KVM boots and {scope['ioctl_pairs']:,} TTY ioctl pairs with no setup or worker failure. This fresh image/epoch is separate from the first comparison; per-guest ratios and intervals stay separate in the CSV. The native versions remain trusted built-in code, both backends publish globally, and there is no per-process or agent-benefit claim. Raw `{a.raw}` retains the complete case table compressed under `analysis/results.csv.gz`. [CSV](results.csv)."
(out/'analysis.md').write_text(text+'\n');compressed.write_bytes(gzip.compress(payload))
# Preserve raw content losslessly while keeping the shared disk compressed.
if path.exists():path.unlink()
p=raw/'analysis/analysis.md'
if p.exists():p.with_suffix('.md.gz').write_bytes(gzip.compress(p.read_bytes()));p.unlink()
assert(out/'results.csv').stat().st_size<=1_000_000
print(dict(KVM_attempts=6,ioctl_pairs=scope['ioctl_pairs'],CSV_bytes=(out/'results.csv').stat().st_size))
