#!/usr/bin/env python3
"""Audit native fixtures and join the two explicitly separate timing cohorts."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,struct,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=module('report',HERE/'report.py');elf=module('elf',HERE / '../sched-linked-body-cost/audit.py')
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();selected=['init_rt_rq','init_dl_rq','cpu_in_idle','in_sched_functions','cpufreq_remove_update_util_hook'];native_audits=[];artifacts=[];identities=[];replay=[]
def section(path,name):
 b,_,secs=elf.section_map(path);x=secs[name];return b[x[4]:x[4]+x[5]]
for label,base,original in [('121',out,ROOT/'.build/p-native-binding-bulk-20261014/timed-context/image-02'),('137',out/'current137',RT/'coherent-substrate-image')]:
 w=base/'work';image=Path(json.loads(gzip.decompress((base/'measurement-image.json.gz').read_bytes()))['image']);wrote=[]
 for part,a,b in [('.BTF',original/'vmlinux',image/'vmlinux')]+[(f'.text.{n}',original/'vmlinux.o',w/'with-carrier.o') for n in selected]:
  x=section(a,part);y=section(b,part);assert x==y;native_audits.append(dict(cohort=label,section=part,bytes=len(x),identical=1,sha256=hashlib.sha256(x).hexdigest()))
 for n in ['component.o','base.o','full.o','fields.tsv','component-final.bc']:
  data=(w/n).read_bytes();identities.append(dict(cohort=label,artifact=n,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 assert (w/'component.o').read_bytes()==(w/'base.o').read_bytes()
 for f in [w/'builtin.o',w/('control' if label=='121' else 'control-current'),image/'vmlinux',image/'arch/x86/boot/bzImage']:
  artifacts.append(dict(path=str(f.relative_to(ROOT)),bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
 for source,archive in [('carrier.c',base/'image-build-01/carrier.c.gz')]+[(n,base/('attempts/01-build' if label=='121' else 'attempts/02-native')/(n+'.gz')) for n in ['abi.h','inspect.cpp']]+([('control-initial.cpp',base/'attempts/03-compiled/control.cpp.gz'),('control.cpp',base/'attempts/04-combined/control.cpp.gz')] if label=='121' else [('control-current.cpp',base/'attempts/04-compiled/control-current.cpp.gz')]):
  data=(HERE/source).read_bytes();assert data==gzip.decompress(archive.read_bytes());replay.append(dict(cohort=label,source=source,executed_archive=str(archive.relative_to(ROOT)),sha256=hashlib.sha256(data).hexdigest(),identical=1))
r.write('native-audit.csv',native_audits);r.write('source-replay.csv',replay);r.write('artifacts.csv',artifacts);r.write('cohort-identities.csv',identities)
# LLVM re-emission reordered five forward/tag records. Compare the complete
# graph under that observed renaming; never rewrite an executed ELF or BTF.
def types(blob):
 h=struct.unpack_from('<HBBIIIII',blob);ss=blob[h[3]+h[6]:];p=h[3];ans=[]
 while p<h[3]+h[5]:
  n,info,t=struct.unpack_from('<III',blob,p);k=(info>>24)&31;v=info&65535;size={1:4,3:12,4:12*v,5:12*v,6:8*v,13:8*v,14:4,15:12*v,17:4,19:12*v}.get(k,0);ans.append((k,ss[n:ss.index(0,n)].decode(),t,info,blob[p+12:p+12+size]));p+=12+size
 return ans
w=out/'current137/work';aa=section(w/'component.o','.BTF');bb=section(w/'base-reemit.o','.BTF');a,b=types(aa),types(bb);assert len(a)==len(b);mapping={8646:8649,8647:8650,8648:8646,8649:8647,8650:8648};renamed=lambda i:mapping.get(i,i)
for i,x in enumerate(a,1):
 k,n,t,info,payload=x;y=b[renamed(i)-1];target=renamed(t) if k in [2,8,9,10,11,12,14,17,18] else t;assert (k,n,target,info,payload)==y,(i,x,y)
r.write('current137-btf-renaming.csv',[dict(original_id=i,reemitted_id=j,kind=a[i-1][0],name=a[i-1][1],graph_equal=1) for i,j in mapping.items()]);r.write('current137-btf-audit.csv',[dict(different_bytes=sum(x!=y for x,y in zip(aa,bb)),types=len(a),graph_isomorphic=1,exact_baseline_retimed=1)])
# Retain all old source declarations; only the actual inlined parent's writes
# add new rows. Callee and every other owner remain unchanged.
def table(p):return {tuple(x[k] for k in ['function','btf_id','offset','size']) for x in csv.DictReader(p.open(),delimiter='\t')}
w=out/'work';old=table(w/'fields.tsv');new=table(w/'combined.fields.tsv');added=new-old;assert old<=new and len(old)==356 and len(new)==359 and added=={('init_dl_rq',t,o,s) for f,t,o,s in old if f=='init_dl_rq_bw_ratio'};r.write('added-declarations.csv',[dict(function=f,btf_id=t,offset=o,size=s,source_callee='init_dl_rq_bw_ratio') for f,t,o,s in sorted(added)])
compiler_replay=[]
for form in ['base','unroll4','full','combined']:
 a=(w/(form+'.o')).read_bytes();b=(w/(form+'-replay.o')).read_bytes();assert a==b;compiler_replay.append(dict(form=form,identical=1,bytes=len(a),sha256=hashlib.sha256(a).hexdigest()))
r.write('compiler-replay.csv',compiler_replay)

historical={x['function'] for x in csv.DictReader((HERE / '../sched-priority-direct-prefix/coverage.csv').open()) if x['historically_timed']=='1'}
for proto in ['sched-frontier-record-cost','sched-cpu-sum-loop-cost']:historical|={x['function'] for x in csv.DictReader((HERE.parent/proto/'coverage.csv').open()) if x['timed_here']=='1'}
historical|={x['function'] for x in csv.DictReader((HERE / '../sched-placement-linked-cost/coverage.csv').open()) if x['historically_timed']=='1'};historical|=set(selected);wk={x['function']:x for x in csv.DictReader((ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/functions-01.csv').open())};rt={x['function']:x for x in csv.DictReader((ROOT/'experiments/rt-live/cohort-data/bindings.csv').open())};coverage=[]
for x in json.loads((out/'current137/work/native-abi.json').read_text())['functions']:
 n=x['function'];coverage.append(dict(function=n,historically_timed=int(n in historical),timed_here=int(n in selected),WK_215253Z_admitted=wk[n]['own_body_admitted'],RT_active=rt[n]['active_together'],RT_observed_first=rt[n]['first_observed'],RT_observed_second=rt[n]['second_observed']))
r.write('coverage.csv',coverage);assert sum(x['historically_timed'] for x in coverage)==107
ir=list(csv.DictReader((HERE/'current137-ir.csv').open()));frames=list(csv.DictReader((HERE/'current137-frames.csv').open()));inventory=[]
for form in ['base','full']:
 a=[x for x in ir if x['form']==form];b=[x for x in frames if x['form']==form];inventory.append(dict(form=form,originals=len(a),spilling_roots=sum(int(x['spill_bytes'])>0 for x in b),spill_bytes=sum(int(x['spill_bytes']) for x in b),null_roots=sum(int(x['inserted_null_checks'])>0 for x in a),null_sites=sum(int(x['inserted_null_checks']) for x in a),loop_roots=sum(int(x['loops'])>0 for x in a),loops=sum(int(x['loops']) for x in a),native_source_call_roots=sum(int(x['native_boundary_calls'])>0 for x in a),native_source_call_sites=sum(int(x['native_boundary_calls']) for x in a)))
r.write('current137-inventory.csv',inventory)
checks=list(csv.DictReader((HERE/'checks.csv').open()))+list(csv.DictReader((HERE/'current137-checks.csv').open()));r.write('total-counts.csv',[dict(measure=k,value=v) for k,v in dict(KVM_guests=8,full_object_admissions=38,full_object_refusals=1,matching_windows=sum(int(x['matching_windows']) for x in checks),recorded_timed_calls=sum(int(x['recorded_timed_calls']) for x in checks),current_originals=137,current_historically_timed=107,current_untimed=30,current_retimed=5,real_entries_activated_here=0,RT_separately_active=135).items()]);print('Native/source audits and complete BTF graph comparison passed; current137 historically107/137')
