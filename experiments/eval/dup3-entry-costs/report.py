#!/usr/bin/env python3
"""Read actual matched native/direct/task dup3 calls; never infer binding cost."""
from pathlib import Path
import argparse,csv,gzip,io,json,math,re,statistics
HERE=Path(__file__).resolve().parent
IMAGE_SHA='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(out,name,rows):
 if not rows:return
 p=out/(name+'.csv');p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000,p

def direct_diagnostic(raw,out):
    b=raw/'kvm/direct-counted'
    if not(b/'controller.rc.gz').exists():return 0
    assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==1
    s=read(b/'summary.csv.gz')[0]
    assert s['errors']=='2' and s['counted']=='1' and s['root_instances']=='2'
    checks=read(b/'checks.csv.gz');assert len(checks)==95 and all(r['pass']=='1' and r['result']==r['expected'] for r in checks)
    windows=read(b/'window-counts.csv.gz');assert len(windows)==40
    for r in windows:
        v=int(r['version']);units=int(r['units'])
        assert int(r['original_calls'])==(units if v==1 else 0) and int(r['copy_calls'])==(units if v==2 else 0)
    live=read(b/'released.csv.gz');assert len(live)==2 and all(r['live']=='1' for r in live)
    words=read(b/'entry-bytes.csv.gz');assert len(words)==13 and all(r['matched']=='1' for r in words) and words[-1]['version']=='0' and words[-1]['phase']=='restored'
    journal=read(b/'journal.csv.gz');assert journal[-1]['step']=='release' and journal[-1]['result']=='0' and journal[-1]['descriptor']=='-1'
    loads=[]
    for version in ['original','copy']:
        a=read(b/(version+'.load-attempts.csv.gz'));assert a[-1]['load_rc']=='0'
        for r in read(b/(version+'.exports.csv.gz')):loads.append(dict(version=version,**r,scope='complete diagnostic load admitted; final target IDs still live; no pricing credit'))
    for name,rows in [('checks',checks),('window-counts',windows),('released',live),('entry-bytes',words),('journal',journal),('subprograms',loads)]:write(out,'diagnostic-'+name,rows)
    assert len({(r['word0'],r['word1']) for r in words if r['version']=='0'})==1
    for r in words:
        if r['version']=='0':assert r['target']=='0';continue
        word=int(r['word0']);assert word&255==0xe9
        relative=(word>>8)&0xffffffff
        if relative&(1<<31):relative-=1<<32
        assert (int(r['trace_address'])+5+relative)&((1<<64)-1)==int(r['target'])
        assert any(x['function']==r['function'] and x['address']==r['target'] for x in read(b/(r['dump_prefix']+'.exports.csv.gz')))
    command=json.loads(gzip.decompress((raw/'kvm/direct-counted-command.json.gz').read_bytes()));argv=command['argv']
    assert '-enable-kvm' in argv and argv[argv.index('-smp')+1]=='4' and argv[argv.index('-m')+1]=='2048' and command['image_sha256']==IMAGE_SHA
    for phase in ['clock-before','clock-after']:assert gzip.decompress((b/(phase+'.gz')).read_bytes()).strip()==b'tsc'
    write(out,'diagnostic-context',[dict(boot='direct-counted',image_sha256=IMAGE_SHA,cpus=4,memory_MiB=2048,clock_before='tsc',clock_after='tsc',counter_timings_priced=0)])
    write(out,'diagnostic-summary',[dict(boot='direct-counted',controller_rc=1,functional_checks=95,failed_functional_checks=0,timed_compiled_calls=1024,actual_loads_admitted=2,native_restoration='matched',descriptor_release='success',target_IDs_still_live=2,acceptance='retirement precondition failed; direct pricing cancelled',reason='published global graphs retained for possible in-flight old frames')])
    return 1

