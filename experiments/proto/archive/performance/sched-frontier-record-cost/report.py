#!/usr/bin/env python3
"""Extract the real KVM admissions, matching state and per-input latency tails."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,statistics
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(name,rows):
 assert rows;f=HERE/name
 with f.open('w') as s:
  w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert f.stat().st_size<=1000000,(name,f.stat().st_size)
def latest(out,stage):
 r=sorted((out/'attempts').glob('*-'+stage))[-1];return r/r.name
def stats(v):
 v=sorted(v);return dict(samples=len(v),median_ns=statistics.median(v),p95_ns=v[math.ceil(.95*len(v))-1],p99_ns=v[math.ceil(.99*len(v))-1],min_ns=v[0],max_ns=v[-1])
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();g=collections.defaultdict(list);admissions=[];checks=[];guests=[];oracles={};allrows=[]
 for stage in ['native','compiled','clean','inline','paired']:
  path=latest(out,stage);assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];cmd=json.loads(gzip.decompress((path.parent/(path.name+'-command.json.gz')).read_bytes()));guests.append(dict(stage=stage,image_sha256=cmd['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],online_cpus=1,configured_vcpus=4,real_entries_activated=0))
  rs=read(path/'samples.csv.gz');assert len(rs)==(35532 if stage=='paired' else 63168);allrows+=rs;oracle={}
  khz={r['copy']:int(r['tsc_khz']) for r in read(path/'bindings.csv.gz')} if stage!='paired' else {}
  for r in rs:
   assert r['byte_match']=='1';n=int(r['repetitions']);assert int(r['result'])%n==0;key=r['function'],r['input'];value=int(r['result'])//n;assert value==oracles['native'][key][0] if stage=='paired' else True
   if stage!='paired':
    v=(value,tuple(r['s'+str(i)] for i in range(8)));assert key not in oracle or oracle[key]==v;oracle[key]=v
   form=['compiled','clean','inline'][int(r['form'])] if stage=='paired' else stage;g[stage,form,r['copy'],r['function'],r['input'],n,r['direct']].append(int(r['ticks'])*1e6/(int(r['tsc_khz']) if stage=='paired' else khz[r['copy']])/n)
  if stage!='paired':
   assert len(oracle)==112;oracles[stage]=oracle
   if stage!='native':assert oracle==oracles['native']
  checks.append(dict(stage=stage,matching_windows=len(rs),timed_calls=sum(int(r['repetitions']) for r in rs)))
  if stage!='native':
   ls=read(path/'admissions.csv.gz');assert len(ls)==(9 if stage=='paired' else 3)
   for r in ls:
    assert r['result']=='0' and int(r['verified'])<=1000000 and r['writer_rows']=='55';admissions.append(dict(stage=stage,form=r.get('form',stage),copy=r['copy'],writer_rows=r['writer_rows'],functions=r['functions'],verified=r['verified'],jit_bytes=r['jit_bytes']))
 failed=out/'attempts/07-paired/07-paired';assert gzip.decompress((failed/'control.rc.gz').read_bytes()).strip()==b'127';cmd=json.loads(gzip.decompress((failed.parent/'07-paired-command.json.gz').read_bytes()));guests.append(dict(stage='paired_dynamic_loader_failure',image_sha256=cmd['image_sha256'],clock_before='tsc',clock_after='tsc',online_cpus=1,configured_vcpus=4,real_entries_activated=0));checks.append(dict(stage='paired_dynamic_loader_failure',matching_windows=0,timed_calls=0))
 write('diagnostics.csv',[dict(phase='host_compile',result=1,reason='LLVM18 string attributes use AttributeList API',source_calls=0),dict(phase='guest_controller_start',result=127,reason='dynamic loader absent; rebuilt static controller',source_calls=0)])
 path=latest(out,'context');assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';cs=read(path/'admissions.csv.gz');assert len(cs)==3
 for x in cs:
  assert x['result']=='0' and x['writer_rows']=='55' and int(x['verified'])<=1000000;admissions.append(dict(stage='context',form=x['form'],copy=0,writer_rows=x['writer_rows'],functions=x['functions'],verified=x['verified'],jit_bytes=x['jit_bytes']))
 cmd=json.loads(gzip.decompress((path.parent/(path.name+'-command.json.gz')).read_bytes()));guests.append(dict(stage='non_sleepable_entry_context',image_sha256=cmd['image_sha256'],clock_before='tsc',clock_after='tsc',online_cpus=1,configured_vcpus=4,real_entries_activated=0));checks.append(dict(stage='non_sleepable_entry_context',matching_windows=0,timed_calls=0))
 rows=[dict(stage=k[0],form=k[1],copy=k[2],function=k[3],input=k[4],repetitions=k[5],direct=k[6],**stats(v)) for k,v in sorted(g.items())];write('latency.csv',[r for r in rows if r['stage']!='paired']);write('paired-latency.csv',[r for r in rows if r['stage']=='paired']);look={(r['stage'],r['form'],r['copy'],r['function'],r['input'],r['repetitions'],r['direct']):r for r in rows};names=sorted({r['function'] for r in rows});comp=[];summary=[]
 for name in names:
  for form in ['compiled','clean','inline']:
   xs=[];ys=[]
   for i in map(str,range(16)):
    for n in [1,32]:
     native=[look['native','native',str(c),name,i,n,'0'] for c in range(3)];bs=[look[form,form,str(c),name,i,n,'0'] for c in range(3)];nm=statistics.median(r['median_ns'] for r in native);bm=statistics.median(r['median_ns'] for r in bs);comp.append(dict(function=name,input=i,repetitions=n,form=form,native_median_ns=nm,compiled_median_ns=bm,excess_ns=bm-nm,native_p99_ns=statistics.median(r['p99_ns'] for r in native),compiled_p99_ns=statistics.median(r['p99_ns'] for r in bs),compiled_min_copy_ns=min(r['median_ns'] for r in bs),compiled_max_copy_ns=max(r['median_ns'] for r in bs)))
     if n==32:xs.append(nm);ys.append(bm)
   summary.append(dict(function=name,form=form,native_input_median_ns=statistics.median(xs),compiled_input_median_ns=statistics.median(ys),excess_input_median_ns=statistics.median(ys)-statistics.median(xs)))
 write('comparison.csv',comp);write('summary.csv',summary)
 prs=read(latest(out,'paired')/'samples.csv.gz');vals={};diff=collections.defaultdict(list)
 for r in prs:
  key=(r['copy'],r['function'],r['input'],int(r['repetitions']),r['direct'],r['trial'],r['form']);assert key not in vals;vals[key]=int(r['ticks'])*1e6/int(r['tsc_khz'])/int(r['repetitions'])
 for k,v in vals.items():
  if k[-1]!='1':continue
  for form in ['0','2']:diff[k[:5]+(form,)].append(v-vals[k[:-1]+(form,)])
 ds=[dict(copy=k[0],function=k[1],input=k[2],repetitions=k[3],direct=k[4],clean_minus_form=k[5],**stats(v)) for k,v in sorted(diff.items())];write('paired-differences.csv',ds);ps=[]
 for name,i in sorted({(r['function'],r['input']) for r in ds}):
  for n in [1,32]:
   row=dict(function=name,input=i,repetitions=n)
   for form in ['compiled','clean','inline']:row[form+'_median_ns']=statistics.median(look['paired',form,str(c),name,i,n,'0']['median_ns'] for c in range(3))
   for f,label in [('0','compiled'),('2','inline')]:
    vs=[r['median_ns'] for r in ds if r['function']==name and r['input']==i and r['repetitions']==n and r['direct']=='0' and r['clean_minus_form']==f];row['clean_minus_'+label+'_ns']=statistics.median(vs);row['clean_minus_'+label+'_min_copy_ns']=min(vs);row['clean_minus_'+label+'_max_copy_ns']=max(vs)
   ps.append(row)
 write('paired-summary.csv',ps);write('admissions.csv',admissions);write('checks.csv',checks);write('guests.csv',guests)
 ctl=gzip.decompress((out/'controls.log.gz').read_bytes()).decode().splitlines();write('controls.csv',[dict(control=x.split(',')[0],passed=x.split(',')[1]) for x in ctl if not x.startswith('total,')]);write('counts.csv',[dict(measure=k,value=v) for k,v in dict(KVM_guests=len(guests),full_object_admissions=len(admissions),matching_windows=len(allrows),timed_calls=sum(int(r['repetitions']) for r in allrows),newly_timed_functions=7,linked_originals=106,remaining_not_timed_here=99,real_entries_activated=0).items()]);print(summary);print([r for r in ps if r['repetitions']==32])
if __name__=='__main__':main()
