"""Require real proposal/original execution before observer-free pricing."""
from pathlib import Path
import csv,gzip,json,sys
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.measure.measure import run_plan
from runtime.measure.measurement import rows,table
HERE=Path(__file__).resolve().parent
def engagement(raw,out):
 boot=raw/'kvm/counted';hits=Counter()
 for r in rows(boot/'server/call-counts-pid.csv.gz'):hits[int(r['tgid'])]+=int(r['calls'])
 jobs=rows(boot/'measurement-jobs.csv.gz');data=[];summary=defaultdict(lambda:dict(jobs=0,positive=0,calls=0,peak_vmas=0))
 for r in jobs:
  c=rows(boot/('job-'+r['job']+'-crypto.csv.gz'))[0];h=hits[int(c['pid'])]
  assert (h>0)==(r['linked']=='1'),(r,h)
  data.append(dict(job=r['job'],variant=r['variant'],linked=r['linked'],pid=c['pid'],calls=h,scope='actual primary TGID;aggregate job lifetime,not timer-window calls'))
  s=summary[r['variant']];s['jobs']+=1;s['positive']+=h>0;s['calls']+=h;s['peak_vmas']=max(s['peak_vmas'],int(c['warm_vmas']),int(c['timed_vmas']))
 assert all(summary[v]['positive']>0 for v in ['original','proposal'])
 assert summary['native']['calls']==0
 table(out,'counted-job-execution',data);table(out,'counted-engagement',[dict(variant=k,**v)for k,v in summary.items()]);return summary
def main():
 out=Path(sys.argv[1]).resolve()if len(sys.argv)>1 else HERE
 state=json.loads((ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').read_text());build=Path(state['build']);raw=Path(state['raw'])
 if out!=HERE:build=build/out.name;raw=raw/out.name
 plan=json.loads((out/'session.json').read_text())
 for arm in ['counted','native-before','priced','native-after']:
  boot=raw/'kvm'/arm
  if boot.exists():assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0'
  else:run_plan(plan,out,build,raw,arm=arm)
  if arm=='counted':print(json.dumps(engagement(raw,out)),flush=True)
 print('complete '+str(raw),flush=True)
if __name__=='__main__':main()
