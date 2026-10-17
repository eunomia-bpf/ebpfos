#!/usr/bin/env python3
"""Join the separate current-object run and the longer paired control."""
from pathlib import Path
import argparse,collections,csv,gzip,hashlib,importlib.util,json,re,statistics,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
spec=importlib.util.spec_from_file_location('report',HERE/'report.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work'
def local(name):return list(csv.DictReader((HERE/name).open()))
forms=['compiled','checks','divide'];extra={'long_failed_controller','long_paired','current_119'}
guests=[x for x in local('guests.csv') if x['stage'] not in extra];admissions=[x for x in local('admissions.csv') if x['stage'] not in extra];checks=[x for x in local('checks.csv') if x['stage'] not in extra]
def receipt(base,stage,label,rows,writer_rows,expected_admissions):
 path=r.latest(base,stage);cmd=json.loads(gzip.decompress((path.parent/(path.name+'-command.json.gz')).read_bytes()));clocks=[gzip.decompress((path/(x+'.gz')).read_bytes()).strip().decode() for x in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];guests.append(dict(stage=label,image_sha256=cmd['image_sha256'],clock_before='tsc',clock_after='tsc',online_cpus=1,configured_vcpus=4,real_entries_activated=0));checks.append(dict(stage=label,matching_windows=len(rows),timed_calls=sum(int(x['repetitions']) for x in rows)))
 ls=r.read(path/'admissions.csv.gz');assert len(ls)==expected_admissions
 for x in ls:
  assert x['result']=='0' and int(x['writer_rows'])==writer_rows and int(x['verified'])<=1000000
  admissions.append(dict(stage=label,form=x.get('form',label),copy=x['copy'],writer_rows=x['writer_rows'],functions=x['functions'],verified=x['verified'],jit_bytes=x['jit_bytes']))
 return path
native=r.read(r.latest(out,'native')/'samples.csv.gz');oracle={}
for x in native:oracle[x['function'],x['input'],int(x['repetitions'])]=(x['result'],tuple(x['s'+str(i)] for i in range(8)))
base=out/'current-119';path=r.latest(base,'compiled');xs=r.read(path/'samples.csv.gz');assert len(xs)==54144;khz={x['copy']:int(x['tsc_khz']) for x in r.read(path/'bindings.csv.gz')};groups=collections.defaultdict(list)
for x in xs:
 assert x['byte_match']=='1';n=int(x['repetitions']);assert (x['result'],tuple(x['s'+str(i)] for i in range(8)))==oracle[x['function'],x['input'],n];groups[x['copy'],x['function'],x['input'],n,x['direct']].append(int(x['ticks'])*1e6/khz[x['copy']]/n)
rows=[dict(copy=k[0],function=k[1],input=k[2],repetitions=k[3],direct=k[4],**r.stats(v)) for k,v in sorted(groups.items())];r.write('current-119-latency.csv',rows);path=receipt(base,'compiled','current_119',xs,352,3);assert guests[-1]['image_sha256']==guests[0]['image_sha256']
baseline={(x['function'],x['input'],int(x['repetitions'])):x for x in local('comparison.csv') if x['form']=='compiled'};comparison=[]
for name,input,n in sorted({(x['function'],x['input'],x['repetitions']) for x in rows}):
 z=[x for x in rows if x['function']==name and x['input']==input and x['repetitions']==n and x['direct']=='0'];old=baseline[name,input,n];median=statistics.median(x['median_ns'] for x in z);comparison.append(dict(function=name,input=input,repetitions=n,native_median_ns=old['native_median_ns'],compiled_median_ns=median,excess_ns=median-float(old['native_median_ns']),native_p99_ns=old['native_p99_ns'],compiled_p99_ns=statistics.median(x['p99_ns'] for x in z),min_copy_median_ns=min(x['median_ns'] for x in z),max_copy_median_ns=max(x['median_ns'] for x in z)))
r.write('current-119-comparison.csv',comparison);r.write('current-119-summary.csv',[dict(function=name,native_ns=statistics.median(float(x['native_median_ns']) for x in comparison if x['function']==name and x['repetitions']==32),compiled_ns=statistics.median(x['compiled_median_ns'] for x in comparison if x['function']==name and x['repetitions']==32)) for name in sorted({x['function'] for x in comparison})])
base=out/'long-window';failed=base/'attempts/01-paired/01-paired';assert gzip.decompress((failed/'control.rc.gz').read_bytes()).strip()==b'2';assert not r.read(failed/'samples.csv.gz');cmd=json.loads(gzip.decompress((failed.parent/'01-paired-command.json.gz').read_bytes()));guests.append(dict(stage='long_failed_controller',image_sha256=cmd['image_sha256'],clock_before='tsc',clock_after='tsc',online_cpus=1,configured_vcpus=4,real_entries_activated=0));checks.append(dict(stage='long_failed_controller',matching_windows=0,timed_calls=0))
for x in r.read(failed/'admissions.csv.gz'):
 assert x['result']=='0' and x['writer_rows']=='55';admissions.append(dict(stage='long_failed_controller',form=x['form'],copy=x['copy'],writer_rows=x['writer_rows'],functions=x['functions'],verified=x['verified'],jit_bytes=x['jit_bytes']))
path=r.latest(base,'paired');xs=r.read(path/'samples.csv.gz');assert len(xs)==30240;values={};groups=collections.defaultdict(list)
for x in xs:
 assert x['byte_match']=='1' and x['function']=='sched_update_scaling' and x['repetitions']=='256' and x['result']=='0';v=int(x['ticks'])*1e6/int(x['tsc_khz'])/256;k=x['copy'],x['input'],x['direct'],x['trial'],x['form'];assert k not in values;values[k]=v;groups[x['copy'],x['input'],x['direct'],x['form']].append(v)
r.write('long-latency.csv',[dict(copy=k[0],input=k[1],direct=k[2],form=forms[int(k[3])],repetitions=256,**r.stats(v)) for k,v in sorted(groups.items())]);diffs=collections.defaultdict(list)
for k,v in values.items():
 if k[-1]!='1':continue
 a=values[k[:-1]+('0',)];b=values[k[:-1]+('2',)]
 for change,delta in [('checks_minus_original',v-a),('checks_minus_divide',v-b),('original_minus_divide',a-b)]:diffs[k[:3]+(change,)].append(delta)
ds=[dict(copy=k[0],input=k[1],direct=k[2],change=k[3],**r.stats(v)) for k,v in sorted(diffs.items())];r.write('long-gains.csv',ds);summary=[]
for input in map(str,range(16)):
 for change in ['checks_minus_original','checks_minus_divide','original_minus_divide']:
  vs=[x['median_ns'] for x in ds if x['input']==input and x['direct']=='0' and x['change']==change];summary.append(dict(input=input,tunable_mode=int(input)%3,numerator='4294967295' if int(input)&8 else str(700000+137*int(input)),change=change,median_ns=statistics.median(vs),min_copy_ns=min(vs),max_copy_ns=max(vs)))
r.write('long-summary.csv',summary);receipt(base,'paired','long_paired',xs,55,15);r.write('guests.csv',guests);r.write('checks.csv',checks);r.write('admissions.csv',admissions)
counts={x['measure']:x['value'] for x in local('counts.csv')};counts.update(linked_originals_current=119,current_originals_timed_here=6,current_originals_not_retimed=113,current_originals_historically_timed=98,current_originals_never_timed=21,KVM_guests=len(guests),full_object_admissions=len(admissions),matching_windows=sum(int(x['matching_windows']) for x in checks),timed_calls=sum(int(x['timed_calls']) for x in checks));r.write('counts.csv',[dict(measure=k,value=v) for k,v in counts.items()]);assert counts['KVM_guests']==9 and counts['full_object_admissions']==54 and counts['timed_calls']==11045700
selected={line.split()[1] for line in (w/'names.txt').read_text().splitlines()};prior=local('../sched-cpu-sum-loop-cost/coverage.csv');wk={x['function']:x for x in csv.DictReader((ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T205136Z/functions-01.csv').open())};coverage=[]
for x in prior:coverage.append(dict(function=x['function'],source_unit=x['source_unit'],latest_completed_WK_admitted=wk[x['function']]['own_body_admitted'],latest_completed_WK_closure=wk[x['function']]['closure_complete'],historically_timed_other_objects=int(x['historically_timed_other_objects']) or int(x['timed_here']),timed_here=int(x['function'] in selected)))
r.write('coverage.csv',coverage)
historical={x['function'] for x in csv.DictReader((HERE / '../sched-priority-direct-prefix/coverage.csv').open()) if x['historically_timed']=='1'}
for proto in ['sched-frontier-record-cost','sched-cpu-sum-loop-cost']:historical|={x['function'] for x in csv.DictReader((HERE.parent/proto/'coverage.csv').open()) if x['timed_here']=='1'}
historical.add('cputime_adjust');historical|=selected;current=json.loads((out/'current-119/work/native-abi.json').read_text())['functions'];rt={x['function']:x for x in csv.DictReader((ROOT/'experiments/rt-live/entry-types-data/bindings.csv').open())};r.write('current-119-coverage.csv',[dict(function=x['function'],historically_timed=int(x['function'] in historical),timed_here=int(x['function'] in selected),latest_WK_admitted=wk[x['function']]['own_body_admitted'],latest_WK_closure=wk[x['function']]['closure_complete'],RT_active=rt[x['function']]['active_together'],RT_observed_first=rt[x['function']]['first_observed'],RT_observed_second=rt[x['function']]['second_observed']) for x in current]);assert sum(x['function'] in historical for x in current)==98
paths=[w/n for n in ['component-final.bc','component.o','fields.tsv','clean.o','checks.o','divide.o','control','paired','builtin.o']]+[out/'current-119/work'/n for n in ['component-final.bc','component.o','fields.tsv']]+[out/'long-window/work/paired']
for base in [out,out/'long-window']:image=Path(json.loads(gzip.decompress((base/'measurement-image.json.gz').read_bytes()))['image']);paths.extend([image/'vmlinux',image/'arch/x86/boot/bzImage'])
r.write('artifacts.csv',[dict(path=str(x.relative_to(ROOT)),bytes=x.stat().st_size,sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in paths]);r.write('diagnostics.csv',[dict(phase='native_fixture_compile',result=1,reason='RT/DL PELT averages are rq.avg_rt and rq.avg_dl; fixed before execution',recorded_timed_calls=0),dict(phase='host_control_compile',result=1,reason='C++ ternary pointer types needed explicit Value base',recorded_timed_calls=0),dict(phase='post_run_native_audit',result=1,reason='RT retired old aggregate; six original sections compared with canonical native base; BTF checked against pushed digest',recorded_timed_calls=0),dict(phase='long_fixture_link',result=1,reason='duplicate init stub; renamed long init function',recorded_timed_calls=0),dict(phase='long_controller',result=2,reason='opened32-call primary device;256-call request refused before recording;64 timed warmup calls and64 native comparison calls had executed',recorded_timed_calls=0)])
print('Joined9 guests54 admissions324648 matching windows11045700 timed calls; current119 historically98 timed21 untimed')
