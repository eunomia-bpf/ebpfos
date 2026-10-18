#!/usr/bin/env python3
"""Independently read the eight real guests; keep engagement separate from timing."""
from pathlib import Path
import argparse,csv,gzip,io,json,math,re,statistics,struct,zipfile
HERE=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(out,name,rows):
 if not rows:return
 p=out/(name+'.csv');p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000,p
def close(a,b):return math.isclose(float(a),float(b),rel_tol=0.00001,abs_tol=0.000001)
def report(raw,out):
 allrows={n:[]for n in ['runs','decisions','requests','checks','jobs','calls','entry-bytes','journal','application-counts','call-counts','sample-misses','sample-attachments','timed-application-counts']}
 summaries=[];contrasts=[];costs=[];loads=[];contexts=[];rounds=[];counts=[]
 for target,function in [('open','build_open_flags')]:
  for arm in ['native','forward','reverse','counted']:
   label=target+'-'+arm;b=raw/'kvm'/label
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
   assert command['image_sha256']==next(r['sha256']for r in csv.DictReader((HERE/'inputs.csv').open())if r['role']=='image')
   for n in ['clock-before','clock-after']:assert gzip.decompress((b/(n+'.gz')).read_bytes()).strip()==b'tsc'
   contexts.append(dict(arm=label,image_sha256=command['image_sha256'],cpus=4,memory_MiB=2048,actual_clock_before='tsc',actual_clock_after='tsc',pricing_clock=s['clock'],scope='global; native-entry task image; inherited 2048 subprogram cap'))
   attempt=json.loads(gzip.decompress((raw/(label+'-attempt.json.gz')).read_bytes()));assert attempt['controller_rc']==0
   rounds.append(dict(arm=label,host_guest_wall_ns=attempt['host_guest_wall_ns'],guest_round_ns=s['round_ns'],guest_qualification_ns=read(b/'qualification.csv.gz')[0]['elapsed_ns'],scope='qualification excludes fixture setup and host compilation; round excludes fixture setup'))
   samples=2 if arm=='counted'else 12;future=2 if arm=='counted'else 100
   assert len(local['jobs'])==samples*5+future
   assert all(r['result']=='0'and int(r['elapsed_ns'])>0 for r in local['jobs'])
   assert all(r['passed']=='1'for r in local['checks'])and len(local['checks'])==25
   assert all(r['errors']=='0'and int(r['units'])==(64 if arm=='counted'else 4096)for r in local['calls'])
   assert len(local['calls'])==5*(2 if arm=='counted'else 21)
   assert len(local['requests'])==7 and all(r['rc']=='0'for r in local['requests'])
   order=[0,2,0,1,0]if arm=='reverse'else[0,1,0,2,0]
   if arm=='native':order=[0]*5
   for phase in range(5):
    js=[r for r in local['jobs']if int(r['phase'])==phase];cs=[r for r in local['calls']if int(r['phase'])==phase]
    assert len(js)==samples and all(int(r['version'])==order[phase]and r['confirmed']=='0'for r in js)
    summaries.append(dict(arm=label,target=target,phase=phase,version=order[phase],jobs=len(js),median_ns=statistics.median(int(r['elapsed_ns'])for r in js),min_ns=min(int(r['elapsed_ns'])for r in js),max_ns=max(int(r['elapsed_ns'])for r in js),scope='full BusyBox application wall; counted is never priced'))
    values=sorted(int(r['elapsed_ns'])/int(r['units'])for r in cs)
    costs.append(dict(arm=label,target=target,phase=phase,version=order[phase],windows=len(cs),units_per_window=cs[0]['units'],median_ns=statistics.median(values),p95_ns=values[math.ceil(len(values)*.95)-1],scope='complete read-only open+close pair; not isolated helper or binding'))
   pp=1 if arm=='reverse'else 3;op=3 if arm=='reverse'else 1
   byphase=[[int(r['elapsed_ns'])for r in local['jobs']if int(r['phase'])==p]for p in range(5)]
   gains=[1-a/min(b,c,d)for a,b,c,d in zip(byphase[pp],byphase[pp-1],byphase[pp+1],byphase[op])]
   wins=sum(x>=.05 for x in gains);median=statistics.median(gains);credit=max(0,median)*sorted(byphase[pp-1])[samples//2]*future
   d=local['decisions'][0];q=int(d['qualification_ns']);keep=arm in ['forward','reverse']and wins*4>=samples*3 and median>=.05 and credit>q
   assert int(d['wins'])==wins and close(d['median_gain'],median)and close(d['projected_credit_ns'],credit)
   assert int(d['keep'])==keep and int(s['keep'])==keep
   remaining=[r for r in local['jobs']if r['phase']=='5'];assert len(remaining)==future and all(r['confirmed']=='1'and int(r['version'])==(2 if keep else 0)for r in remaining)
   if arm in ['forward','reverse']:
    for version,phase in [(1,op),(2,pp)]:
     baseline=[min(a,b)for a,b in zip(byphase[phase-1],byphase[phase+1])];values=byphase[phase]
     contrasts.append(dict(arm=label,target=target,version=version,application_median_ns=statistics.median(values),native_neighbors_median_ns=statistics.median(baseline),ratio_to_native_neighbors=statistics.median(values)/statistics.median(baseline),paired_median_gain=statistics.median(1-a/b for a,b in zip(values,baseline)),ratio_to_unchanged=statistics.median(values)/statistics.median(byphase[op]),wins_against_faster_native_and_unchanged=wins if version==2 else'',kept=int(keep)if version==2 else'',scope='whole application with separate counted timed-window engagement; branch eligibility not separately counted; global only'))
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
     timed=local['timed-application-counts'];assert len(timed)==12 and {int(x['job'])for x in timed}==set(range(12))
     for x in timed:
      version=int(x['active_version']);assert version==1 or x['original_calls']=='0';assert version==2 or x['proposed_calls']=='0'
     tt=[x for x in timed if int(x['active_version'])==v];assert len(tt)==2
     timed_hits=sum(int(x['original_calls'if v==1 else'proposed_calls'])for x in tt);assert 0<timed_hits<=hits
     counts.append(dict(target=target,function=function,version=v,active_application_windows=len(active),positive_application_windows=sum(int(r['original_calls'if v==1 else'proposed_calls'])>0 for r in active),application_window_calls=hits,total_counted_calls=total,timed_application_calls=timed_hits,positive_timed_windows=sum(int(x['original_calls'if v==1 else'proposed_calls'])>0 for x in tt),application_engaged=int(timed_hits>0),scope='separate counted guest; outer includes validation; timed snapshots exclude validation; global scope'))
   else:
    assert not local['sample-attachments']and not local['application-counts']and not local['timed-application-counts']
 for name,rows in allrows.items():write(out,name,rows)
 for c in contrasts:
  engaged=any(r['application_engaged']for r in counts if r['target']==c['target'])
  c['scope']='global whole application; separate counted copy engaged'if engaged else'control only; zero compiled entry calls; no component timing attribution'
 for name,rows in [('application-summary',summaries),('application-contrasts',contrasts),('syscall-costs',costs),('per-subprogram',loads),('contexts',contexts),('round-costs',rounds),('engagement',counts)]:write(out,name,rows)
 switch=[]
 for kind,predicate in [('activate',lambda r:int(r['from'])==0 and int(r['to'])>0),('restore',lambda r:int(r['from'])>0 and int(r['to'])==0),('sham',lambda r:r['from']==r['to'])]:
  rows=[r for r in allrows['requests']if r['arm'].endswith(('forward','reverse'))and predicate(r)];v=[int(r['elapsed_ns'])for r in rows]
  switch.append(dict(kind=kind,requests=len(rows),median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope='global API plus journal receipt; not isolated kernel patch pause'))
 write(out,'switch-costs',switch)
 cost_summary=[]
 for target in ['open']:
  for arm in ['forward','reverse']:
   label=target+'-'+arm;local=[r for r in costs if r['arm']==label]
   for version in [1,2]:
    r=next(r for r in local if r['version']==version);p=r['phase'];native=min(x['median_ns']for x in local if x['phase']in [p-1,p+1]);engaged=any(c['total_counted_calls']for c in counts if c['target']==target)
    cost_summary.append(dict(arm=label,target=target,version=version,syscall_ns=r['median_ns'],native_neighbor_ns=native,ratio=r['median_ns']/native,delta_ns=r['median_ns']-native,compiled_entry_observed=int(engaged),scope='complete open+close pair; not binding-only'if engaged else'control only; no compiled entry observed'))
 write(out,'syscall-comparisons',cost_summary)
 # The actual native caller is read from the trial's reserved-entry image.
 caller=json.loads(gzip.decompress((raw/'native-caller.json.gz').read_bytes()))
 assert caller['rc']==0 and '<do_sys_openat2>:'in caller['stdout']and'<build_open_flags>'in caller['stdout']
 write(out,'native-caller-readback',[dict(caller='do_sys_openat2',target='build_open_flags',out_of_line_call=True,scope='actual trial image disassembly; not execution or branch-eligibility proof')])
 host=[]
 for p in sorted(raw.glob('*.json.gz')):
  c=json.loads(gzip.decompress(p.read_bytes()))
  if 'argv'in c:host.append(dict(attempt=p.name,rc=c['rc'],wall_ns=c.get('wall_ns',''),scope='host preparation/diagnostic; all attempts paid; not guest qualification'))
 write(out,'host-preparation',host)
 code=[]
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  for version,stem in [('original','v0'),('proposed','v1')]:
   data=z.read('build/'+stem+'.o');assert data[:6]==b'\x7fELF\x02\x01';h=struct.unpack_from('<16sHHIQQQIHHHHHH',data);sections=[struct.unpack_from('<IIQQQQIIQQ',data,h[6]+n*h[11])for n in range(h[12])];sizes=[]
   for sh in sections:
    if sh[1]!=2:continue
    string=sections[sh[6]];names=data[string[4]:string[4]+string[5]]
    for at in range(sh[4],sh[4]+sh[5],sh[9]):
     name,info,other,section,value,size=struct.unpack_from('<IBBHQQ',data,at);end=names.find(b'\0',name)
     if names[name:end]==b'build_open_flags'and section:sizes.append(size)
   assert len(sizes)==1 and sizes[0]%8==0
   p=raw/'kvm/open-forward'/(version+'.exports.csv.gz');r=next(x for x in read(p)if x['function']=='build_open_flags');code.append(dict(version=version,function='build_open_flags',BPF_encoded_bytes=sizes[0],BPF_encoded_slots=sizes[0]//8,JIT_bytes=int(r['jit_bytes']),raw_exports=str(p)))
 write(out,'root-code',code)
 cold=[]
 for name in ['initial-runtime358-entry-site','reserved-old-site-stop','initial-image-fresh-site-readback','entry-site']:
  c=json.loads(gzip.decompress((raw/(name+'.json.gz')).read_bytes()));assert c['rc']==0
  d=json.loads(c['stdout']);cold.append(dict(attempt=name,prepared=len(d['entries']),refused=len(d['refused']),cause=';'.join(r['status']for r in d['refused']),KVM_calls=0))
 assert [r['prepared']for r in cold]==[0,0,0,1]
 write(out,'entry-preparation-stops',cold)
 priced=[r for r in allrows['decisions']if r['arm'].endswith(('forward','reverse'))]
 result=dict(successful_KVM_boots=len(allrows['runs']),application_jobs=len(allrows['jobs']),priced_decisions=len(priced),kept=sum(int(r['keep'])for r in priced),rejected=sum(r['keep']=='0'for r in priced),root_instances_admitted=6,new_linked_names=0,new_witnessed_names=0,application_engaged_targets=sum(any(c['application_engaged']for c in counts if c['target']==t)for t in ['open']),timed_application_calls=sum(c['timed_application_calls']for c in counts),positive_application_calls=sum(c['application_window_calls']for c in counts),total_counted_calls=sum(c['total_counted_calls']for c in counts))
 write(out,'result-summary',[dict(metric=k,value=v)for k,v in result.items()]);print(json.dumps(result),flush=True);return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();report(a.raw,a.out)
