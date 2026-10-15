#!/usr/bin/env python3
"""Keep exact RT137 measurements separate from the earlier emitted control."""
from pathlib import Path
import argparse,collections,csv,gzip,importlib.util,json,statistics
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('report',HERE/'report.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();base=out/'current137';g=collections.defaultdict(list);guests=[];admissions=[];checks=[];oracle={}
for label,attempt in [('native','02-native'),('reemitted','03-compiled'),('exact','04-compiled'),('context','05-context')]:
 path=base/'attempts'/attempt/attempt;assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';cmd=json.loads(gzip.decompress((path.parent/(attempt+'-command.json.gz')).read_bytes()));clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];guests.append(dict(stage=label,image_sha256=cmd['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],real_entries_activated=0))
 ls=r.read(path/'admissions.csv.gz');assert len(ls)==(0 if label=='native' else 2 if label=='context' else 6)
 for x in ls:
  assert x['result']=='0' and x['writer_rows']=='372' and int(x['verified'])<=1000000;admissions.append(dict(stage=label,copy=x.get('copy','context'),**{k:x[k] for k in ['form','result','writer_rows','functions','slots','verified','jit_bytes']}))
 if label=='context':continue
 rows=r.read(path/'samples.csv.gz');assert len(rows)==(45120 if label=='native' else 90240);khz={(x['form'],x['copy']):int(x['tsc_khz']) for x in r.read(path/'bindings.csv.gz')}
 for x in rows:
  assert x['byte_match']=='1';key=x['function'],x['input'],x['repetitions'];value=tuple(x[k] for k in ['result']+['s'+str(i) for i in range(8)])
  if label=='native':assert key not in oracle or oracle[key]==value;oracle[key]=value
  else:assert oracle[key]==value
  key=label,x['form'],x['copy'],x['function'],x['input'],int(x['repetitions']),x['direct'];g[key].append(int(x['ticks'])*1e6/khz[x['form'],x['copy']]/key[5])
 checks.append(dict(stage=label,matching_windows=len(rows),recorded_timed_calls=sum(int(x['repetitions']) for x in rows)))
lat=[dict(stage=k[0],form=k[1],copy=k[2],function=k[3],input=k[4],repetitions=k[5],direct=k[6],**r.stats(v)) for k,v in sorted(g.items())];r.write('current137-latency.csv',[x for x in lat if x['stage']!='reemitted']);r.write('current137-reemitted-latency.csv',[x for x in lat if x['stage']=='reemitted']);r.write('current137-admissions.csv',admissions);r.write('current137-guests.csv',guests);r.write('current137-checks.csv',checks)
look={(x['stage'],x['form'],x['copy'],x['function'],x['input'],x['repetitions'],x['direct']):x for x in lat};comparison=[];contrasts=[]
names=sorted({x['function'] for x in lat})
for name in names:
 for i in map(str,range(16)):
  for n in [1,32]:
   native=[look['native','native',str(c),name,i,n,'0'] for c in range(3)]
   for form in ['base','full']:
    actual=[look['exact',form,str(c),name,i,n,'0'] for c in range(3)];comparison.append(dict(function=name,input=i,repetitions=n,form=form,native_ns=statistics.median(x['median_ns'] for x in native),compiled_ns=statistics.median(x['median_ns'] for x in actual),native_p99_ns=statistics.median(x['p99_ns'] for x in native),compiled_p99_ns=statistics.median(x['p99_ns'] for x in actual)))
   for c in range(3):
    a=look['exact','base',str(c),name,i,n,'0'];b=look['exact','full',str(c),name,i,n,'0'];ac=look['exact','base',str(c),name,i,n,'1'];bc=look['exact','full',str(c),name,i,n,'1'];contrasts.append(dict(function=name,input=i,repetitions=n,copy=c,base_minus_full_ns=a['median_ns']-b['median_ns'],native_control_shift_ns=ac['median_ns']-bc['median_ns'],controlled_gain_ns=a['median_ns']-b['median_ns']-ac['median_ns']+bc['median_ns']))
r.write('current137-comparison.csv',comparison);r.write('current137-contrasts.csv',contrasts);summary=[]
for name in names:
 xs=[x for x in comparison if x['function']==name and x['repetitions']==32];row=dict(function=name,native_ns=statistics.median(x['native_ns'] for x in xs))
 for f in ['base','full']:row[f+'_ns']=statistics.median(x['compiled_ns'] for x in xs if x['form']==f)
 summary.append(row)
r.write('current137-summary.csv',summary)
print(summary);print(checks)
