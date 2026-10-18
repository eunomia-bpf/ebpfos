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
 if 'phases'in plan:return report_versions(raw,out,plan)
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

def report_versions(raw,out,plan):
 """Keep candidate selection, measured benefit and charged loop cost separate."""
 clock=plan.get('clock','CLOCK_MONOTONIC_RAW');jobs=[];commands=[];runs=[];groups=[];contrasts=[];decisions=[]
 from math import isclose
 for boot in sorted((raw/'kvm').iterdir()):
  if not boot.is_dir():continue
  assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0'
  for n in ['clock-before','clock-after']:assert gzip.decompress((boot/(n+'.gz')).read_bytes()).strip()==b'tsc'
  summary=rows(boot/'measurement-summary.csv.gz')[0];native=summary['native']=='1'
  assert summary['errors']=='0'and summary['clock']==clock
  local=rows(boot/'measurement-jobs.csv.gz');training=plan['rounds']*len(plan['phases'])*len(plan['workloads'])*(plan['samples']+plan['warmups'])
  evolution=plan.get('evolution');future=evolution['future_jobs']if evolution else 0
  assert len(local)==int(summary['jobs'])==training+future
  expected=[]
  for round in range(plan['rounds']):
   order=list(plan['phases']);order=order[::-1]if plan.get('reverse_rounds')and round%2 else order
   for phase,p in enumerate(order):
    for w in plan['workloads']:
     for sample in range(plan['warmups']+plan['samples']):expected.append((round,phase,p['name'],w['name'],int(sample<plan['warmups'])))
  chosen=None
  if evolution:
   d=rows(boot/'measurement-decision.csv.gz')[0];chosen=evolution['proposal']if d['keep']=='1'else'native'
   assert d['clock']==clock and int(d['future_jobs'])==future
   for key in ['proposal','reference','workload']:assert d[key]==evolution[key]
   if 'known_cost_file'in evolution:
    with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:assert int(d['known_cost_ns'])==int(z.read('build/'+evolution['known_cost_file'].lstrip('/')))
   assert int(d['charged_cost_ns'])==int(d['known_cost_ns'])+int(d['predecision_guest_ns'])
   assert d['native']==summary['native']and d['observed']==str(int(boot.name=='counted'))
   expected.extend((plan['rounds'],0,chosen,evolution['workload'],0)for _ in range(future))
  assert [(int(r['round']),int(r['phase']),r['variant'],r['workload'],int(r['warmup']))for r in local]==expected
  for i,r in enumerate(local):
   assert int(r['job'])==i and r['exit_status']=='0'and r['clock']==clock
   assert int(r['end_ns'])-int(r['begin_ns'])==int(r['elapsed_ns'])>0
   assert int(r['linked'])==int(not native and r['variant']!='native')
  jobs.extend(dict(arm=boot.name,**r)for r in local);runs.append(dict(arm=boot.name,**summary))
  for w in plan['workloads']:
   for variant in dict.fromkeys(p['name']for p in plan['phases']):
    pop=[r for r in local[:training]if r['workload']==w['name']and r['variant']==variant and r['warmup']=='0'];values=[int(r['elapsed_ns'])for r in pop]
    groups.append(dict(arm=boot.name,workload=w['name'],variant=variant,jobs=len(pop),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope='complete subprocess wall; probe-free pricing is a separate arm'))
  gains=[];credits=[]
  if evolution:
   for round in range(plan['rounds']):
    subset=[r for r in local[:training]if int(r['round'])==round and r['workload']==evolution['workload']and r['warmup']=='0']
    values={v:[int(r['elapsed_ns'])for r in subset if r['variant']==v]for v in ['native',evolution['reference'],evolution['proposal']]}
    for i,p in enumerate(values[evolution['proposal']]):
     n=min(values['native'][i::plan['samples']]);original=values[evolution['reference']][i]
     gain=1-p/min(n,original);gains.append(gain);credits.append(max(0,n-p))
     contrasts.append(dict(arm=boot.name,workload=evolution['workload'],round=round,sample=i,native_ns=n,reference_ns=original,proposal_ns=p,gain=gain,scope='matched full subprocess windows; faster native phase and unchanged candidate required'))
   wins=sum(g>=evolution.get('minimum_gain',.05)for g in gains);gain=statistics.median(gains);credit=statistics.median(credits)*future
   assert int(d['wins'])==wins and int(d['samples'])==len(gains)
   assert isclose(float(d['median_gain']),gain,rel_tol=1e-5,abs_tol=1e-6)
   assert isclose(float(d['projected_credit_ns']),credit,rel_tol=1e-5,abs_tol=1)
   keep=not native and boot.name!='counted'and gain>=evolution.get('minimum_gain',.05)and wins>=evolution.get('minimum_win_fraction',.75)*len(gains)and credit>int(d['charged_cost_ns'])
   assert int(d['keep'])==keep;decisions.append(dict(arm=boot.name,**d))
  if not native:
   cc=rows(boot/'command-times.csv.gz');replies=[json.loads(l)for l in gzip.decompress((boot/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()]
   assert len(cc)==len(replies)==2*sum('catalog'in p for p in plan['phases'])+plan['rounds']*len(plan['phases'])+(2 if evolution else 0)
   for c,r in zip(cc,replies):
    assert c['clock']==clock and c['errno']=='0'and c['partial']=='0'and c['recovery_pending']=='0'and c['active_matches']=='1'
    assert r['errno']==0 and not r['partial']and not r['recovery_pending']
    assert set(r['active'])==(set(plan['functions'])if c['operation']=='link'else set())
    assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])>0
    commands.append(dict(arm=boot.name,kind='verify_materialize_link'if c['operation']=='link'else'restore_or_native_noop',**c))
   words=rows(boot/'server/entry-bytes.csv.gz');assert words and all(r['matched']=='1'for r in words)
 costs=[]
 for arm in sorted({r['arm']for r in commands}):
  for kind in sorted({r['kind']for r in commands if r['arm']==arm}):
   values=[int(r['elapsed_ns'])for r in commands if r['arm']==arm and r['kind']==kind]
   costs.append(dict(arm=arm,kind=kind,requests=len(values),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope='actual catalog re-offer/load plus IPC/journal; not warm selection or isolated pause'))
 for name,data in [('measurement-jobs',jobs),('measurement-commands',commands),('measurement-runs',runs),('measurement-phases',groups),('measurement-contrasts',contrasts),('measurement-command-costs',costs),('measurement-decisions',decisions)]:table(out,name,data)
 return dict(boots=len(runs),jobs=len(jobs),commands=len(commands),keeps=sum(r['keep']=='1'for r in decisions),new_linked_names=0)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(report(a.raw,a.out)))

if __name__=='__main__':main()
