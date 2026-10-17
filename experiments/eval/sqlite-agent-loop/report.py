#!/usr/bin/env python3
"""Project actual KVM logs and independently recompute the online decisions."""
from pathlib import Path
import argparse,csv,gzip,io,json,random,statistics
HERE=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(out,name,data):
 if not data:return
 p=out/(name+'.csv');p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w')as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000,p
def report(raw,out):
 raw=raw.resolve();out.mkdir(parents=True,exist_ok=True);allrows={n:[]for n in ['runs','decisions','requests','routing','groups','pairs','trial-contrasts','admission','released','open','final','warmup','policy-inputs']};summaries=[];contrasts=[];native_contrasts=[];costs=[];subprograms=[];batches=queries=0
 for subject in ['scan','lookup']:
  for arm in ['native','forward','reverse','counted','input-counted']:
   label=subject+'-'+arm;base=raw/'kvm'/label
   if not(base/'controller.rc.gz').exists():continue
   rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()));summary=read(base/'summary.csv.gz')if(base/'summary.csv.gz').exists()else[]
   allrows['runs'].append(dict(arm=label,controller_rc=rc,**(summary[0]if summary else dict(errors='',compiled='',counted='',subject='',blocks='',future_batches='',graphs='',round_ns=''))))
   attempt=raw/(label+'-attempt.json.gz')
   if attempt.exists():costs.append(json.loads(gzip.decompress(attempt.read_bytes())))
   if rc:continue
   assert summary[0]['errors']=='0'
   assert gzip.decompress((base/'database-before.gz').read_bytes())==gzip.decompress((base/'database-after.gz').read_bytes())
   jobs=read(base/'jobs.csv.gz');write(out,'jobs-'+label,jobs);batches+=len(jobs);queries+=sum(int(r['queries'])for r in jobs)
   local={}
   for name in allrows:
    if name=='runs':continue
    stems={'decisions':'decision','trial-contrasts':'trial-contrasts'}.get(name,name)
    paths=sorted(base.glob(stems+'-g*.csv.gz'))if name in ['final','warmup']else[base/(stems+'.csv.gz')]
    data=[r for p in paths if p.exists()for r in read(p)];local[name]=data;allrows[name].extend(dict(arm=label,**r)for r in data)
   for r in jobs:
    units=int(r['units']);role=int(r['role']);expected=sum(((i*7919+37)%16384)*17+3 for i in range(units))if role else units*(16384*16383//2*17+16384*3)
    assert int(r['queries'])==units and int(r['checksum'])==expected and r['errors']=='0'
    assert int(r['cpu_begin'])==int(r['cpu_end'])==int(r['group'])+1
    assert r['group']=='0'or r['version']=='-1'
   assert all(int(r['overlap_ns'])>0 for r in local['pairs'])
   assert all(r['selection_rc']==r['rollback_rc']=='0'for r in local['requests'])
   assert all(r['load_rc']=='0'for r in local['admission'])and all(r['live']=='0'for r in local['released'])
   assert all(r['calls']==r['expected']for r in local['routing'])
   assert all(r['calls']=='0'for r in local['routing']if r['group']=='1')
   if arm=='input-counted':
    selected=next(r['pid']for r in local['groups']if r['group']=='0');assert len(local['policy-inputs'])==2
    for r in local['policy-inputs']:
     assert r['pid']==selected and r['slot']==str(int(r['version'])*16)and r['read_errors']=='0'
     assert int(r['calls'])==sum(int(x['calls'])for x in local['routing']if x['version']==r['version'])
     assert int(r['readonly_shared_maps'])<=int(r['calls'])
   for r in local['admission']:
    log=gzip.decompress((base/('v'+r['version']+'-f0.verifier.gz')).read_bytes()).decode()
    assert "('__x64_sys_mmap') is safe for any args that match its prototype"in log
    import re
    processed=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert processed and int(processed[2])==1000000
    subprograms.append(dict(arm=label,version=r['version'],function=r['function'],compiled=1,own_body_admitted=1,complete_load_admitted=1,processed=processed[1],instruction_limit=processed[2],all_eBPF_closure='not measured; checked native mapping boundary',basis='named safe global body and complete load'))
   d=local['decisions'][0];trial=local['trial-contrasts'];assert len(trial)==int(d['blocks'])
   candidate=[int(r['proposal_ns'])for r in trial];reference=[int(r['reference_ns'])for r in trial];savings=[max(0,r-a)for a,r in zip(candidate,reference)];wins=sum(a*100<r*95 for a,r in zip(candidate,reference));blocks=len(trial)
   med=statistics.median_high;faster=med(candidate)*100<med(reference)*95 and wins*4>=blocks*3;fits=med(savings)*int(d['remaining_batches'])>int(d['guest_qualification_ns']);keep=arm in ['forward','reverse']and faster and fits
   assert int(d['wins'])==wins and int(d['median_proposal_ns'])==med(candidate)and int(d['median_reference_ns'])==med(reference)and int(d['median_saving_ns'])==med(savings)
   assert int(d['faster'])==faster and int(d['projected_cost_fits'])==fits and int(d['keep'])==keep
   expected_future=2 if arm.endswith('counted')else 256
   future=[r for r in jobs if r['stage']=='future'and r['group']=='0'];assert len(future)==expected_future and all(int(r['version'])==(1 if keep else-1)for r in future)
   for group in ['0','1']:
    for stage in ['trial','future']:
     for version in ['-1','0','1']:
      selected=[r for r in jobs if r['group']==group and r['stage']==stage and r['version']==version]
      if selected:summaries.append(dict(arm=label,group=group,role=selected[0]['role'],stage=stage,version=version,batches=len(selected),queries=sum(int(r['queries'])for r in selected),median_batch_ns=med([int(r['elapsed_ns'])for r in selected]),minor_faults=sum(int(r['minor_faults'])for r in selected)))
   if arm in ['forward','reverse']:
    generator=random.Random(17);ratios=[];baseline_names=['native_before_ns','native_after_ns','unchanged_ns'];baseline_values={k:[int(r[k])for r in trial]for k in baseline_names};bootstrap={k:[]for k in baseline_names}
    for n in range(20000):
     indices=[generator.randrange(blocks)for i in range(blocks)];a=med([candidate[i]for i in indices]);ratios.append(a/med([reference[i]for i in indices]))
     for k in baseline_names:bootstrap[k].append(a/med([baseline_values[k][i]for i in indices]))
    ratios.sort();contrasts.append(dict(arm=label,metric='subject batch versus faster paired native neighbors and unchanged',ratio=med(candidate)/med(reference),bootstrap_low=ratios[500],bootstrap_high=ratios[19499],bootstrap_block_samples=20000,all_samples_retained=True))
    for k in baseline_names:
     values=sorted(bootstrap[k]);native_contrasts.append(dict(arm=label,baseline=k,proposal_batch_ns=med(candidate),baseline_batch_ns=med(baseline_values[k]),ratio=med(candidate)/med(baseline_values[k]),bootstrap_low=values[500],bootstrap_high=values[19499],scope='whole SQLite request batch; not syscall or binding cost'))
 for name,data in allrows.items():write(out,name,data)
 write(out,'application-summary',summaries);write(out,'contrasts',contrasts);write(out,'native-comparisons',native_contrasts);write(out,'round-costs',costs);write(out,'per-subprogram',subprograms)
 primary=[r for r in allrows['decisions']if r['arm'].endswith(('forward','reverse'))];transitions=[r for r in allrows['requests']if r['arm'].endswith(('forward','reverse'))and r['trial']=='1']
 control_costs=[]
 for kind,field in [('trial selection','selection_ns'),('actual rollback','rollback_ns')]:
  values=[int(r[field])for r in transitions]
  if values:control_costs.append(dict(kind=kind,requests=len(values),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope='self-selection API wall; no global pause bound'))
 write(out,'control-cost-summary',control_costs)
 result=dict(actual_KVM_boots=len(allrows['runs']),successful_KVM_boots=sum(r['controller_rc']==0 for r in allrows['runs']),application_batches=batches,query_requests=queries,pricing_decisions=len(primary),kept=sum(int(r['keep'])for r in primary),rejected=sum(r['keep']=='0'for r in primary),compiled_entry_hits=sum(int(r['calls'])for r in allrows['routing']),observed_eligible_inputs=sum(int(r['readonly_shared_maps'])for r in allrows['policy-inputs']),input_read_errors=sum(int(r['read_errors'])for r in allrows['policy-inputs']),root_instances_admitted=len(allrows['admission']),root_instances_retired=len(allrows['released']),new_unique_names=0)
 write(out,'result-summary',[dict(metric=k,value=v)for k,v in result.items()])
 print(json.dumps(result),flush=True);return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();report(a.raw,a.out)
