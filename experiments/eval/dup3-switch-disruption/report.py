#!/usr/bin/env python3
"""Observed peer intervals are measurements, never an isolated CPU-pause bound."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,statistics
HERE=Path(__file__).resolve().parent
IMAGE='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
def read(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def table(out,name,rows):
 assert rows,name
 with(out/(name+'.csv')).open('w')as f:
  fields=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(out/(name+'.csv')).stat().st_size<=1000000,name

def simultaneous(streams):
 # Keep every sample boundary: merging touching gaps would erase real progress.
 cursor=[0]*len(streams);result=[]
 while all(cursor[i]<len(stream)for i,stream in enumerate(streams)):
  current=[stream[cursor[i]]for i,stream in enumerate(streams)]
  begin=max(a for a,z in current);end=min(z for a,z in current)
  if begin<end:result.append((begin,end))
  for i,(a,z)in enumerate(current):
   if z==end:cursor[i]+=1
 return result

def report(raw,out,partial=False):
 out.mkdir(parents=True,exist_ok=True)
 tables={n:[]for n in ['runs','contexts','round-costs','calls','checks','requests','entry-bytes','journal','retained','peers','peer-histogram','event-peers','simultaneous-events','engagement','admission','largest-gaps']}
 plans=[('direct','counted'),('native','native'),('direct','forward'),('direct','reverse')]
 for route,arm in plans:
  label=route+'-'+arm;b=raw/'kvm'/label
  if partial and not(b/'controller.rc.gz').exists():continue
  assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0,label
  s=read(b/'summary.csv.gz')[0];assert s['errors']=='0'and s['route']==route and s['arm']==arm and s['clock']=='CLOCK_MONOTONIC_RAW'
  counted=arm=='counted';phases=5 if counted else 20;units=64 if counted else 8192;repeats=2 if counted else 31
  assert int(s['counted'])==counted and int(s['samples'])==repeats and int(s['units'])==units
  tables['runs'].append(dict(boot=label,**s))
  cmd=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()));args=cmd['argv']
  assert cmd['image_sha256']==IMAGE and '-enable-kvm'in args and args[args.index('-smp')+1]=='4'and args[args.index('-m')+1]=='2048'
  for moment in ['clock-before','clock-after']:assert gzip.decompress((b/(moment+'.gz')).read_bytes()).strip()==b'tsc'
  tables['contexts'].append(dict(boot=label,image_sha256=IMAGE,CPUs=4,memory_MiB=2048,controller_CPU=0,peer_CPUs='1;2;3',sample_clock='CLOCK_MONOTONIC_RAW',actual_clock_before='tsc',actual_clock_after='tsc',record_threshold_ns=2000,slot_width_ns=500000000,subprogram_cap=2048,upstream_subprogram_cap=256,instruction_limit=1000000,upstream_stock=False))
  attempt=json.loads(gzip.decompress((raw/(label+'-attempt.json.gz')).read_bytes()));assert attempt['controller_rc']==0
  tables['round-costs'].append(dict(boot=label,host_guest_wall_ns=attempt['host_guest_wall_ns'],guest_round_ns=s['round_ns'],guest_qualification_ns=read(b/'qualification.csv.gz')[0]['elapsed_ns']))
  order=([0,2,0,1,0]if arm=='reverse'else[0,1,0,2,0])
  if route=='native':order=[0]*5
  calls=read(b/'calls.csv.gz');assert len(calls)==phases*4*repeats
  assert len({(r['phase'],r['family'],r['flags'],r['repeat'])for r in calls})==len(calls)
  for r in calls:
   assert r['family']in ['file','pipe']and r['flags']in ['0','524288']and r['errors']=='0'
   assert 0<=int(r['phase'])<phases and int(r['version'])==order[int(r['phase'])%5]
   assert int(r['units'])==units and int(r['elapsed_ns'])>0 and 0<=int(r['repeat'])<repeats
  checks=read(b/'checks.csv.gz');assert len(checks)==phases*19 and all(r['pass']=='1'and r['result']==r['expected']for r in checks)
  requests=read(b/'requests.csv.gz');assert len(requests)==phases+1
  for phase,r in enumerate(requests):
   assert int(r['phase'])==phase and r['result']=='0'
   desired=order[phase%5]if phase<phases else 0;previous=order[(phase-1)%5]if phase else 0
   assert int(r['from'])==previous and int(r['to'])==desired
   begin,end,slot0,slot1=map(int,[r['begin_ns'],r['end_ns'],r['slot_begin_ns'],r['slot_end_ns']])
   assert end-begin==int(r['elapsed_ns'])and begin>=slot0+100000000 and slot1-slot0==500000000
   r['kind']='sham'if desired==previous else'activate'if desired else'restore'
   r['slot_overrun_ns']=max(0,end-slot1)
  for name,data in [('calls',calls),('checks',checks),('requests',requests)]:tables[name].extend(dict(boot=label,**r)for r in data)
  peer=read(b/'peers.csv.gz');hist=read(b/'peer-histogram.csv.gz');gaps=read(b/'peer-gaps.csv.gz')
  assert len(peer)==3 and {r['cpu']for r in peer}=={'1','2','3'}and len(hist)==192
  for p in peer:
   cpu=p['cpu'];start,end=int(p['begin_ns']),int(p['end_ns']);ops=int(p['operations']);gg=[r for r in gaps if r['cpu']==cpu];hh=[r for r in hist if r['cpu']==cpu]
   assert p['errors']=='0'and ops>0 and p['threshold_ns']=='2000'and len(gg)==int(p['retained_gaps'])
   assert {int(r['log2_lower_ns'])for r in hh}==set(range(64))and sum(int(r['count'])for r in hh)==ops
   last=start
   for g in gg:
    a,z=int(g['begin_ns']),int(g['end_ns']);assert last<=a<z<=end and z-a==int(g['interval_ns'])and z-a>=2000;last=z
   assert int(p['max_interval_ns'])==(max(int(g['interval_ns'])for g in gg)if gg else int(p['max_interval_ns']))
   if not gg:assert int(p['max_interval_ns'])<2000
   p['operations_per_second']=ops*1e9/(end-start)
   for r in requests:
    a,z=int(r['begin_ns']),int(r['end_ns']);a0,z0=int(r['slot_begin_ns']),int(r['slot_end_ns']);assert start<=a0 and z0<=end
    def project(left,right):
     overlapping=[g for g in gg if int(g['begin_ns'])<right and int(g['end_ns'])>left]
     clipped=[min(int(g['end_ns']),right)-max(int(g['begin_ns']),left)for g in overlapping]
     return len(overlapping),max((int(g['interval_ns'])for g in overlapping),default=0),sum(clipped)
    count,maximum,exposure=project(a,z);slotcount,slotmax,slotexposure=project(a0,z0)
    tables['event-peers'].append(dict(boot=label,priced=int(not counted),phase=r['phase'],kind=r['kind'],cpu=cpu,API_journal_wall_ns=z-a,API_overlapping_intervals_ge2us=count,max_API_overlapping_interval_ns=maximum,API_clipped_interval_exposure_ns=exposure,slot_width_ns=z0-a0,slot_intervals_ge2us=slotcount,max_slot_interval_ns=slotmax,slot_clipped_interval_exposure_ns=slotexposure,slot_overrun_ns=r['slot_overrun_ns'],scope='sample intervals include fstat/probe work and external interference; zero means none >=2us, not zero pause'))
   tables['largest-gaps'].extend(dict(boot=label,**g)for g in sorted(gg,key=lambda g:int(g['interval_ns']),reverse=True)[:20])
  tables['peers'].extend(dict(boot=label,**p)for p in peer);tables['peer-histogram'].extend(dict(boot=label,**r)for r in hist)
  common=simultaneous([[(int(g['begin_ns']),int(g['end_ns']))for g in gaps if g['cpu']==str(cpu)]for cpu in [1,2,3]])
  for r in requests:
   a,z=int(r['begin_ns']),int(r['end_ns']);a0,z0=int(r['slot_begin_ns']),int(r['slot_end_ns'])
   api=[min(y,z)-max(x,a)for x,y in common if x<z and y>a]
   slot=[min(y,z0)-max(x,a0)for x,y in common if x<z0 and y>a0]
   tables['simultaneous-events'].append(dict(boot=label,priced=int(not counted),phase=r['phase'],kind=r['kind'],API_wall_ns=z-a,
    API_common_intervals=len(api),API_max_common_interval_ns=max(api,default=0),API_total_common_interval_ns=sum(api),
    slot_common_intervals=len(slot),slot_max_common_interval_ns=max(slot,default=0),slot_total_common_interval_ns=sum(slot),
    scope='intersection of three retained >=2us peer sample intervals; every progress boundary kept; not isolated kernel pause'))
  if route=='native':
   assert s['root_instances']=='0'and not list(b.glob('*.verifier.gz'))
   continue
  words=read(b/'entry-bytes.csv.gz');journal=read(b/'journal.csv.gz');retained=read(b/'retained.csv.gz')
  assert len(words)==2*(phases+1)+1 and all(r['matched']=='1'for r in words)and words[-1]['phase']=='restored'
  assert len({(r['word0'],r['word1'])for r in words if r['version']=='0'})==1
  for r in words:
   if r['version']=='0':assert r['target']=='0';continue
   word=int(r['word0']);assert word&255==0xe9;offset=(word>>8)&0xffffffff
   if offset&(1<<31):offset-=1<<32
   assert(int(r['trace_address'])+5+offset)&((1<<64)-1)==int(r['target'])
   assert any(e['function']==r['function']and e['address']==r['target']for e in read(b/(r['dump_prefix']+'.exports.csv.gz')))
  assert journal[0]['step']=='invalid-cold-open'and int(journal[0]['result'])<0 and journal[0]['descriptor']=='-1'
  assert all(r['transport_rc']=='0'and r['result']=='0'for r in journal[1:])and journal[-1]['step']=='release'and journal[-1]['descriptor']=='-1'
  assert len(retained)==2 and len({r['program_id']for r in retained})==2 and all(r['live']=='1'for r in retained)
  for name,data in [('entry-bytes',words),('journal',journal),('retained',retained)]:tables[name].extend(dict(boot=label,**r)for r in data)
  for version in ['original','copy']:
   loads=read(b/(version+'.load-attempts.csv.gz'));assert loads[-1]['load_rc']=='0'
   exports=read(b/(version+'.exports.csv.gz'));assert any(r['function']=='__x64_sys_dup3'for r in exports)
   log=gzip.decompress((b/(version+'.verifier.gz')).read_bytes()).decode();assert re.search(r'processed \d+ insns \(limit 1000000\)',log)
   assert re.search(r"Func#\d+ \('__x64_sys_dup3'\) is safe for any args that match its prototype",log)
   tables['admission'].append(dict(boot=label,version=version,function='__x64_sys_dup3',compiled=True,own_body_admitted=True,complete_load_admitted=True,all_ebpf_closure='unmeasured',native_boundary='ksys_dup3',graph_retired=False))
  if counted:
   counts=read(b/'window-counts.csv.gz');assert len(counts)==len(calls)
   for r in counts:
    v=int(r['version']);assert v==order[int(r['phase'])%5]and int(r['units'])==units
    assert int(r['original_calls'])==(units if v==1 else 0)and int(r['copy_calls'])==(units if v==2 else 0)
   tables['engagement'].append(dict(boot=label,original=sum(int(r['original_calls'])for r in counts),copy=sum(int(r['copy_calls'])for r in counts),native_and_inactive=0,counted_windows=len(counts),timings_priced=False))
  else:assert not read(b/'window-counts.csv.gz')
 for name,rows in tables.items():
  if rows:table(out,name,rows)
 grouped=[]
 for boot in [r['boot']for r in tables['runs']if r['arm']!='counted']:
  for kind in ['activate','restore','sham']:
   rows=[r for r in tables['event-peers']if r['boot']==boot and r['kind']==kind]
   if rows:grouped.append(dict(boot=boot,kind=kind,events=len(rows)//3,API_wall_median_ns=statistics.median(r['API_journal_wall_ns']for r in rows),median_peer_max_API_interval_ns=statistics.median(r['max_API_overlapping_interval_ns']for r in rows),largest_peer_API_interval_ns=max(r['max_API_overlapping_interval_ns']for r in rows),median_peer_max_slot_interval_ns=statistics.median(r['max_slot_interval_ns']for r in rows),largest_peer_slot_interval_ns=max(r['max_slot_interval_ns']for r in rows),slot_overruns=sum(r['slot_overrun_ns']>0 for r in rows)//3,scope='observed sample intervals; no causal kernel-pause bound'))
 if grouped:table(out,'event-summary',grouped)
 result=dict(completed_KVM_boots=len(tables['runs']),functional_checks=len(tables['checks']),peer_operations=sum(int(r['operations'])for r in tables['peers']),peer_errors=sum(int(r['errors'])for r in tables['peers']),timed_dup3_calls=sum(int(r['units'])for r in tables['calls']),counted_compiled_calls=sum(r['original']+r['copy']for r in tables['engagement']),entry_word_checks=len(tables['entry-bytes']),loaded_root_instances=len(tables['admission']),retained_graphs=len(tables['retained']),new_linked_names=0,new_source_compilations=0,isolated_global_pause='unmeasured',application_benefit='not measured; peer fstat microbenchmark')
 table(out,'result-summary',[dict(metric=k,value=v)for k,v in result.items()]);print(json.dumps(result),flush=True)
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,default=HERE);p.add_argument('--partial',action='store_true');a=p.parse_args();report(a.raw,a.out,a.partial)
