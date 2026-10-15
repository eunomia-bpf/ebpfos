#!/usr/bin/env python3
"""Keep per-copy tails, native comparisons and all sign changes."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,statistics
HERE=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(name,rows):
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000
def stats(v):
 v=sorted(v);return dict(samples=len(v),median_ns=statistics.median(v),p95_ns=v[math.ceil(.95*len(v))-1],p99_ns=v[math.ceil(.99*len(v))-1],min_ns=v[0],max_ns=v[-1])
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();g=collections.defaultdict(list);oracles={};checks=[];guests=[];admissions=[];bindings=[]
 for stage in ['native','compiled','combined']:
  path=sorted((out/'attempts').glob('*-'+stage))[-1];path=path/path.name;assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==(b'2' if stage=='compiled' else b'0');clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];cmd=json.loads(gzip.decompress((path.parent/(path.name+'-command.json.gz')).read_bytes()));guests.append(dict(stage=stage,image_sha256=cmd['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],real_entries_activated=0))
  bs=read(path/'bindings.csv.gz');bindings+=bs;khz={(r['form'],r['copy']):int(r['tsc_khz']) for r in bs};rows=read(path/'samples.csv.gz');oracle={}
  for r in rows:
   assert r['byte_match']=='1';key=r['function'],r['input'],r['repetitions'];value=tuple(r[k] for k in ['result']+['s'+str(i) for i in range(8)]);assert key not in oracle or oracle[key]==value;oracle[key]=value
   key=r['form'],r['copy'],r['function'],r['input'],int(r['repetitions']),r['direct'];g[key].append(int(r['ticks'])*1e6/khz[key[:2]]/key[4])
  if stage=='native':oracles=oracle
  else:assert all(oracles[k]==v for k,v in oracle.items())
  checks.append(dict(stage=stage,matching_windows=len(rows),recorded_timed_calls=sum(int(r['repetitions']) for r in rows)))
  admissions+=read(path/'admissions.csv.gz')
 context=sorted((out/'attempts').glob('*-context'))[-1];context=context/context.name;assert gzip.decompress((context/'control.rc.gz').read_bytes()).strip()==b'0'
 cs=read(context/'admissions.csv.gz');assert len(cs)==4
 for x in cs:admissions.append(dict(copy='context',**x))
 cmd=json.loads(gzip.decompress((context.parent/(context.name+'-command.json.gz')).read_bytes()));guests.append(dict(stage='non_sleepable_context',image_sha256=cmd['image_sha256'],clock_before=gzip.decompress((context/'clock-before.gz').read_bytes()).strip().decode(),clock_after=gzip.decompress((context/'clock-after.gz').read_bytes()).strip().decode(),real_entries_activated=0))
 assert len(admissions)==25 and sum(x['result']=='0' for x in admissions)==24 and sum(x['result']=='-13' for x in admissions)==1
 assert all(r['writer_rows']==('359' if r['form']=='combined' and r['result']=='0' else '356') and int(r['verified'])<=1000000 for r in admissions)
 lat=[dict(form=k[0],copy=k[1],function=k[2],input=k[3],repetitions=k[4],direct=k[5],**stats(v)) for k,v in sorted(g.items())];write('latency-initializers.csv',[x for x in lat if x['function'] in ['init_rt_rq','init_dl_rq']]);write('latency-controls.csv',[x for x in lat if x['function'] not in ['init_rt_rq','init_dl_rq']]);write('admissions.csv',[{k:x[k] for k in ['form','copy','result','writer_rows','functions','slots','verified','jit_bytes']} for x in admissions]);write('bindings.csv',bindings);write('checks.csv',checks);write('guests.csv',guests)
 look={(r['form'],r['copy'],r['function'],r['input'],r['repetitions'],r['direct']):r for r in lat};comparison=[];contrasts=[]
 for name in ['init_rt_rq','init_dl_rq','cpu_in_idle','in_sched_functions','cpufreq_remove_update_util_hook']:
  for i in map(str,range(16)):
   for n in [1,32]:
    native=[look['native',str(c),name,i,n,'0'] for c in range(5)];nm=statistics.median(x['median_ns'] for x in native)
    for form in ['base','unroll4','full','combined']:
     if (form,'0',name,i,n,'0') not in look:continue
     b=[look[form,str(c),name,i,n,'0'] for c in range(5)];comparison.append(dict(function=name,input=i,repetitions=n,form=form,native_ns=nm,compiled_ns=statistics.median(x['median_ns'] for x in b),native_p99_ns=statistics.median(x['p99_ns'] for x in native),compiled_p99_ns=statistics.median(x['p99_ns'] for x in b),compiled_min_copy_ns=min(x['median_ns'] for x in b),compiled_max_copy_ns=max(x['median_ns'] for x in b)))
     for c in range(5):
      b=look[form,str(c),name,i,n,'0'];control=look[form,str(c),name,i,n,'1'];base=look['base',str(c),name,i,n,'0'];bc=look['base',str(c),name,i,n,'1'];contrasts.append(dict(function=name,input=i,repetitions=n,form=form,copy=c,base_minus_form_ns=base['median_ns']-b['median_ns'],native_control_shift_ns=bc['median_ns']-control['median_ns'],controlled_gain_ns=(base['median_ns']-bc['median_ns'])-(b['median_ns']-control['median_ns'])))
 write('comparison.csv',comparison);write('contrasts.csv',contrasts)
 write('counts.csv',[dict(measure=k,value=v) for k,v in dict(KVM_guests=len(guests),full_object_admissions=sum(x['result']=='0' for x in admissions),full_object_refusals=sum(x['result']!='0' for x in admissions),matching_windows=sum(x['matching_windows'] for x in checks),recorded_timed_calls=sum(x['recorded_timed_calls'] for x in checks),originals=121,measured_originals=5,newly_timed_originals=5,real_entries_activated=0).items()]);print(checks)
 for name in ['init_rt_rq','init_dl_rq','cpu_in_idle','in_sched_functions','cpufreq_remove_update_util_hook']:
  for i in range(16):
   print(name,i,[(r['form'],round(r['native_ns'],2),round(r['compiled_ns'],2)) for r in comparison if r['function']==name and r['input']==str(i) and r['repetitions']==32])
if __name__=='__main__':main()
