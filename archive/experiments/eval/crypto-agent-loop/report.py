#!/usr/bin/env python3
"""Read the matched memory-policy jobs,keeping unlocked and locked strata separate."""
from pathlib import Path
import argparse,csv,gzip,io,json,math,re,statistics,zipfile
HERE=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(out,name,rows):
 if not rows:return
 p=out/(name+'.csv');p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000,p
def close(a,b):return math.isclose(float(a),float(b),rel_tol=0.00001,abs_tol=0.000001)
def report(raw,out,partial=False,decision_cost_key="qualification_ns"):
 allrows={n:[]for n in ['runs','decisions','requests','checks','jobs','calls','entry-bytes','journal','application-counts','call-counts','sample-misses','sample-attachments']}
 summaries=[];contrasts=[];costs=[];loads=[];contexts=[];rounds=[];counts=[]
 for target,function in [('unlocked','is_mergeable_anon_vma'),('locked','is_mergeable_anon_vma')]:
  for arm in ['native','forward','reverse','counted']:
   label=target+'-'+arm;b=raw/'kvm'/label
   if partial and not(b/'controller.rc.gz').exists():continue
   assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0,label
   s=read(b/'summary.csv.gz')[0];assert s['errors']=='0'and s['clock']=='CLOCK_MONOTONIC_RAW'
   assert int(s['native'])==(arm=='native')and int(s['counted'])==(arm=='counted')and int(s['reverse'])==(arm=='reverse')
   allrows['runs'].append(dict(arm=label,**s));local={}
   for n in allrows:
    if n=='runs':continue
    stem='decision'if n=='decisions'else n;p=b/(stem+'.csv.gz')
    local[n]=read(p)if p.exists()else[]
    allrows[n].extend(dict(arm=label,**r)for r in local[n])
   command=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()));args=command['argv']
   assert '-enable-kvm'in args and args[args.index('-smp')+1]=='4'and args[args.index('-m')+1]=='2048'
   assert command['image_sha256']=='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
   for n in ['clock-before','clock-after']:assert gzip.decompress((b/(n+'.gz')).read_bytes()).strip()==b'tsc'
   contexts.append(dict(arm=label,image_sha256=command['image_sha256'],cpus=4,memory_MiB=2048,actual_clock_before='tsc',actual_clock_after='tsc',pricing_clock=s['clock'],scope='global; native-entry task image; inherited 2048 subprogram cap'))
   attempt=json.loads(gzip.decompress((raw/(label+'-attempt.json.gz')).read_bytes()));assert attempt['controller_rc']==0
   rounds.append(dict(arm=label,host_guest_wall_ns=attempt['host_guest_wall_ns'],guest_round_ns=s['round_ns'],guest_qualification_ns=read(b/'qualification.csv.gz')[0]['elapsed_ns'],scope='qualification excludes fixture setup and host compilation; round excludes fixture setup'))
   samples=2 if arm=='counted'else 12;future=2 if arm=='counted'else 100
   assert len(local['jobs'])==samples*5+future
   assert all(r['result']=='0'and int(r['elapsed_ns'])>0 for r in local['jobs'])
   assert all(r['passed']=='1'for r in local['checks'])and len(local['checks'])==20
   assert all(r['errors']=='0'and int(r['units'])==(64 if arm=='counted'else 4096)for r in local['calls'])
   assert len(local['calls'])==5*(2 if arm=='counted'else 21)
   assert len(local['requests'])==7 and all(r['rc']=='0'for r in local['requests'])
   order=[0,2,0,1,0]if arm=='reverse'else[0,1,0,2,0]
   if arm=='native':order=[0]*5
   for phase in range(5):
    js=[r for r in local['jobs']if int(r['phase'])==phase];cs=[r for r in local['calls']if int(r['phase'])==phase]
    assert len(js)==samples and all(int(r['version'])==order[phase]and r['confirmed']=='0'for r in js)
    summaries.append(dict(arm=label,target=target,phase=phase,version=order[phase],jobs=len(js),median_ns=statistics.median(int(r['elapsed_ns'])for r in js),min_ns=min(int(r['elapsed_ns'])for r in js),max_ns=max(int(r['elapsed_ns'])for r in js),scope='full protected-state crypto application wall; counted is never priced'))
    values=sorted(int(r['elapsed_ns'])/int(r['units'])for r in cs)
    costs.append(dict(arm=label,target=target,phase=phase,version=order[phase],windows=len(cs),units_per_window=cs[0]['units'],median_ns=statistics.median(values),p95_ns=values[math.ceil(len(values)*.95)-1],scope='full mprotect NONE/RW syscall pair'))
   pp=1 if arm=='reverse'else 3;op=3 if arm=='reverse'else 1
   byphase=[[int(r['elapsed_ns'])for r in local['jobs']if int(r['phase'])==p]for p in range(5)]
   gains=[1-a/min(b,c,d)for a,b,c,d in zip(byphase[pp],byphase[pp-1],byphase[pp+1],byphase[op])]
   wins=sum(x>=.05 for x in gains);median=statistics.median(gains);credit=max(0,median)*sorted(byphase[pp-1])[samples//2]*future
   d=local['decisions'][0];q=int(d['qualification_ns']);charged=int(d[decision_cost_key]);keep=arm in ['forward','reverse']and wins*4>=samples*3 and median>=.05 and credit>charged
   assert int(d['wins'])==wins and close(d['median_gain'],median)and close(d['projected_credit_ns'],credit)
   assert int(d['keep'])==keep and int(s['keep'])==keep
   remaining=[r for r in local['jobs']if r['phase']=='5'];assert len(remaining)==future and all(r['confirmed']=='1'and int(r['version'])==(2 if keep else 0)for r in remaining)
   if arm in ['forward','reverse']:
    for version,phase in [(1,op),(2,pp)]:
     baseline=[min(a,b)for a,b in zip(byphase[phase-1],byphase[phase+1])];values=byphase[phase]
     contrasts.append(dict(arm=label,target=target,version=version,application_median_ns=statistics.median(values),native_neighbors_median_ns=statistics.median(baseline),ratio_to_native_neighbors=statistics.median(values)/statistics.median(baseline),paired_median_gain=statistics.median(1-a/b for a,b in zip(values,baseline)),ratio_to_unchanged=statistics.median(values)/statistics.median(byphase[op]),wins_against_faster_native_and_unchanged=wins if version==2 else'',kept=int(keep)if version==2 else'',scope='not causal absent positive counted application engagement; global only'))
   if arm=='native':
    assert not local['entry-bytes']and not local['journal']and not list(b.glob('*.verifier.gz'))
    continue
   journal=local['journal'];assert journal[0]['step']=='invalid-cold-open'and int(journal[0]['result'])<0 and journal[0]['descriptor']=='-1'
   assert all(r['transport_rc']=='0'and r['result']=='0'for r in journal[1:])
   assert journal[-1]['step']=='release'and journal[-1]['descriptor']=='-1'
   words=local['entry-bytes'];assert len(words)==15 and all(r['matched']=='1'and r['function']==function for r in words)
   native_words={(r['word0'],r['word1'])for r in words if r['version']=='0'};assert len(native_words)==1 and words[-1]['phase']=='restored'
   for r in words:
    if r['version']=='0':assert r['target']=='0';continue
    word=int(r['word0']);ip=int(r['trace_address']);assert word&255==0xe9
    rel=(word>>8)&0xffffffff;rel=rel-(1<<32)if rel&(1<<31)else rel
    assert (ip+5+rel)&((1<<64)-1)==int(r['target'])
    exports=read(b/(r['dump_prefix']+'.exports.csv.gz'));assert any(x['function']==function and x['address']==r['target']for x in exports)
   for version in ['original','proposed']:
    attempts=read(b/(version+'.load-attempts.csv.gz'));assert attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
    log=gzip.decompress((b/(version+'.verifier.gz')).read_bytes()).decode();m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and m[2]=='1000000'
    exports=read(b/(version+'.exports.csv.gz'));assert any(x['function']==function for x in exports)
    for x in exports:loads.append(dict(arm=label,version=version,function=x['function'],compiled=1,own_body_admitted=1,complete_load_admitted=1,processed_insns=m[1],limit=m[2],attribution='complete successful real-body load and exported subprogram; level-1 log may retain only last safe marker',all_eBPF_closure='unmeasured; retained native/KOperation boundaries'))
   if arm=='counted':
    assert len(local['sample-attachments'])==2 and all(r['rc']=='0'for r in local['sample-attachments'])
    assert all(r['recursion_misses']=='0'for r in local['sample-misses'])and len(local['sample-misses'])==2
    windows=local['application-counts'];assert len(windows)==10
    for r in windows:
     v=int(r['active_version']);assert v==order[int(r['phase'])]
     assert v==1 or r['original_calls']=='0'
     assert v==2 or r['proposed_calls']=='0'
    for v in [1,2]:
     active=[r for r in windows if int(r['active_version'])==v];hits=sum(int(r['original_calls'if v==1 else'proposed_calls'])for r in active);total=sum(int(r['calls'])for r in local['call-counts']if int(r['version'])==v)
     assert total>=hits
     counts.append(dict(target=target,function=function,version=v,active_application_windows=len(active),positive_application_windows=sum(int(r['original_calls'if v==1 else'proposed_calls'])>0 for r in active),application_window_calls=hits,total_counted_calls=total,application_engaged=int(hits>0),scope='separate counted guest; application plus output validation window; global scope'))
 for name,rows in allrows.items():write(out,name,rows)
 for c in contrasts:
  engaged=any(r['application_engaged']for r in counts if r['target']==c['target'])
  c['scope']=('global unlocked whole job; compiled application engagement; not isolated pair or binding cost'if c['target']=='unlocked'else'locked negative whole job; setup/check entry hits do not establish timed crypto-loop engagement')
 for name,rows in [('application-summary',summaries),('application-contrasts',contrasts),('protection-pair-costs',costs),('per-subprogram',loads),('contexts',contexts),('round-costs',rounds),('engagement',counts)]:write(out,name,rows)
 switch=[]
 for kind,predicate in [('activate',lambda r:int(r['from'])==0 and int(r['to'])>0),('restore',lambda r:int(r['from'])>0 and int(r['to'])==0),('sham',lambda r:r['from']==r['to'])]:
  rows=[r for r in allrows['requests']if r['arm'].endswith(('forward','reverse'))and predicate(r)];v=[int(r['elapsed_ns'])for r in rows]
  if not v:continue
  switch.append(dict(kind=kind,requests=len(rows),median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope='global API plus journal receipt; not isolated kernel patch pause'))
 write(out,'switch-costs',switch)
 cost_summary=[]
 for target in ['unlocked','locked']:
  for arm in ['forward','reverse']:
   label=target+'-'+arm;local=[r for r in costs if r['arm']==label]
   if not local:continue
   for version in [1,2]:
    r=next(r for r in local if r['version']==version);p=r['phase'];native=min(x['median_ns']for x in local if x['phase']in [p-1,p+1]);engaged=any(c['total_counted_calls']for c in counts if c['target']==target)
    cost_summary.append(dict(arm=label,target=target,version=version,syscall_ns=r['median_ns'],native_neighbor_ns=native,ratio=r['median_ns']/native,delta_ns=r['median_ns']-native,compiled_entry_observed='unmeasured within pair-only windows',scope='standalone whole-page mprotect pair control; aggregate counters do not establish target calls within these windows; not binding-only'))
 write(out,'protection-pair-comparisons',cost_summary)
 for r in allrows['runs']:
  if not r['arm'].endswith('counted'):assert not any(x['arm']==r['arm']for x in allrows['sample-attachments'])
 priced=[r for r in allrows['decisions']if r['arm'].endswith(('forward','reverse'))]
 result=dict(successful_KVM_boots=len(allrows['runs']),application_jobs=len(allrows['jobs']),priced_decisions=len(priced),kept=sum(int(r['keep'])for r in priced),rejected=sum(r['keep']=='0'for r in priced),root_instances_admitted=sum(not int(r['native'])for r in allrows['runs'])*2,new_linked_names=0,application_engaged_workload_strata=sum(any(c['application_engaged']for c in counts if c['target']==t)for t in ['unlocked','locked']),component_functions=1,positive_application_calls=sum(c['application_window_calls']for c in counts),total_counted_calls=sum(c['total_counted_calls']for c in counts))
 write(out,'result-summary',[dict(metric=k,value=v)for k,v in result.items()]);print(json.dumps(result),flush=True);return result
def client_evidence(raw,out):
 cases=[];access=[];cleanup=[];logs=[]
 for target in ['unlocked','locked']:
  for arm in ['native','counted','forward','reverse']:
   b=raw/'kvm'/(target+'-'+arm)
   if not(b/'controller.rc.gz').exists():continue
   jobs=read(b/'jobs.csv.gz')
   for serial,job in enumerate(jobs):
    prefix=b/('client-'+str(serial));tag=dict(arm=target+'-'+arm,job=serial,phase=job['phase'],version=job['version'],future=job['confirmed'])
    c=read(Path(str(prefix)+'-crypto.csv.gz'));a=read(Path(str(prefix)+'-access.csv.gz'));f=read(Path(str(prefix)+'-cleanup.csv.gz'))
    assert len(c)==1 and len(a)==3 and len(f)==1
    c=c[0];f=f[0];assert c['message_bytes']=='64'and c['warm_updates']=='512'and c['updates']=='4096'and c['data_ok']=='1'and c['cow_checks']=='2'and c['authentication_refusals']=='1'
    assert c['mode']==('explicit-unlock'if target=='unlocked'else'default-locked')and int(c['locked_kb'])==(0 if target=='unlocked'else 4)
    assert int(c['end_ns'])-int(c['begin_ns'])==int(c['duration_ns'])>0 and c['counter']=='4608'
    assert all(x['passed']=='1'and x['signal']in ['7','11']for x in a)
    assert f['allocations_freed']=='1'and f['remaining_user_page_vmas']=='0'and f['final_locked_kb']=='0'and f['data_ok']=='1'and f['counter']=='4608'
    if target=='unlocked':assert f['unlock_zeroed']=='1'
    log=gzip.decompress(Path(str(prefix)+'.log.gz').read_bytes()).decode();assert 'WK_CRYPTO_OK cases=1'in log
    cases.append(dict(**tag,**c));access.extend(dict(**tag,**x)for x in a);cleanup.append(dict(**tag,**f))
 for name,rows in [('crypto-cases',cases),('crypto-access',access),('crypto-cleanup',cleanup)]:write(out,name,rows)
 contrasts=[]
 for target in ['unlocked','locked']:
  for arm in ['forward','reverse']:
   rows=[x for x in cases if x['arm']==target+'-'+arm]
   if not rows:continue
   for version in ['1','2']:
    x=[r for r in rows if r['version']==version and r['future']=='0'];phase=int(x[0]['phase']);before=[r for r in rows if int(r['phase'])==phase-1];after=[r for r in rows if int(r['phase'])==phase+1]
    actual=statistics.median(int(r['duration_ns'])for r in x);native=statistics.median(min(int(a['duration_ns']),int(b['duration_ns']))for a,b in zip(before,after))
    contrasts.append(dict(target=target,arm=arm,version=version,application_internal_ns=actual,native_neighbor_ns=native,ratio=actual/native,scope='crypto pairs and protection changes; not binding-only; fresh allocation per job'))
 write(out,'crypto-contrasts',contrasts)
 return dict(jobs=len(cases),measured_pairs=len(cases)*4096,COW_checks=len(cases)*2,access_fault_checks=len(access),authentication_refusals=len(cases),allocations_freed=len(cleanup))

def additional_evidence(raw,out):
 meta=[]
 for p in sorted(raw.glob('*.json.gz')):
  try:q=json.loads(gzip.decompress(p.read_bytes()).split(b'\n',1)[0])
  except Exception:continue
  if 'argv'in q and 'wall_ns'in q:meta.append(dict(stage=p.name,rc=q['rc'],wall_ns=q['wall_ns'],scope='host fixture build'if any(x in p.name for x in ['controller-build','client-build'])else'host retained-source relocation/emission or entry audit'))
 write(out,'host-preparation',meta)
 root=[]
 for b in sorted((raw/'kvm').iterdir()):
  if not b.is_dir()or not(b/'controller.rc.gz').exists():continue
  for v in ['original','proposed']:
   p=b/(v+'.exports.csv.gz')
   if p.exists():
    for x in read(p):
     if x['function']=='is_mergeable_anon_vma':root.append(dict(arm=b.name,version=v,**x))
 write(out,'root-code',root)
 jobs=list(csv.DictReader((out/'jobs.csv').open()));future=[]
 for label in ['unlocked-forward','unlocked-reverse','locked-forward','locked-reverse']:
  rows=[x for x in jobs if x['arm']==label and x['confirmed']=='1']
  if not rows:continue
  future.append(dict(arm=label,jobs=len(rows),version=rows[0]['version'],total_actual_wall_ns=sum(int(x['elapsed_ns'])for x in rows),median_actual_wall_ns=statistics.median(int(x['elapsed_ns'])for x in rows),scope='actual remaining jobs; no same-job native counterfactual or realized net-profit claim'))
 write(out,'future-execution',future)
 resources=[]
 rows=list(csv.DictReader((out/'crypto-cases.csv').open()))
 for target in ['unlocked','locked']:
  for arm in ['native','forward','reverse','counted']:
   for version in ['0','1','2']:
    rr=[r for r in rows if r['arm']==target+'-'+arm and r['version']==version and r['future']=='0']
    if rr:resources.append(dict(target=target,arm=arm,version=version,jobs=len(rr),warm_vmas_min=min(int(r['warm_vmas'])for r in rr),warm_vmas_max=max(int(r['warm_vmas'])for r in rr),timed_vmas_min=min(int(r['timed_vmas'])for r in rr),timed_vmas_max=max(int(r['timed_vmas'])for r in rr),locked_kb_min=min(int(r['locked_kb'])for r in rr),locked_kb_max=max(int(r['locked_kb'])for r in rr),scope='fresh private process per job; no shared-mm/high-map resource claim'))
 write(out,'resource-summary',resources)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,default=HERE);p.add_argument('--partial',action='store_true');a=p.parse_args();report(a.raw,a.out,a.partial);print(json.dumps(client_evidence(a.raw,a.out)));additional_evidence(a.raw,a.out)
