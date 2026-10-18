"""Read the common named-link client's workload and command timing tables."""
from pathlib import Path
import argparse,csv,gzip,io,json,statistics,zipfile

def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def table(out,name,data,fields=None):
 if not data and not fields:return
 with(out/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fields or list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert(out/(name+'.csv')).stat().st_size<=1_000_000

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 clock=plan.get('clock','CLOCK_MONOTONIC_RAW')
 jobs=[];commands=[];summaries=[];phases=[];contrasts=[];command_groups=[]
 for b in sorted((raw/'kvm').iterdir()):
  if not b.is_dir():continue
  assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0,b
  for n in ['clock-before','clock-after']:assert gzip.decompress((b/(n+'.gz')).read_bytes()).strip()==b'tsc'
  summary=rows(b/'measurement-summary.csv.gz')[0];native=summary['native']=='1'
  assert summary['errors']=='0'and summary['clock']==clock
  local=rows(b/'measurement-jobs.csv.gz');expected=plan['rounds']*3*len(plan['workloads'])*(plan['warmups']+plan['samples'])
  assert int(summary['jobs'])==len(local)==expected
  assert [int(r['job'])for r in local]==list(range(expected))
  for r in local:
   assert r['exit_status']=='0'and r['clock']==clock
   assert int(r['end_ns'])-int(r['begin_ns'])==int(r['elapsed_ns'])>0
   assert int(r['linked'])==(not native and r['phase']=='1')
  jobs.extend(dict(arm=b.name,**r)for r in local);summaries.append(dict(arm=b.name,**summary))
  for workload in plan['workloads']:
   name=workload['name'];by_phase={}
   for phase in range(3):
    pop=[r for r in local if r['workload']==name and int(r['phase'])==phase and r['warmup']=='0'];assert len(pop)==plan['rounds']*plan['samples']
    by_phase[phase]=pop;values=[int(r['elapsed_ns'])for r in pop]
    phases.append(dict(arm=b.name,workload=name,phase=phase,linked=int(not native and phase==1),jobs=len(pop),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope='full subprocess/application wall; warmups excluded'))
   before=[int(r['elapsed_ns'])for r in by_phase[0]];middle=[int(r['elapsed_ns'])for r in by_phase[1]];after=[int(r['elapsed_ns'])for r in by_phase[2]]
   ratios=[c/min(a,z)for a,c,z in zip(before,middle,after)]
   contrasts.append(dict(arm=b.name,workload=name,middle_is_compiled=int(not native),paired_jobs=len(ratios),paired_ratio_median=statistics.median(ratios),ratio_of_medians=statistics.median(middle)/statistics.median([min(a,z)for a,z in zip(before,after)]),scope='same argv; middle versus faster native neighbors; subprocess wall,not binding-only cost'))
  if not native:
   cc=rows(b/'command-times.csv.gz');assert len(cc)==2+plan['rounds']*3
   replies=[json.loads(l)for l in gzip.decompress((b/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()]
   assert len(replies)==len(cc);last=set()
   for i,(c,r)in enumerate(zip(cc,replies)):
    assert c['clock']==clock and c['errno']=='0'and c['partial']=='0'and c['recovery_pending']=='0'and c['active_matches']=='1'
    assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])>0
    active=set(r['active']);assert active in [set(),set(plan['functions'])]
    kind='cold_verify_link'if i==0 else'warm_link'if active and not last else'restore'if last and not active else'native_noop'
    commands.append(dict(arm=b.name,kind=kind,**c));last=active
   words=rows(b/'server/entry-bytes.csv.gz');assert words and all(r['matched']=='1'for r in words)
 for arm in sorted({r['arm']for r in commands}):
  for kind in sorted({r['kind']for r in commands if r['arm']==arm}):
   v=[int(r['elapsed_ns'])for r in commands if r['arm']==arm and r['kind']==kind]
   command_groups.append(dict(arm=arm,kind=kind,requests=len(v),median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope='client IPC plus complete command/journal wall; not isolated switch pause'))
 for name,data in [('measurement-jobs',jobs),('measurement-commands',commands),('measurement-runs',summaries),('measurement-phases',phases),('measurement-contrasts',contrasts),('measurement-command-costs',command_groups)]:table(out,name,data)
 return dict(boots=len(summaries),jobs=len(jobs),commands=len(commands),new_linked_names=0)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(report(a.raw,a.out)))

if __name__=='__main__':main()
