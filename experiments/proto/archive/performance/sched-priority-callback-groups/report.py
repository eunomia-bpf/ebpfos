#!/usr/bin/env python3
"""Extract checked calls, per-input tails and paired compiler differences."""
from pathlib import Path
import argparse,collections,csv,gzip,hashlib,io,json,math,statistics
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());FORMS=['clean','pair','quad','oct']
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(name,rows):
 assert rows,name
 p=HERE/name
 with p.open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000
def stats(v):
 v=sorted(v)
 return dict(samples=len(v),median_ns=statistics.median(v),p95_ns=v[math.ceil(.95*len(v))-1],p99_ns=v[math.ceil(.99*len(v))-1],min_ns=v[0],max_ns=v[-1])
def latest(out,stage):
 p=sorted((out/'attempts').glob('*-'+stage))[-1];return p/p.name
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();groups=collections.defaultdict(list);guests=[];loads=[];checks=[];oracles={};allrows=[];separate=[]
 for stage in ['native','step',*FORMS,'paired','context']:
  path=latest(out,stage);assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];command=json.loads(gzip.decompress((path.parent/(path.name+'-command.json.gz')).read_bytes()));guests.append(dict(stage=stage,label=path.name,image_sha256=command['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],actual_linux_entries_activated=0))
  rs=read(path/'samples.csv.gz') if stage!='context' else [];allrows+=rs
  if stage=='paired':
   assert len(rs)==45120
   for r in rs:
    assert r['byte_match']=='1';reps=int(r['repetitions']);key=(r['function'],r['input']);assert int(r['result'])==oracles['native'][key][0]*reps
    groups[stage,r['form'],r['copy'],r['function'],r['input'],reps,r['direct']].append(int(r['ticks'])*1e6/int(r['tsc_khz'])/reps)
  elif stage!='context':
   assert len(rs)==27072
   binds=read(path/'bindings.csv.gz');khz={r['copy']:int(r['tsc_khz']) for r in binds};oracle={}
   for r in rs:
    assert r['byte_match']=='1';reps=int(r['repetitions']);key=r['function'],r['input'];value=(int(r['result'])//reps,tuple(r['s'+str(j)] for j in range(8)));assert int(r['result'])%reps==0
    if key in oracle:assert oracle[key]==value
    oracle[key]=value
    groups[stage,stage,r['copy'],r['function'],r['input'],reps,r['direct']].append(int(r['ticks'])*1e6/khz[r['copy']]/reps)
   assert len(oracle)==48;oracles[stage]=oracle
   if stage!='native':assert oracle==oracles['native']
  checks.append(dict(stage=stage,matching_windows=len(rs),timed_source_calls=sum(int(r['repetitions']) for r in rs)))
  if stage!='native':
   ls=read(path/'admissions.csv.gz');assert len(ls)==(15 if stage=='paired' else 4 if stage=='context' else 3)
   for r in ls:
    assert r['result']=='0' and int(r['verified'])<=1000000 and int(r['writer_rows'])==841
    logs=list(path.glob('*.verifier.gz'));assert logs
    loads.append(dict(stage=stage,form=r.get('form',stage),copy=r.get('copy','0'),result=r['result'],writer_rows=r['writer_rows'],functions=r['functions'],verified=r['verified'],jit_bytes=r['jit_bytes']))
 diagnostic=out/'attempts/04-context/04-context';dl=read(diagnostic/'admissions.csv.gz');assert [r['result'] for r in dl]==['0','-2','-2','-2'];assert gzip.decompress((diagnostic/'control.rc.gz').read_bytes()).strip()==b'4'
 log=gzip.decompress((diagnostic/'control.log.gz').read_bytes()).decode();assert log.count('missing .BTF.ext function info')==3
 write('diagnostics.csv',[dict(form=r['form'],result=r['result'],phase='admitted' if r['result']=='0' else 'libbpf_relocation_before_verifier',reason='' if r['result']=='0' else 'callback function metadata lost around deleteBody',source_calls=0) for r in dl])
 first=dl[0];loads.append(dict(stage='early_context',form=first['form'],copy=0,result=first['result'],writer_rows=first['writer_rows'],functions=first['functions'],verified=first['verified'],jit_bytes=first['jit_bytes']));dc=json.loads(gzip.decompress((diagnostic.parent/(diagnostic.name+'-command.json.gz')).read_bytes()));guests.append(dict(stage='early_context_metadata_loss',label=diagnostic.name,image_sha256=dc['image_sha256'],clock_before='tsc',clock_after='tsc',actual_linux_entries_activated=0))
 latency=[dict(stage=k[0],form=k[1],copy=k[2],function=k[3],input=k[4],repetitions=k[5],direct=k[6],**stats(v)) for k,v in sorted(groups.items())];write('latency.csv',latency)
 lookup={(r['stage'],r['form'],r['copy'],r['function'],r['input'],r['repetitions'],r['direct']):r for r in latency};comparison=[]
 for name in ['balance_stop','sched_get_rd','cpupri_find']:
  for i in map(str,range(16)):
   for reps in [1,32]:
    native=[lookup['native','native',str(c),name,i,reps,'0'] for c in range(3)]
    for form in ['step',*FORMS]:
     compiled=[lookup[form,form,str(c),name,i,reps,'0'] for c in range(3)];nm=statistics.median(r['median_ns'] for r in native);bm=statistics.median(r['median_ns'] for r in compiled)
     comparison.append(dict(function=name,input=i,repetitions=reps,form=form,native_median_ns=nm,compiled_median_ns=bm,excess_ns=bm-nm,native_p99_ns=statistics.median(r['p99_ns'] for r in native),compiled_p99_ns=statistics.median(r['p99_ns'] for r in compiled),compiled_copy_min_ns=min(r['median_ns'] for r in compiled),compiled_copy_max_ns=max(r['median_ns'] for r in compiled)))
 write('comparison.csv',comparison)
 prs=read(latest(out,'paired')/'samples.csv.gz');values={};diff=collections.defaultdict(list)
 for r in prs:
  key=r['copy'],r['input'],int(r['repetitions']),r['direct'],r['trial'],r['form'];assert key not in values;values[key]=int(r['ticks'])*1e6/int(r['tsc_khz'])/int(r['repetitions'])
 for k,v in values.items():
  if k[-1]!='clean':continue
  for form in ['step',*FORMS[1:]]:diff[k[:4]+(form,)].append(v-values[k[:-1]+(form,)])
 extra=collections.defaultdict(list)
 for k,v in values.items():
  if k[-1]=='quad':extra[k[:4]].append(v-values[k[:-1]+('oct',)])
 write('quad-oct-differences.csv',[dict(copy=k[0],input=k[1],repetitions=k[2],direct=k[3],**stats(v)) for k,v in sorted(extra.items())])
 differences=[dict(copy=k[0],input=k[1],repetitions=k[2],direct=k[3],form=k[4],**stats(v)) for k,v in sorted(diff.items())];write('paired-differences.csv',differences);summary=[]
 for i in map(str,range(16)):
  for reps in [1,32]:
   row=dict(function='cpupri_find',input=i,repetitions=reps)
   for form in ['step',*FORMS]:
    rows=[lookup['paired',form,str(c),'cpupri_find',i,reps,'0'] for c in range(3)];row[form+'_median_ns']=statistics.median(r['median_ns'] for r in rows)
   for form in ['step',*FORMS[1:]]:
    rows=[r for r in differences if r['input']==i and r['repetitions']==reps and r['direct']=='0' and r['form']==form];row['clean_minus_'+form+'_paired_ns']=statistics.median(r['median_ns'] for r in rows);row['clean_minus_'+form+'_min_copy_ns']=min(r['median_ns'] for r in rows);row['clean_minus_'+form+'_max_copy_ns']=max(r['median_ns'] for r in rows)
   summary.append(row)
 write('paired-summary.csv',summary);write('admissions.csv',loads);write('guests.csv',guests);write('checks.csv',checks)
 wk={r['function']:r for r in csv.DictReader((ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T183356Z/functions-01.csv').open())};coverage=[]
 for r in csv.DictReader((HERE / '../sched-priority-loop-cost/coverage.csv').open()):
  coverage.append(dict(function=r['function'],historically_timed=r['body_timed_in_retained_object_studies'],latest_wk_own_admitted=wk[r['function']]['own_body_admitted'],latest_wk_closure_complete=wk[r['function']]['closure_complete'],body_retimed_here=int(r['function'] in ['balance_stop','sched_get_rd','cpupri_find'])))
 write('coverage.csv',coverage);write('counts.csv',[dict(measure=k,value=v) for k,v in dict(KVM_guests=len(guests),successful_full_object_admissions=len(loads),loader_refusals_before_verifier=3,verifier_refusals=0,matching_timing_windows=len(allrows),timed_source_calls=sum(int(r['repetitions']) for r in allrows),historical_fixed_object_timed=100,untimed_fixed_object=35,latest_WK_own_admitted=189,historically_timed_and_latest_admitted=99,actual_linux_entries_activated=0).items()]);print(json.dumps(checks));print([r for r in summary if r['input'] in ['0','2','4','7'] and r['repetitions']==32])
if __name__=='__main__':main()
