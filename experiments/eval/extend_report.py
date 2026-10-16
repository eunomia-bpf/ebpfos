#!/usr/bin/env python3
"""Read the second evaluation's real entry counts and independent guest pairs."""
import argparse,csv,gzip,json,math,statistics
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
def text(path):return gzip.decompress(path.read_bytes()).decode()
def rows(path):return list(csv.DictReader(text(path).splitlines()))
def write(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
 assert path.stat().st_size<=1000000,path
def quantile(xs,p):return sorted(xs)[max(0,math.ceil(len(xs)*p)-1)]if xs else''
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();raw=a.raw;out=a.out
 manifest=json.loads(text(raw/'counts/host-manifest.json.gz'));modules={r['function']:r['module']for r in manifest}
 coverage={name:dict(module=module,function=name,native_attach_rc='',first_attach_rc='',second_attach_rc='',native_fixed_calls=0,first_fixed_calls=0,second_fixed_calls=0,native_concurrent_calls=0,compiled_concurrent_calls=0)for name,module in modules.items()}
 phases=[];checks=[];requests=[];work=[];copies=[];callcost=[];sampling=[];case_outputs=defaultdict(list);summaries=[];code=[];disruption=[];identity=[];loads=[]
 locations=[(raw/'counts','counts')]+[(p,p.name)for p in sorted((raw/'repeated').glob('repeat-*'))]
 locations += [(p,'copy-control-'+p.name.removeprefix('repeat-'))for p in sorted((raw/'copy-control').glob('repeat-*'))]
 if(raw/'observed').exists():locations.append((raw/'observed','observed'))
 if(raw/'reservoir').exists():locations.append((raw/'reservoir','reservoir'))
 for directory,label in locations:
  for arm_root in sorted(p for p in directory.iterdir()if p.is_dir()):
   arm=arm_root.name
   if not(arm_root/'summary.json.gz').exists():continue
   s=json.loads(text(arm_root/'summary.json.gz'));assert s['errors']==0,(label,arm,s);assert int(text(arm_root/'controller.rc.gz'))==0
   assert s['functions']==len(manifest)
   for phase in ['before','after']:assert text(arm_root/('clock-'+phase+'.gz')).strip()=='tsc'
   summaries.append(dict(group=label,arm=arm,functions=s['functions'],native=s['native'],errors=s['errors']))
   command=json.loads(text(directory/(arm+'-command.json.gz')))
   identity.append(dict(group=label,arm=arm,image_sha256=command['image_sha256'],guest_version=text(arm_root/'version.gz').strip(),clock='tsc',vcpus=4,memory_mib=2048))
   for r in rows(arm_root/'checks.csv.gz'):
    assert r['passed']=='1',(label,arm,r)
    if not r['check'].startswith(('observer-','read-native')):checks.append(dict(group=label,arm=arm,**r))
   patches=rows(arm_root/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in patches)
   checks.append(dict(group=label,arm=arm,check='entry-byte-matches',result=len(patches),expected=len(patches),passed=1))
   request_rows=rows(arm_root/'switch.csv.gz')
   for r in request_rows:requests.append(dict(group=label,arm=arm,**r))
   windows=[(int(r['begin_ns']),int(r['end_ns']))for r in request_rows if r['step'].startswith('loaded-switch-')];hb=defaultdict(list)
   for r in rows(arm_root/'heartbeat.csv.gz'):
    end=int(r['actual_ns']);begin=end-int(r['gap_ns']);overlap=any(begin<hi and end>=lo for lo,hi in windows)
    hb['overlaps-switch'if overlap else'outside-switch'].append(int(r['gap_ns']))
   for kind,xs in hb.items():disruption.append(dict(group=label,arm=arm,window=kind,samples=len(xs),gap_median_ns=statistics.median(xs),gap_p99_ns=quantile(xs,.99),gap_max_ns=max(xs)))
   for r in rows(arm_root/'loads.csv.gz'):
    if r['function']=='cputime_adjust':
     assert r['rc']=='0';loads.append(dict(group=label,arm=arm,**r))
   fault=arm_root/'faulty-replacement.verifier.gz'
   if fault.exists():
    assert "invalid mem access 'scalar'"in text(fault)
    checks.append(dict(group=label,arm=arm,check='faulty-replacement-raw-scalar-rejection',result=1,expected=1,passed=1))
   grouped=defaultdict(list)
   for r in rows(arm_root/'workloads.csv.gz'):
    assert r['rc']=='0';grouped[r['version'],r['workload']].append(int(r['duration_ns']))
    case_outputs[r['workload']].append(text(arm_root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
   for (version,job),xs in grouped.items():work.append(dict(group=label,arm=arm,version=version,workload=job,samples=len(xs),median_ns=statistics.median(xs),minimum_ns=min(xs),maximum_ns=max(xs)))
   for r in rows(arm_root/'observer-misses.csv.gz'):
    checks.append(dict(group=label,arm=arm,check='observer-recursion-misses-'+r['program_id'],result=r['recursion_misses'],expected='reported',passed=''))
   if label=='counts':
    native=arm.startswith('native')
    for r in rows(arm_root/'count-attachments.csv.gz'):
     which='native'if native else'first'if r['version']=='1'else'second';coverage[r['function']][which+'_attach_rc']=r['rc']
    counted=defaultdict(list)
    for r in rows(arm_root/'hits.csv.gz'):
     calls=int(r['entries']);counted[r['version'],r['phase']].append(r)
     which='native'if native else'first'if r['version']=='1'else'second'
     if r['phase']=='2':coverage[r['function']][which+'_fixed_calls']+=calls
     if r['phase']=='1':coverage[r['function']]['native_concurrent_calls'if native else'compiled_concurrent_calls']+=calls
    for (version,phase),rs in counted.items():
     functions={r['function']for r in rs if int(r['entries'])}
     phases.append(dict(arm=arm,version=version,phase=phase,observed_entries=len(functions),observed_scheduler_entries=sum(modules[n]=='kernel/sched'for n in functions),calls=sum(int(r['entries'])for r in rs)))
   if label in ['observed','reservoir']:
    groups=defaultdict(list)
    for r in rows(arm_root/'spans.csv.gz'):
     if r['ns']:groups[r['function'],r['version']].append(int(r['ns']))
     if r['sample']in['0','']:sampling.append(dict(group=label,arm=arm,**{k:r[k]for k in ['function','version','cpu','entries','total','omitted','unpaired','migrated','switched','entry_lost']}))
    for (name,version),xs in groups.items():callcost.append(dict(group=label,arm=arm,function=name,version=version,samples=len(xs),median_ns=statistics.median(xs),p99_ns=quantile(xs,.99),max_ns=max(xs)))
   if not arm.startswith('native'):
    for version,kind in [(1,'first'),(2,'second')]:
     r=next(r for r in rows(arm_root/('cputime_adjust-'+kind+'.exports.csv.gz'))if r['function']=='cputime_adjust')
     code.append(dict(group=label,arm=arm,function='cputime_adjust',version=version,jit_bytes=r['jit_bytes'],btf_id=r['btf_id']))
 for job,bodies in case_outputs.items():
  assert len(set(bodies))==1,(job,'fixed outputs differ')
  checks.append(dict(group='all',arm='all',check='same-output-'+job,result=len(bodies),expected=len(bodies),passed=1))
 for group in sorted({r['group']for r in work}):
  for job in sorted({r['workload']for r in work}):
   rs=[r for r in work if r['group']==group and r['workload']==job];native=next((r for r in rs if r['arm'].startswith('native')),None)
   if not native:continue
   for r in rs:
    if r['arm'].startswith('native'):continue
    copies.append(dict(group=group,workload=job,version=r['version'],native_median_ns=native['median_ns'],compiled_median_ns=r['median_ns'],compiled_over_native=r['median_ns']/native['median_ns']))
 # Keep per-guest contrasts; do not silently pool independent boots or instruments.
 benefit=[]
 for group in sorted({r['group']for r in work}):
  for job in sorted({r['workload']for r in work}):
   rs=[r for r in work if r['group']==group and r['workload']==job and r['arm'].startswith('compiled')];by={r['version']:r for r in rs}
   if set(by)!={'1','2'}:continue
   old,new=by['1']['median_ns'],by['2']['median_ns'];benefit.append(dict(group=group,workload=job,old_median_ns=old,new_median_ns=new,new_over_old=new/old,saving_percent=(1-new/old)*100))
 write(out/'coverage/all-entries.csv',sorted(coverage.values(),key=lambda r:r['function']));write(out/'coverage/phases.csv',phases)
 write(out/'overhead/repeated-workloads.csv',work);write(out/'overhead/guest-ratios.csv',copies)
 if callcost:write(out/'overhead/accounting-per-call.csv',callcost);write(out/'overhead/accounting-sampling.csv',sampling)
 write(out/'switching/repeated-requests.csv',requests);write(out/'switching/repeated-disruption.csv',disruption);write(out/'safety/real-replacement-checks.csv',checks)
 write(out/'coverage/followup-identity.csv',identity);write(out/'usefulness/accounting-loads.csv',loads)
 write(out/'usefulness/accounting-benefit.csv',benefit);write(out/'usefulness/accounting-code.csv',code)
 fixed=[r for r in coverage.values()if r['first_fixed_calls']or r['second_fixed_calls']]
 print(json.dumps(dict(guests=len(summaries),installed=len(coverage),fixed_observed=len(fixed),fixed_scheduler_observed=sum(r['module']=='kernel/sched'for r in fixed),workload_samples=sum(r['samples']for r in work),checks=len(checks))),flush=True)
if __name__=='__main__':main()
