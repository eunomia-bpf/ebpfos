#!/usr/bin/env python3
"""Extract same-input KVM comparisons without subtracting the clock floor."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,statistics
HERE=Path(__file__).resolve().parent
FORMS=['base','select','boolean','combined']
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(name,rows):
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000

def stats(v):
 v=sorted(v);return dict(samples=len(v),median_ns=statistics.median(v),p95_ns=v[math.ceil(.95*len(v))-1],p99_ns=v[math.ceil(.99*len(v))-1],min_ns=v[0],max_ns=v[-1])
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();g=collections.defaultdict(list);guests=[];admissions=[];checks=[];oracle={};bindings=[]
 for stage in ['native','compiled','context']:
  attempt=sorted((out/'attempts').glob('*-'+stage))[-1];path=attempt/attempt.name;assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';cmd=json.loads(gzip.decompress((attempt/(attempt.name+'-command.json.gz')).read_bytes()));clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];guests.append(dict(stage=stage,image_sha256=cmd['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],real_entries_activated=0))
  for x in read(path/'admissions.csv.gz'):
   assert x['result']=='0' and x['writer_rows']=='372' and int(x['verified'])<=1000000;admissions.append(dict(stage=stage,copy=x.get('copy','context'),**{k:x[k] for k in ['form','result','writer_rows','functions','slots','verified','jit_bytes']}))
  if stage=='context':continue
  rows=read(path/'samples.csv.gz');assert len(rows)==(45120 if stage=='native' else 180480);bs=read(path/'bindings.csv.gz');bindings+=bs;khz={(x['form'],x['copy']):int(x['tsc_khz']) for x in bs}
  for x in rows:
   assert x['byte_match']=='1';key=x['function'],x['input'],x['repetitions'];value=tuple(x[k] for k in ['result']+['s'+str(i) for i in range(8)])
   if stage=='native':assert key not in oracle or oracle[key]==value;oracle[key]=value
   else:assert oracle[key]==value,(key,value,oracle[key])
   key=x['form'],x['copy'],x['function'],x['input'],int(x['repetitions']),x['direct'];g[key].append(int(x['ticks'])*1e6/khz[x['form'],x['copy']]/key[4])
  checks.append(dict(stage=stage,matching_windows=len(rows),recorded_timed_calls=sum(int(x['repetitions']) for x in rows)))
 lat=[dict(form=k[0],copy=k[1],function=k[2],input=k[3],repetitions=k[4],direct=k[5],**stats(v)) for k,v in sorted(g.items())]
 for name in sorted({x['function'] for x in lat}):write('latency-'+name+'.csv',[x for x in lat if x['function']==name])
 write('admissions.csv',admissions);write('guests.csv',guests);write('checks.csv',checks);write('bindings.csv',bindings)
 look={(x['form'],x['copy'],x['function'],x['input'],x['repetitions'],x['direct']):x for x in lat};comparison=[];contrasts=[];summary=[]
 for name in sorted({x['function'] for x in lat}):
  for i in map(str,range(16)):
   for n in [1,32]:
    native=[look['native',str(c),name,i,n,'0'] for c in range(3)]
    for form in FORMS:
     actual=[look[form,str(c),name,i,n,'0'] for c in range(3)];comparison.append(dict(function=name,input=i,repetitions=n,form=form,native_ns=statistics.median(x['median_ns'] for x in native),compiled_ns=statistics.median(x['median_ns'] for x in actual),native_p99_ns=statistics.median(x['p99_ns'] for x in native),compiled_p99_ns=statistics.median(x['p99_ns'] for x in actual)))
     for c in range(3):
      a=look['base',str(c),name,i,n,'0'];b=look[form,str(c),name,i,n,'0'];ac=look['base',str(c),name,i,n,'1'];bc=look[form,str(c),name,i,n,'1'];contrasts.append(dict(function=name,input=i,repetitions=n,form=form,copy=c,base_minus_form_ns=a['median_ns']-b['median_ns'],native_control_shift_ns=ac['median_ns']-bc['median_ns'],controlled_gain_ns=a['median_ns']-b['median_ns']-ac['median_ns']+bc['median_ns']))
  xs=[x for x in comparison if x['function']==name and x['repetitions']==32];row=dict(function=name,native_ns=statistics.median(x['native_ns'] for x in xs))
  for form in FORMS:row[form+'_ns']=statistics.median(x['compiled_ns'] for x in xs if x['form']==form)
  summary.append(row)
 write('comparison.csv',comparison);write('contrasts.csv',contrasts);write('summary.csv',summary)
 paths=[]
 for name in sorted({x['function'] for x in comparison}):
  groups=['same','distinct'] if name=='double_rq_lock' else ['success','failure'] if name=='raw_spin_rq_trylock' else ['all']
  for group in groups:
   def accept(x):
    i=int(x['input']);return group=='all' or group=='same' and i%4 in [0,3] or group=='distinct' and i%4 in [1,2] or group=='success' and i%2==0 or group=='failure' and i%2==1
   for form in FORMS:
    xs=[x for x in comparison if x['function']==name and x['form']==form and x['repetitions']==32 and accept(x)];gains=[x['controlled_gain_ns'] for x in contrasts if x['function']==name and x['form']==form and x['repetitions']==32 and accept(x)];paths.append(dict(function=name,input_group=group,form=form,input_labels=len(xs),native_ns=statistics.median(x['native_ns'] for x in xs),compiled_ns=statistics.median(x['compiled_ns'] for x in xs),native_batch_mean_p99_ns=statistics.median(x['native_p99_ns'] for x in xs),compiled_batch_mean_p99_ns=statistics.median(x['compiled_p99_ns'] for x in xs),controlled_gain_median_ns=statistics.median(gains),controlled_gain_min_ns=min(gains),controlled_gain_max_ns=max(gains)))
 write('path-summary.csv',paths);print(summary);print(checks)
if __name__=='__main__':main()
