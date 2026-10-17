#!/usr/bin/env python3
"""Join published coverage and audit the executed native fixture."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,statistics,subprocess,re
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=module('report',HERE/'report.py');elf=module('elf',HERE / '../sched-linked-body-cost/audit.py')
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--original-image',type=Path,default=ROOT/'.build/p-native-binding-bulk-20261014/timed-context/image-02');a=p.parse_args();out=a.out.resolve();w=out/'work';image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image'])
def section(path,name):
 b,_,secs=elf.section_map(path);x=secs[name];return b[x[4]:x[4]+x[5]]
audit=[]
for part,original,derived in [('.BTF',a.original_image/'vmlinux',image/'vmlinux')]+[(f'.text.{n}',a.original_image/'vmlinux.o',w/'with-carrier.o') for n in ['place_entity','avg_vruntime','cputime_adjust']]:
 x=section(original,part);y=section(derived,part);assert x==y;audit.append(dict(section=part,bytes=len(x),identical=1,sha256=hashlib.sha256(x).hexdigest()))
r.write('native-audit.csv',audit)
native_code=[]
for name in ['place_entity','avg_vruntime','cputime_adjust']:
 args=['objdump','-d','--disassemble='+name,str(a.original_image/'vmlinux')];q=subprocess.run(args,capture_output=True);q.check_returncode();(out/'audit'/('native-'+name+'.asm.gz')).write_bytes(gzip.compress(q.stdout));native_code.append(dict(function=name,call_sites=len(re.findall(rb'\bcall\s',q.stdout)),calls_avg_vruntime=int(b'<avg_vruntime>' in q.stdout and name!='avg_vruntime')))
r.write('native-code.csv',native_code)
replay=[]
for name,label in [('carrier.c',out/'image-build-02/carrier.c.gz')]+[(n,out/'attempts/01-build'/(n+'.gz')) for n in ['control.cpp','shape.cpp','inspect.cpp','abi.h']]+[('context.cpp',out/'attempts/04-context/context.cpp.gz')]:
 x=(HERE/name).read_bytes();assert x==gzip.decompress(label.read_bytes());replay.append(dict(source=name,executed_archive=str(label.relative_to(ROOT)),bytes=len(x),sha256=hashlib.sha256(x).hexdigest(),identical=1))
r.write('source-replay.csv',replay)
old={x['function'] for x in csv.DictReader((HERE / '../sched-global-state-cost/current-119-coverage.csv').open()) if x['historically_timed']=='1'};historical=old|{'place_entity'};native=json.loads((w/'native-abi.json').read_text())['functions'];wkpath=ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/functions-01.csv';wk={x['function']:x for x in csv.DictReader(wkpath.open())};rt={x['function']:x for x in csv.DictReader((ROOT/'experiments/rt-live/timed-group-data/bindings.csv').open())}
coverage=[]
for x in native:
 name=x['function'];coverage.append(dict(function=name,historically_timed=int(name in historical),timed_here=int(name in ['place_entity','cputime_adjust']),latest_WK_admitted=wk[name]['own_body_admitted'],latest_WK_closure=wk[name]['closure_complete'],RT_active=rt[name]['active_together'],RT_observed_first=rt[name]['first_observed'],RT_observed_second=rt[name]['second_observed']))
r.write('coverage.csv',coverage);assert sum(x['historically_timed'] for x in coverage)==99
frames=list(csv.DictReader((HERE/'frames.csv').open()));ir=list(csv.DictReader((HERE/'ir.csv').open()));counts=[]
for form in ['base','inline','divide','combined']:
 fs=[x for x in frames if x['form']==form and x['function']!='wide_product_quotient'];xs=[x for x in ir if x['form']==form];counts.append(dict(form=form,originals=len(xs),spilling_originals=sum(int(x['spill_bytes'])>0 for x in fs),spill_bytes=sum(int(x['spill_bytes']) for x in fs),null_check_originals=sum(int(x['inserted_null_checks'])>0 for x in xs),named_null_checks=sum(int(x['inserted_null_checks']) for x in xs),loop_originals=sum(int(x['loops'])>0 for x in xs),root_loops=sum(int(x['loops']) for x in xs),native_call_originals=sum(int(x['native_boundary_calls'])>0 for x in xs),native_source_call_sites=sum(int(x['native_boundary_calls']) for x in xs)))
r.write('inventory-counts.csv',counts)
comparison=list(csv.DictReader((HERE/'comparison.csv').open()));summary=[]
for name in ['place_entity','cputime_adjust']:
 for form in ['base','inline','divide','combined']:
  xs=[x for x in comparison if x['function']==name and x['form']==form and x['repetitions']=='32'];summary.append(dict(function=name,form=form,native_input_median_ns=statistics.median(float(x['native_ns']) for x in xs),compiled_input_median_ns=statistics.median(float(x['compiled_ns']) for x in xs)))
r.write('summary.csv',summary)
paths=[w/n for n in ['base.bc','base.o','inline.o','divide.o','combined.o','fields.tsv','control','context','builtin.o']]+[image/'vmlinux',image/'arch/x86/boot/bzImage',ROOT/'.build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a']
r.write('artifacts.csv',[dict(path=str(x.relative_to(ROOT)),bytes=x.stat().st_size,sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in paths]);r.write('diagnostics.csv',[dict(phase='first_native_build',result='compile_refusal',cause='fixture used weight_shift; original field is sum_shift',execution_credit=0),dict(phase='first_frame_audit',result='operator_interrupt',cause='repeated whole-text regex scans; replaced with one-pass frame index',execution_credit=0)])
print('Native bodies/BTF unchanged; source replay matches; 99 historically timed names of 121')
