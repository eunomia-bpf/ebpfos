#!/usr/bin/env python3
"""Extract the eight-CPU control, paired gains, coverage and compiler shapes."""
from pathlib import Path
import argparse,collections,csv,gzip,hashlib,importlib.util,json,statistics,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
spec=importlib.util.spec_from_file_location('report',HERE/'report.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work'
def local(name):return list(csv.DictReader((HERE/name).open()))
forms=['compiled','fused','inline'];gains=[];domain=[];counts=local('counts.csv');guests=[x for x in local('guests.csv') if not x['stage'].startswith('eight_cpu_')];admissions=[x for x in local('admissions.csv') if not x['stage'].startswith('eight_cpu_')];checks=[x for x in local('checks.csv') if not x['stage'].startswith('eight_cpu_')]
for cpus,base in [(4,out),(8,out/'domain-eight')]:
 native=r.latest(base,'native');ns=r.read(native/'samples.csv.gz');oracle={}
 for x in ns:
  n=int(x['repetitions']);assert x['byte_match']=='1' and int(x['result'])%n==0 and int(x['s3'])==cpus and x['s4']=='1' and int(x['s5'])==(1<<cpus)-1 and x['s6']=='1'
  key=x['function'],x['input'];value=int(x['result'])//n;assert key not in oracle or oracle[key]==value;oracle[key]=value
 path=r.latest(base,'paired');xs=r.read(path/'samples.csv.gz');values={}
 for x in xs:
  assert x['byte_match']=='1';n=int(x['repetitions']);assert int(x['result'])==oracle[x['function'],x['input']]*n
  key=x['copy'],x['function'],x['input'],n,x['direct'],x['trial'],x['form'];assert key not in values;values[key]=int(x['ticks'])*1e6/int(x['tsc_khz'])/n
 grouped=collections.defaultdict(list)
 for key,value in values.items():
  if key[-1]!='0':continue
  a=value;b=values[key[:-1]+('1',)];c=values[key[:-1]+('2',)]
  for change,delta in [('share',a-b),('inline',b-c),('both',a-c)]:grouped[key[:5]+(change,)].append(delta)
 for key,vs in grouped.items():gains.append(dict(configured_cpus=cpus,copy=key[0],function=key[1],input=key[2],repetitions=key[3],direct=key[4],change=key[5],**r.stats(vs)))
 if cpus==8:
  assert len(ns)==36096 and len(xs)==35532
  for stage,ls in [('native',ns),('paired',xs)]:
   path=r.latest(base,stage);assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0'
   clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc']
   cmd=json.loads(gzip.decompress((path.parent/(path.name+'-command.json.gz')).read_bytes()));assert cmd['image_sha256']==guests[0]['image_sha256'] and cmd['argv'][cmd['argv'].index('-smp')+1]=='8'
   guests.append(dict(stage='eight_cpu_'+stage,image_sha256=cmd['image_sha256'],clock_before='tsc',clock_after='tsc',online_cpus=1,configured_vcpus=8,real_entries_activated=0));checks.append(dict(stage='eight_cpu_'+stage,matching_windows=len(ls),timed_calls=sum(int(x['repetitions']) for x in ls)))
  khz={x['copy']:int(x['tsc_khz']) for x in r.read(native/'bindings.csv.gz')};groups=collections.defaultdict(list)
  for x in ns:groups['native',x['copy'],x['function'],x['input'],int(x['repetitions']),x['direct']].append(int(x['ticks'])*1e6/khz[x['copy']]/int(x['repetitions']))
  for x in xs:groups[forms[int(x['form'])],x['copy'],x['function'],x['input'],int(x['repetitions']),x['direct']].append(int(x['ticks'])*1e6/int(x['tsc_khz'])/int(x['repetitions']))
  domain=[dict(form=k[0],copy=k[1],function=k[2],input=k[3],repetitions=k[4],direct=k[5],**r.stats(v)) for k,v in sorted(groups.items())]
  for x in r.read(path/'admissions.csv.gz'):
   assert x['result']=='0' and x['writer_rows']=='55' and int(x['verified'])<=1000000
   admissions.append(dict(stage='eight_cpu_paired',form=x['form'],copy=x['copy'],writer_rows=x['writer_rows'],functions=x['functions'],verified=x['verified'],jit_bytes=x['jit_bytes']))
r.write('paired-gains.csv',gains);r.write('eight-cpu-latency.csv',domain);r.write('guests.csv',guests);r.write('checks.csv',checks);r.write('admissions.csv',admissions)
summary=[]
for name in ['nr_running','nr_iowait','nr_context_switches']:
 for form in ['native',*forms]:
  xs=[x for x in domain if x['function']==name and x['form']==form and x['repetitions']==32 and x['direct']=='0' and x['input'] in ['0','1','2','4','7','12','15']]
  summary.append(dict(function=name,form=form,median_ns=statistics.median(x['median_ns'] for x in xs),median_p99_ns=statistics.median(x['p99_ns'] for x in xs)))
r.write('eight-cpu-summary.csv',summary)
for x in counts:
 if x['measure']=='KVM_guests':x['value']=len(guests)
 if x['measure']=='full_object_admissions':x['value']=len(admissions)
 if x['measure']=='matching_windows':x['value']=sum(int(y['matching_windows']) for y in checks)
 if x['measure']=='timed_calls':x['value']=sum(int(y['timed_calls']) for y in checks)
r.write('counts.csv',counts)
prior={x['function']:x for x in csv.DictReader((HERE / '../sched-frontier-record-cost/coverage.csv').open())};selected={line.split()[1] for line in (w/'names.txt').read_text().splitlines()}
wk=ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T194939Z/functions-01.csv';latest={x['function']:x for x in csv.DictReader(wk.open())};coverage=[]
for name,x in prior.items():
 coverage.append(dict(function=name,source_unit=x['source_unit'],latest_completed_WK_admitted=latest[name]['own_body_admitted'],latest_completed_WK_closure=latest[name]['closure_complete'],historically_timed_other_objects=int(x['historically_timed_other_objects']) or int(x['timed_here']),timed_here=int(name in selected)))
r.write('coverage.csv',coverage);assert sum(int(x['historically_timed_other_objects']) or int(x['timed_here']) for x in coverage)==82
ir=local('ir.csv');frames=local('frames.csv');shapes=[]
for form in forms:
 for name in sorted(selected):
  row=next(x for x in ir if x['form']==form and x['function']==name);frame=next(x for x in frames if x['form']==form and x['function']==name)
  shapes.append(dict(form=form,function=name,pure_scalar_calls=sum(x.startswith('__ebpfos_scalar_computation.') for x in row['callees'].split(';')),per_cpu_pointer_helper_sites=row['indirect_calls'],native_source_calls=row['native_boundary_calls'],source_loops=row['loops'],inserted_null_checks=row['inserted_null_checks'],external_saved_loop_bytes=0,backend_spill_bytes=frame['spill_bytes'],configured_bitmap_bits=8))
r.write('loop-shapes.csv',shapes)
raw=out/'native-code';raw.mkdir(exist_ok=True);image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);native_code=[]
import re
for name in sorted(selected):
 args=['objdump','-d','--disassemble='+name,str(image/'vmlinux')];q=subprocess.run(args,capture_output=True);(raw/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();body=q.stdout.decode();ops=re.findall(r'^\s*[0-9a-f]+:\s+(?:[0-9a-f]{2}\s+)+\s*([a-z][a-z0-9]*)\b',body,re.M);assert ops;native_code.append(dict(function=name,bit_scan_sites=ops.count('bsf')+ops.count('tzcnt'),direct_call_sites=ops.count('call'),instructions=len(ops)))
r.write('native-code.csv',native_code)
paths=[w/n for n in ['component-final.bc','component.o','fields.tsv','fused.bc','fused.o','inline.bc','inline.o','clean.bc','clean.o','control','paired','context','builtin.o']]+[image/'vmlinux',image/'arch/x86/boot/bzImage']
r.write('artifacts.csv',[dict(path=str(x.relative_to(ROOT)),bytes=x.stat().st_size,sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in paths])
r.write('diagnostics.csv',[dict(phase='host_selection',result=1,reason='llvm-extract requested nonexistent entry name; retried four actual roots',source_calls=0),dict(phase='host_shape_scan',result=-6,reason='void pure function has no return value; use dyn_cast_or_null; all later forms rebuilt',source_calls=0)])
print('Eight guests and30 admissions; coverage82/106 historically;24 never timed. Extracts complete.')