def report(raw,out,partial=False):
 tables={n:[]for n in ['runs','calls','checks','requests','journal','entry-bytes','window-counts','released','admission','view-refusals','sample-attachments','sample-misses','call-counts']}
 summary=[];contrasts=[];shams=[];contexts=[];rounds=[];loads=[];code=[];bounds=[]
 plans=[('task','counted'),('native','native'),('task','forward'),('task','reverse')]
 for route,arm in plans:
  label=route+'-'+arm;b=raw/'kvm'/label
  if partial and not(b/'controller.rc.gz').exists():continue
  assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0,label
  s=read(b/'summary.csv.gz')[0];assert s['errors']=='0'and s['clock']=='CLOCK_MONOTONIC_RAW'and s['route']==route and s['arm']==arm
  assert int(s['counted'])==(arm=='counted')and int(s['reverse'])==(arm=='reverse')
  tables['runs'].append(dict(boot=label,**s));local={}
  for n in tables:
   if n=='runs':continue
   p=b/(n+'.csv.gz');local[n]=read(p)if p.exists()else[];tables[n].extend(dict(boot=label,**r)for r in local[n])
  command=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()));argv=command['argv'];assert '-enable-kvm'in argv and argv[argv.index('-smp')+1]=='4'and argv[argv.index('-m')+1]=='2048'and command['image_sha256']==IMAGE_SHA
  for phase in ['clock-before','clock-after']:assert gzip.decompress((b/(phase+'.gz')).read_bytes()).strip()==b'tsc'
  contexts.append(dict(boot=label,image_sha256=IMAGE_SHA,cpus=4,memory_MiB=2048,pricing_clock=s['clock'],actual_clock_before='tsc',actual_clock_after='tsc',scope='same retained L1 image; inherited2048-subprogram cap unchanged'))
  attempt=json.loads(gzip.decompress((raw/(label+'-attempt.json.gz')).read_bytes()));assert attempt['controller_rc']==0
  rounds.append(dict(boot=label,host_guest_wall_ns=attempt['host_guest_wall_ns'],guest_round_ns=s['round_ns'],guest_qualification_ns=read(b/'qualification.csv.gz')[0]['elapsed_ns'],scope='qualification/round exclude host preparation and VM startup'))
  order=[0,2,0,1,0]if arm=='reverse'else[0,1,0,2,0]
  if route=='native':order=[0]*5
  samples=2 if arm=='counted'else 31;units=64 if arm=='counted'else 8192;warm=16 if arm=='counted'else 1024
  assert int(s['samples'])==samples and int(s['units'])==units and int(s['warm'])==warm
  cc=local['calls'];assert len(cc)==5*4*samples and all(r['route']==route and r['errors']=='0'and int(r['elapsed_ns'])>0 and int(r['units'])==units for r in cc)
  by={}
  for phase in range(5):
   for family in ['file','pipe']:
    for flags in ['0','524288']:
     rr=[r for r in cc if int(r['phase'])==phase and r['family']==family and r['flags']==flags];assert len(rr)==samples and {int(r['repeat'])for r in rr}==set(range(samples))and all(int(r['version'])==order[phase]for r in rr)
     values=[int(r['elapsed_ns'])/units for r in rr];by[phase,family,flags]=values
     summary.append(dict(boot=label,route=route,phase=phase,version=order[phase],family=family,flags=flags,windows=samples,units_per_window=units,median_ns=statistics.median(values),p95_window_mean_ns=sorted(values)[math.ceil(.95*samples)-1],min_ns=min(values),max_ns=max(values),scope='full dup3 syscall plus identical user-loop checks; counted is not priced'))
  assert all(r['pass']=='1'and r['result']==r['expected']for r in local['checks'])and len(local['checks'])==95
  assert len(local['requests'])==6 and all(r['result']=='0'for r in local['requests'])
  assert all(int(r['from'])==(order[int(r['phase'])-1]if 0<int(r['phase'])<5 else 0)and int(r['to'])==(order[int(r['phase'])]if int(r['phase'])<5 else 0)for r in local['requests'])
  if arm in ['forward','reverse']:
   for phase in [1,3]:
    for family in ['file','pipe']:
     for flags in ['0','524288']:
      actual=by[phase,family,flags];baseline=[min(a,b)for a,b in zip(by[phase-1,family,flags],by[phase+1,family,flags])]
      contrasts.append(dict(boot=label,route=route,version=order[phase],family=family,flags=flags,compiled_median_ns=statistics.median(actual),native_neighbor_median_ns=statistics.median(baseline),ratio=statistics.median(actual)/statistics.median(baseline),delta_ns=statistics.median(actual)-statistics.median(baseline),paired_median_ratio=statistics.median(a/b for a,b in zip(actual,baseline)),scope='same source object; whole syscall+loop; not isolated binding/task-dispatch cost'))
  if route=='native':
   assert not local['released']and not local['admission']and not local['entry-bytes']and not list(b.glob('*.verifier.gz'))
   for phase in [1,3]:
    for family in ['file','pipe']:
     for flags in ['0','524288']:
      actual=by[phase,family,flags];baseline=[min(a,b)for a,b in zip(by[phase-1,family,flags],by[phase+1,family,flags])]
      shams.append(dict(phase=phase,family=family,flags=flags,labelled_median_ns=statistics.median(actual),native_neighbors_median_ns=statistics.median(baseline),ratio=statistics.median(actual)/statistics.median(baseline),scope='all native; phase labels only; no component effect'))
   continue
  assert len(local['released'])==2 and len({r['program_id']for r in local['released']})==2 and all(r['live']=='0'for r in local['released'])and s['root_instances']=='2'
  prefixes=['v0-f0','v1-f0']if route=='task'else['original','copy']
  for version,prefix in enumerate(prefixes,1):
   attempt=read(b/(prefix+'.load-attempts.csv.gz'));assert attempt[-1]['load_rc']=='0'and int(attempt[-1]['program_fd'])>=0
   log=gzip.decompress((b/(prefix+'.verifier.gz')).read_bytes()).decode();m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and m[2]=='1000000'
   exports=read(b/(prefix+'.exports.csv.gz'));assert any(r['function']=='__x64_sys_dup3'for r in exports)
   for r in exports:
    loads.append(dict(boot=label,route=route,version=version,function=r['function'],compiled=1,own_body_admitted=1,complete_load_admitted=1,processed_insns=m[1],limit=m[2],scope='successful full real-body load; native ksys_dup3/KOperation boundaries retained; all-eBPF closure unmeasured'))
    if r['function']=='__x64_sys_dup3':code.append(dict(boot=label,route=route,version=version,**r))
  if route=='direct':
   jj=local['journal'];assert jj[0]['step']=='invalid-cold-open'and int(jj[0]['result'])<0 and jj[0]['descriptor']=='-1'
   assert all(r['transport_rc']=='0'and r['result']=='0'for r in jj[1:])and jj[-1]['step']=='release'and jj[-1]['descriptor']=='-1'
   words=local['entry-bytes'];assert len(words)==13 and words[-1]['phase']=='restored'and all(r['matched']=='1'and r['function']=='__x64_sys_dup3'for r in words)
   assert len({(r['word0'],r['word1'])for r in words if r['version']=='0'})==1
   for r in words:
    if r['version']=='0':assert r['target']=='0';continue
    word=int(r['word0']);assert word&255==0xe9;relative=(word>>8)&0xffffffff;relative=relative-(1<<32)if relative&(1<<31)else relative;assert(int(r['trace_address'])+5+relative)&((1<<64)-1)==int(r['target'])
    assert any(x['function']==r['function']and x['address']==r['target']for x in read(b/(r['dump_prefix']+'.exports.csv.gz')))
  else:
   assert not local['entry-bytes']and not local['journal']and len(local['admission'])==2
   assert all(r['load_rc']=='0'and r['function']=='__x64_sys_dup3'and all(int(r[k])>0 for k in ['compiled_id','native_id','target'])for r in local['admission'])
   assert {r['slot']for r in local['admission']}=={'0','16'}
  if arm=='counted':
   observed=local['window-counts'];assert len(observed)==len(cc)
   for r in observed:
    v=int(r['version']);assert v==order[int(r['phase'])]and int(r['units'])==units
    assert int(r['original_calls'])==(units if v==1 else 0)and int(r['copy_calls'])==(units if v==2 else 0)
   bounds.append(dict(route=route,counted_windows=len(observed),calls_per_active_window=units,original_timed_calls=sum(int(r['original_calls'])for r in observed),copy_timed_calls=sum(int(r['copy_calls'])for r in observed),inactive_and_native_timed_calls=0,scope='exact counts inside loop-only snapshot boundaries; snapshots outside timers'))
   if route=='direct':assert len(local['sample-attachments'])==2 and all(r['rc']=='0'for r in local['sample-attachments'])and all(r['recursion_misses']=='0'for r in local['sample-misses'])
  else:assert not local['window-counts']and not local['sample-attachments']
 for n,rr in tables.items():write(out,n,rr)
 for n,rr in [('window-summary',summary),('comparisons',contrasts),('native-shams',shams),('contexts',contexts),('round-costs',rounds),('per-subprogram',loads),('root-code',code),('timed-engagement',bounds)]:write(out,n,rr)
 switches=[]
 for route in ['direct','task']:
  for kind,predicate in [('activate',lambda r:int(r['from'])==0 and int(r['to'])>0),('restore',lambda r:int(r['from'])>0 and int(r['to'])==0),('sham',lambda r:r['from']==r['to'])]:
   rr=[r for r in tables['requests']if r['boot'].startswith(route+'-')and r['boot'].endswith(('forward','reverse'))and predicate(r)]
   if rr:
    v=[int(r['elapsed_ns'])for r in rr];switches.append(dict(route=route,kind=kind,requests=len(rr),median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope=rr[0]['scope']+'; not an isolated kernel pause bound'))
 write(out,'switch-costs',switches)
 meta=[]
 for p in sorted(raw.glob('*.json.gz')):
  try:q=json.loads(gzip.decompress(p.read_bytes()).split(b'\n',1)[0])
  except Exception:continue
  if 'argv'in q and 'wall_ns'in q:meta.append(dict(stage=p.name,rc=q['rc'],wall_ns=q['wall_ns'],scope='host preparation; target source/object reused unchanged'))
 write(out,'host-preparation',meta)
 diagnostics=direct_diagnostic(raw,out)
 result=dict(successful_primary_KVM_boots=len(tables['runs']),completed_KVM_boots=len(tables['runs'])+diagnostics,failed_retirement_diagnostics=diagnostics,priced_guests=sum(r['arm']in ['native','forward','reverse']for r in tables['runs']),timed_syscalls=sum(int(r['units'])for r in tables['calls']),timed_counted_compiled_calls=sum(r['original_timed_calls']+r['copy_timed_calls']for r in bounds),functional_checks=len(tables['checks']),root_instances=sum(int(r['root_instances'])for r in tables['runs']),new_linked_names=0,source_compilations=0,source_emissions=0,isolated_binding_cost='unmeasured',application_benefit='not measured')
 write(out,'result-summary',[dict(metric=k,value=v)for k,v in result.items()]);print(json.dumps(result),flush=True);return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,default=HERE);p.add_argument('--partial',action='store_true');a=p.parse_args();report(a.raw,a.out,a.partial)
