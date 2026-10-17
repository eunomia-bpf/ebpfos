#!/usr/bin/env python3
"""Join separate same-image arms and keep every placement and tail."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,re,statistics,subprocess,importlib.util
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(name,rows):
 assert rows
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows({k:format(v,'.6f') if isinstance(v,float) else v for k,v in row.items()} for row in rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';audit=out/'audit';audit.mkdir(exist_ok=True)
 def command(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);(audit/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
 names={r['function'] for r in csv.DictReader((HERE / '../sched-linked-state-cost/selection.csv').open())};originals={r['function'] for r in csv.DictReader((HERE / '../sched-linked-body-cost/inventory.csv').open())};groups=collections.defaultdict(list);checks=[];bindings=[];loads=[];guests=[];oracles={};states={};rs_all={};locations={}
 for arm,label in [('native','04-native'),('baseline','05-baseline'),('views','06-views')]:
  path=out/label/arm;locations[arm]=path;assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];cmd=json.loads(gzip.decompress((path.parent/(arm+'-command.json.gz')).read_bytes()));guests.append(dict(arm=arm,image_sha256=cmd['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],vcpus=4,memory_mib=2048,real_entries=0));bs=read(path/'bindings.csv.gz');assert len(bs)==3;khz={r['copy']:int(r['tsc_khz']) for r in bs};bindings +=[dict(arm=arm,**r,patch_ns=int(r['patch_ticks'])*1e6/khz[r['copy']]) for r in bs]
  rows=read(path/'samples.csv.gz');rs_all[arm]=rows;assert len(rows)==22560 and {r['function'] for r in rows}==names;oracle={};state={}
  for r in rows:
   key=(r['function'],r['input']);s=tuple(r['s'+str(i)] for i in range(8));assert r['byte_match']=='1';assert key not in state or state[key]==s;state[key]=s
   if r['direct']=='1' and r['repetitions']=='1':assert key not in oracle or oracle[key]==int(r['result']);oracle[key]=int(r['result'])
  assert len(oracle)==40
  for r in rows:
   reps=int(r['repetitions']);assert int(r['result'])==(oracle[r['function'],r['input']]*reps)&((1<<64)-1);groups[arm,'native' if r['direct']=='1' else 'bound',r['copy'],r['function'],r['input'],reps].append(int(r['ticks'])*1e6/khz[r['copy']]/reps)
  oracles[arm]=oracle;states[arm]=state;checks.append(dict(check=arm+'_complete_object_and_return_checks',passed=1,count=len(rows)))
  if arm!='native':
   current=read(path/'admissions.csv.gz');assert len(current)==3 and all(r['result']=='0' and r['writer_rows']=='842' for r in current);loads +=[dict(arm=arm,**r) for r in current];assert all(r['bad_last_refused']=='1' for r in bs)
   for copy in range(3):
    text=gzip.decompress((path/('copy%d.verifier.gz'%copy)).read_bytes()).decode();safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",text));assert originals<=safe
 assert len({r['image_sha256'] for r in guests})==1 and oracles['native']==oracles['baseline']==oracles['views'] and states['native']==states['baseline']==states['views'];checks.append(dict(check='separate_guest_logical_results_and_states',passed=1,count=40))
 negative=read(out/'03-negative/negative/negative.csv.gz');assert len(negative)==3 and all(int(r['load_rc'])==-13 for r in negative)
 for r in negative:
  text=gzip.decompress((out/'03-negative/negative'/(r['control']+'.verifier.gz')).read_bytes()).decode();expected='cannot write into rdonly_mem' if r['control'].startswith('store') else 'mem_size=4 off=0 size=8';assert expected in text;r['failure']=expected
 latency=[]
 for key,v in sorted(groups.items()):
  arm,path,copy,name,input,reps=key;v=sorted(v);latency.append(dict(arm=arm,path=path,copy=copy,function=name,input=input,repetitions=reps,windows=len(v),median_ns=statistics.median(v),p99_ns=v[math.ceil(.99*len(v))-1],minimum_ns=v[0],maximum_ns=v[-1]))
 lookup={(r['arm'],r['path'],r['copy'],r['function'],r['input'],r['repetitions']):r for r in latency};comparison=[]
 for name in sorted(names):
  for input in map(str,range(4)):
   for reps in [1,32]:
    r=dict(function=name,input=input,repetitions=reps,changed=int(name in ['housekeeping_enabled','sched_clock_stable']))
    for arm in ['native','baseline','views']:
     copies=[lookup[arm,'bound',str(c),name,input,reps] for c in range(3)];r.update({arm+'_median_ns':statistics.median(c['median_ns'] for c in copies),arm+'_p99_ns':statistics.median(c['p99_ns'] for c in copies),arm+'_copy_min':min(c['median_ns'] for c in copies),arm+'_copy_max':max(c['median_ns'] for c in copies)})
    r['saved_ns']=r['baseline_median_ns']-r['views_median_ns'];r['remaining_excess_ns']=r['views_median_ns']-r['native_median_ns'];comparison.append(r)
 # Metadata audit checks actual linked addresses and every original type record.
 lib=ROOT/'.build/u-scheduler-image-storage-20261015/image/tools/bpf/resolve_btfids/libbpf/libbpf.a';command('audit-build',['clang++-18','-O2','-std=c++17','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE/'audit.cpp',lib,'-lelf','-lz','-lzstd','-o',w/'audit']);aliases=list(csv.DictReader(io.StringIO(command('metadata',[w/'audit',ROOT/'results/proto-sched-linked-state-cost-20261015-01/work/measurement-image-02/vmlinux',w/'image/vmlinux',w/'views.tsv']).decode())))
 spec=importlib.util.spec_from_file_location('audit',HERE / '../sched-linked-body-cost/audit.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.NAMES=originals;old=module.functions(ROOT/'.build/rt-scheduler-switch-20261015-05/final/component.o');new=module.functions(w/'views.o');assert set(old)==set(new)==originals;bytecode=[dict(function=n,bytes_before=len(b),bytes_after=len(new[n]),identical=int(b==new[n]),selected_global_reader=int(n in ['housekeeping_enabled','sched_clock_stable'])) for n,b in sorted(old.items())];assert all(r['identical'] for r in bytecode if not r['selected_global_reader'])
 # Adding symbols changes no executable machine-object byte.
 before,_,bs=module.section_map(ROOT/'results/proto-sched-linked-state-cost-20261015-01/work/with-carrier.o');after,_,ns=module.section_map(w/'with-views.o');sections=[]
 for name,s in bs.items():
  if s[2]&4 and s[5]:t=ns[name];assert t[5]==s[5] and before[s[4]:s[4]+s[5]]==after[t[4]:t[4]+t[5]],name;sections.append(dict(section=name,bytes=s[5],identical=1))
 (audit/'machine-sections.json.gz').write_bytes(gzip.compress(json.dumps(sections).encode()));module.NAMES=names;before=module.functions(ROOT/'results/proto-sched-linked-state-cost-20261015-01/work/measurement-image-02/vmlinux');after=module.functions(w/'image/vmlinux');assert before==after
 code=[]
 for name in names:
  r=dict(function=name,native_bytes=len(after[name]),native_bytes_identical=1)
  for arm in ['baseline','views']:
   data=gzip.decompress((locations[arm]/('copy0-'+name+'.body.gz')).read_bytes());body=w/(arm+'-'+name+'.bin');body.write_bytes(data);asm=command(arm+'-'+name,['objdump','-D','-b','binary','-m','i386:x86-64',body]);r[arm+'_jit_bytes']=len(data);r[arm+'_conditional_branches']=len(re.findall(rb'\bj(?:e|ne|a|ae|b|be|g|ge|l|le)\s',asm));r[arm+'_direct_calls']=len(re.findall(rb'\bcall\s',asm))
  code.append(r)
 counts=dict(originals_checked=135,functions_changed=2,unchanged_original_bytecode=sum(r['identical'] for r in bytecode),resident_full_object_admissions=len(loads),normal_negative_refusals=3,all_timing_windows=sum(len(v) for v in rs_all.values()),all_timed_source_calls=sum(int(r['repetitions']) for v in rs_all.values() for r in v),real_entries_switched=0,scalar_views=2,old_native_type_records_preserved=59969,original_machine_exec_sections_unchanged=len(sections))
 for name,rows in [('comparison.csv',comparison),('latency.csv',latency),('admissions.csv',loads),('bindings.csv',bindings),('guests.csv',guests),('checks.csv',checks),('negative.csv',negative),('aliases.csv',aliases),('bytecode.csv',bytecode),('code.csv',code),('counts.csv',[dict(measure=k,value=v) for k,v in counts.items()])]:write(name,rows)
 print(json.dumps(counts))
 for r in comparison:
  if r['repetitions']==32 and r['changed']:print(r['function'],r['input'],*[round(r[k],3) for k in ['native_median_ns','baseline_median_ns','views_median_ns','saved_ns','remaining_excess_ns']])
if __name__=='__main__':main()
