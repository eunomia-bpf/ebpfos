#!/usr/bin/env python3
"""Price matched jobs; exit-to-wait intervals are not returning-call latency."""
from pathlib import Path
import argparse,csv,gzip,io,json,math,re,statistics
HERE=Path(__file__).resolve().parent
FAMILIES={0:'raw_exit',1:'raw_exit_group',2:'BusyBox_sha256sum'}
def rows(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(out,name,a,columns=None):
 p=out/(name+'.csv');p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w')as f:w=csv.DictWriter(f,columns or list(a[0]),lineterminator='\n');w.writeheader();w.writerows(a)
 assert p.stat().st_size<=1000000,p

def parts(out,name,a):
 chunk=[];size=0;index=1
 for r in a:
  estimate=sum(len(str(x))for x in r.values())+len(r)+4
  if size+estimate>850000 and chunk:write(out,f'{name}-{index:02d}',chunk);chunk=[];size=0;index+=1
  chunk.append(r);size+=estimate
 if chunk:write(out,f'{name}-{index:02d}',chunk)

def report(raw,out,partial=False):
 out.mkdir(parents=True,exist_ok=True);inputs=list(csv.DictReader((HERE/'inputs.csv').open()));image=next(r['sha256']for r in inputs if r['role']=='borrowed_kernel')
 failed=raw/'kvm/helper-counted'
 if failed.exists():
  rc=int(gzip.decompress((failed/'controller.rc.gz').read_bytes()));assert rc==30 and not rows(failed/'jobs.csv.gz')and not(failed/'admission.csv.gz').exists()
  write(out,'initial-stop',[dict(boot='helper-counted',controller_rc=rc,operation='socketpair',errno='not recorded',root_loads=0,checked_jobs=0,priced=False,basis='explicit controller rc30 before bootstrap; cause unclassified')])
 tables={n:[]for n in ['runs','batches','jobs','requests','calls','released','admission','view-refusals','contexts','round-costs','per-subprogram']};summary=[];completion=[];comparisons=[];shams=[];engagement=[]
 for boot in ['helper-counted-retry','native','forward','reverse','helper-forward','helper-reverse']:
  arm=boot.removeprefix('helper-').removesuffix('-retry')
  b=raw/'kvm'/boot
  if partial and not(b/'controller.rc.gz').exists():continue
  assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0,arm
  s=rows(b/'summary.csv.gz')[0];assert s['arm']==arm and s['errors']=='0'and s['cpu']=='0'and s['timing_source']=='CLOCK_MONOTONIC_RAW'and s['clock_before']==s['clock_after']=='tsc';tables['runs'].append(dict(boot=boot,**s))
  command=json.loads(gzip.decompress((raw/'kvm'/(boot+'-command.json.gz')).read_bytes()));argv=command['argv'];assert '-enable-kvm'in argv and argv[argv.index('-smp')+1]=='4'and argv[argv.index('-m')+1]=='2048'and command['image_sha256']==image
  tables['contexts'].append(dict(boot=boot,image_sha256=image,cpus=4,memory_MiB=2048,clock=s['timing_source'],clock_before=s['clock_before'],clock_after=s['clock_after'],cpu=0,instruction_budget=1000000,inherited_subprogram_cap=2048,upstream_subprogram_cap=256))
  local={}
  for n in ['batches','jobs','requests','calls','released','admission','view-refusals']:
   p=b/(n+'.csv.gz');local[n]=rows(p)if p.exists()else[];tables[n].extend(dict(boot=boot,**r)for r in local[n])
  native=arm=='native';counted=arm=='counted';samples=2 if counted else 13;order=[0]*5 if native else[0,2,0,1,0]if arm=='reverse'else[0,1,0,2,0]
  assert int(s['samples'])==samples and int(s['counted'])==counted and int(s['reverse'])==(arm=='reverse')
  batch=local['batches'];jobs=local['jobs'];assert len(batch)==5*3*samples and all(r['errors']=='0'and r['cpu']=='0'and int(r['elapsed_ns'])>0 for r in batch);assert all(r['pass']=='1'and r['status']==r['expected']for r in jobs)
  by={}
  for phase in range(5):
   for family in range(3):
    units=(2 if family==2 else 4)if counted else(8 if family==2 else 32)
    rr=sorted([r for r in batch if int(r['phase'])==phase and int(r['family'])==family],key=lambda r:int(r['repeat']));assert len(rr)==samples and {int(r['repeat'])for r in rr}==set(range(samples))and all(int(r['version'])==order[phase]and int(r['units'])==units for r in rr)
    jj=[r for r in jobs if int(r['phase'])==phase and int(r['family'])==family];assert len(jj)==samples*units and {(int(r['repeat']),int(r['job']))for r in jj}=={(a,c)for a in range(samples)for c in range(units)}and all(int(r['version'])==order[phase]for r in jj)
    assert all(int(r['expected'])==(0 if family==2 else 37)and(int(r['exit_to_wait_ns'])==0 if family==2 else int(r['exit_to_wait_ns'])>0)for r in jj)
    values=[int(r['elapsed_ns'])/units for r in rr];by[phase,family]=values
    summary.append(dict(boot=boot,phase=phase,version=order[phase],family=FAMILIES[family],samples=samples,units_per_sample=units,median_job_ns=statistics.median(values),p95_window_mean_ns=sorted(values)[math.ceil(.95*samples)-1],min_ns=min(values),max_ns=max(values),priced=not counted,scope='fork/wait or fork/exec/hash/wait whole jobs; not isolated syscall or binding'))
    if family<2:
     v=[int(r['exit_to_wait_ns'])for r in jj];completion.append(dict(boot=boot,phase=phase,version=order[phase],family=FAMILIES[family],jobs=len(v),median_ns=statistics.median(v),p95_ns=sorted(v)[math.ceil(.95*len(v))-1],scope='child CLOCK_MONOTONIC_RAW before exit to parent after wait; includes wakeup/reaping; not ordinary-call duration'))
  assert len(local['requests'])==6 and all(r['result']=='0'for r in local['requests'])
  for i,r in enumerate(local['requests']):assert int(r['phase'])==i and int(r['from'])==(order[i-1]if 0<i<5 else 0)and int(r['to'])==(order[i]if i<5 else 0)
  attempt=json.loads(gzip.decompress((raw/(boot+'-attempt.json.gz')).read_bytes()));assert attempt['controller_rc']==0
  tables['round-costs'].append(dict(boot=boot,host_guest_wall_ns=attempt['host_guest_wall_ns'],guest_round_ns=s['round_ns'],guest_qualification_ns=rows(b/'qualification.csv.gz')[0]['elapsed_ns'],scope='guest load/round and host launch walls separate; host build excluded'))
  if not counted:
   for phase in [1,3]:
    for family in range(3):
     v=by[phase,family];baseline=[min(a,c)for a,c in zip(by[phase-1,family],by[phase+1,family])];r=dict(boot=boot,phase=phase,version=order[phase],family=FAMILIES[family],compiled_or_labelled_median_ns=statistics.median(v),faster_native_neighbor_median_ns=statistics.median(baseline),ratio=statistics.median(v)/statistics.median(baseline),delta_ns=statistics.median(v)-statistics.median(baseline),paired_median_ratio=statistics.median(a/c for a,c in zip(v,baseline)),scope='whole matched job against faster native neighbors; not isolated binding')
     (shams if native else comparisons).append(r)
  if boot.startswith('helper-'):
   assert rows(b/'helper-release.csv.gz')==[dict(exited='1',status='0')]
  if native:
   assert not local['admission']and not local['released']and not local['calls']and not list(b.glob('*.verifier.gz'))
   continue
  admission=local['admission'];assert len(admission)==4 and all(r['load_rc']=='0'and int(r['target'])>0 for r in admission)
  assert {(int(r['version']),r['function'],int(r['slot']))for r in admission}=={(v,n,v*32+f)for v in range(2)for f,n in enumerate(['__x64_sys_exit','__x64_sys_exit_group'])}
  assert len(local['view-refusals'])==2 and all(r['result']=='-91'for r in local['view-refusals'])
  assert len(local['released'])==4 and all(r['live']=='0'for r in local['released'])
  for v in range(2):
   for f,name in enumerate(['__x64_sys_exit','__x64_sys_exit_group']):
    prefix=f'v{v}-f{f}';text=gzip.decompress((b/(prefix+'.verifier.gz')).read_bytes()).decode();m=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert m and m[2]=='1000000'
    exports=rows(b/(prefix+'.exports.csv.gz'));assert any(r['function']==name for r in exports)
    tables['per-subprogram'].append(dict(boot=boot,version=v,function=name,compiled=1,own_body_admitted=1,complete_load_admitted=1,processed_insns=m[1],limit=m[2],basis='successful actual root/helper load',all_eBPF_closure='unestablished'))
  if counted:
   cc=local['calls'];assert len(cc)==4 and {(int(r['version']),r['function'],int(r['calls']))for r in cc}=={(v,n,10 if n=='__x64_sys_exit'else 16)for v in range(2)for n in ['__x64_sys_exit','__x64_sys_exit_group']}
   engagement.append(dict(boot=boot,versions=2,raw_exit_calls_per_version=10,exit_group_calls_per_version=16,compiled_calls=52,measured_jobs=len(jobs),total_jobs_including_warmup=len(jobs)+30,scope='separate counted preflight; includes warmups; priced guests have no observer'))
  else:assert not local['calls']and not any('observer' in p.name for p in b.glob('*.verifier.gz'))
 for n,a in tables.items():
  if n=='jobs':parts(out,n,a)
  elif a:write(out,n,a)
 for n,a in [('window-summary',summary),('exit-completion',completion),('comparisons',comparisons),('native-shams',shams),('engagement',engagement)]:
  if a:write(out,n,a)
 switches=[]
 for transport,boots in [('in_requester',['forward','reverse']),('exec_helper',['helper-forward','helper-reverse'])]:
  for label,predicate in [('activate',lambda r:int(r['from'])==0 and int(r['to'])>0),('restore',lambda r:int(r['from'])>0 and int(r['to'])==0),('sham',lambda r:r['from']==r['to'])]:
   values=[int(r['elapsed_ns'])for r in tables['requests']if r['boot']in boots and predicate(r)]
   if values:switches.append(dict(transport=transport,kind=label,requests=len(values),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope='self task-view select API wall; not isolated kernel pause'))
 if switches:write(out,'switch-costs',switches)
 floors=[]
 for boot in ['forward','reverse','helper-forward','helper-reverse']:
  for family in FAMILIES.values():
   native_only=[float(r['elapsed_ns'])/int(r['units'])for r in tables['batches']if r['boot']=='native'and FAMILIES[int(r['family'])]==family]
   inactive=[float(r['elapsed_ns'])/int(r['units'])for r in tables['batches']if r['boot']==boot and r['version']=='0'and FAMILIES[int(r['family'])]==family]
   active=[float(r['elapsed_ns'])/int(r['units'])for r in tables['batches']if r['boot']==boot and r['version']!='0'and FAMILIES[int(r['family'])]==family]
   if native_only and inactive and active:
    baseline=statistics.median(native_only);idle=statistics.median(inactive);selected=statistics.median(active)
    floors.append(dict(boot=boot,family=family,native_only_guest_median_ns=baseline,loaded_native_median_ns=idle,active_median_ns=selected,loaded_native_over_native_only=idle/baseline,active_over_native_only=selected/baseline,scope='different guest histories and loader residency; descriptive full-job comparison, not causal binding overhead'))
 if floors:write(out,'native-floors',floors)
 routes=[]
 for order in ['forward','reverse']:
  for family in FAMILIES.values():
   a=next((r for r in floors if r['boot']==order and r['family']==family),None);b=next((r for r in floors if r['boot']=='helper-'+order and r['family']==family),None)
   if a and b:routes.append(dict(order=order,family=family,in_requester_native_ns=a['loaded_native_median_ns'],helper_native_ns=b['loaded_native_median_ns'],native_ratio=b['loaded_native_median_ns']/a['loaded_native_median_ns'],in_requester_active_ns=a['active_median_ns'],helper_active_ns=b['active_median_ns'],active_ratio=b['active_median_ns']/a['active_median_ns'],scope='matched fixed workloads across independent guests; history and host variation remain; not isolated binding'))
 if routes:write(out,'route-comparison',routes)

 resources=[]
 for boot in ['helper-counted-retry','native','forward','reverse','helper-forward','helper-reverse']:
  b=raw/'kvm'/boot
  if not(b/'parent-status.txt.gz').exists():continue
  text=gzip.decompress((b/'parent-status.txt.gz').read_bytes()).decode()
  metrics={m[1]:(int(m[2]),m[3]or'count')for m in re.finditer(r'^(VmSize|VmRSS|VmData|VmPTE|Threads|FDSize):\s+(\d+)\s*(kB)?',text,re.M)}
  assert len(metrics)==6
  resources.extend(dict(boot=boot,metric=k,value=v[0],unit=v[1],scope='after setup and before payload or warmup; requester process only')for k,v in metrics.items())
 if resources:write(out,'resource-controls',resources)
 builds=[]
 for name,label in [('failed-socket-controller-build.json.gz','initial socket controller'),('controller-build.json.gz','pidfd controller')]:
  c=json.loads(gzip.decompress((raw/name).read_bytes()));builds.append(dict(stage=label,rc=c['rc'],wall_ns=c['wall_ns'],target_source_compilations=0,object_emissions=0))
 write(out,'host-preparation',builds)
 result=dict(successful_primary_KVM_boots=len(tables['runs']),new_linked_names=0,new_witnessed_names=0,recorded_jobs=len(tables['jobs']),total_jobs_including_warmup=len(tables['jobs'])+30*len(tables['runs']),actual_root_loads=len(tables['per-subprogram']),matched_contrasts=len(comparisons),all_eBPF_closure='unestablished')
 write(out,'result-summary',[dict(metric=k,value=v)for k,v in result.items()]);return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);p.add_argument('--partial',action='store_true');a=p.parse_args();print(json.dumps(report(a.raw,a.out,a.partial)))
