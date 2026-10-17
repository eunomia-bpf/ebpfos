#!/usr/bin/env python3
"""Retain matched ordinary mmap/munmap costs, native shams and separate entry witnesses."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,gzip,importlib.util,json,statistics,tarfile,zipfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('reuse',ROOT/'experiments/eval/agent-evolution/task-agent-reuse/report.py');reuse=importlib.util.module_from_spec(spec);spec.loader.exec_module(reuse)
ARMS=['active-forward','sham-forward','sham-reverse','active-reverse','observed-forward']
IMAGE='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
TIMERS={'__x64_sys_mmap':'syscall_ns','__x64_sys_munmap':'unmap_ns'}
KEY=['pid','argument','length','prot','flags','backing_fd','offset','maps_before','maps_active']
def dist(values):
 v=sorted(values);assert v
 return dict(samples=len(v),minimum_ns=v[0],median_ns=statistics.median(v),p95_ns=v[min(len(v)-1,int(.95*len(v)))],maximum_ns=v[-1])
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);windows=[];contrasts=[];pooled=[];by_size=[];attempts=[];admissions=[];exports=[];selections=[];latencies=[];releases=[];matches=[];observations=[];grouped_checks=[];counts=defaultdict(int)
 with tarfile.open(raw/'prepared-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guests,tarfile.open(ROOT/'results/wk-task-agent-20261017T100419Z/prepared-inputs.tar.gz')as baseline,zipfile.ZipFile(ROOT/'results/rt-mm-component-20261017-01/inputs.zip')as prior:
  for name in ['v0.o','v1.o','task-manager.o','fields.tsv','policy-native.o']:assert prepared.extractfile(name).read()==baseline.extractfile(name).read()
  assert prepared.extractfile('munmap.o').read()==prior.read('build/multi/v1-f1.o')and prepared.extractfile('munmap-fields.tsv').read()==prior.read('canonical/__x64_sys_munmap/fields.tsv')
  versions=json.load(prepared.extractfile('versions.json'));assert len(versions)==6 and all([r['function']for r in v]==list(TIMERS)for v in versions)
  for index,v in enumerate(versions):assert v==[dict(function='__x64_sys_mmap',object='/v'+str(index%2)+'.o',fields='/fields.tsv'),dict(function='__x64_sys_munmap',object='/munmap.o',fields='/munmap-fields.tsv')]
  for arm in ARMS:
   for name in ['controller','v0.o','v1.o','task-manager.o','fields.tsv','munmap.o','munmap-fields.tsv','versions.json','observer.o']:assert prepared.extractfile(name).read()==guests.extractfile(f'guest/{arm}-guest/fs/{name}').read(),(arm,name)
 for arm in ARMS:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));sham=arm.startswith('sham');reverse=arm.endswith('reverse');observed=arm.startswith('observed');trials=1 if observed else 31
  assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==s['errors']==0 and s['sham']==sham and s['reverse']==reverse and s['observed']==observed and s['exports_per_view']==2 and s['clock']=='CLOCK_MONOTONIC'
  for when in ['before','after']:assert gzip.decompress((f/f'clock-{when}.gz').read_bytes()).strip()==b'tsc'
  command=json.loads(gzip.decompress((raw/f'{arm}-command.json.gz').read_bytes()));assert command['image_sha256']==IMAGE
  attempts.append(dict(stage='KVM',arm=arm,rc=0,pid=s['pid'],clock='CLOCK_MONOTONIC',actual_before='tsc',actual_after='tsc',image_sha256=IMAGE,kernel_version=gzip.decompress((f/'version.gz').read_bytes()).decode().strip(),scope='entry diagnostic only'if observed else'primary cost'))
  check=reuse.rows(f/'checks.csv.gz');samples=reuse.rows(f/'samples.csv.gz');aa=reuse.rows(f/'admissions.csv.gz');rr=reuse.rows(f/'requests.csv.gz');release=reuse.rows(f/'releases.csv.gz');actual=reuse.rows(f/'observed.csv.gz')
  assert all(r['passed']=='1'and r['actual']==r['expected']for r in check)
  assert len(samples)==36*trials and len(aa)==len(release)==12 and len(rr)==12
  assert len({r['target']for r in aa})==12 and all(r['load_rc']=='0'and int(r['view_fd'])>0 for r in aa)
  assert len({r['program_id']for r in aa})==12 and {r['program_id']for r in aa}=={r['program_id']for r in release}and all(r['released']=='1'for r in release)
  for r in samples:
   assert int(r['pid'])==s['pid']and r['cpu_before']==r['cpu_after']==r['unmap_cpu_before']==r['unmap_cpu_after']=='0'and r['maps_before']==r['maps_after']and int(r['maps_before'])>0
   assert int(r['maps_active'])==int(r['maps_before'])+1 and r['argument']==r['result']and r['errno']==r['content_errors']==r['unmap_rc']=='0'
   assert int(r['syscall_ns'])==int(r['end_ns'])-int(r['begin_ns'])>0 and int(r['unmap_ns'])==int(r['unmap_end_ns'])-int(r['unmap_begin_ns'])>0 and int(r['empty_ns'])>=0
   assert int(r['end_ns'])<int(r['unmap_begin_ns'])
   assert int(r['argument'])==0x4000000000+int(r['case'])*0x400000 and int(r['length'])==[12288,28672,2093056][int(r['case'])]and r['prot']=='3'and r['flags']=='1'and r['offset']=='0'
  labels={};local=[]
  for position in range(3):
   copy=2-position if reverse else position;order=[1,0]if bool(position%2)^reverse else[0,1];schedule=[-1,*order,-1]
   for form,label in enumerate(schedule):
    labels[(copy,form)]=label;version=-1 if sham else label;select=next(r for r in rr if int(r['position'])==position and int(r['form'])==form)
    assert int(select['copy'])==copy and int(select['version'])==version and select['rc']=='0'and int(select['wall_ns'])==int(select['end_ns'])-int(select['begin_ns'])>0
    expected=-1 if version<0 else int(next(r['view_fd']for r in aa if int(r['copy'])==copy and int(r['version'])==version));assert int(select['descriptor'])==expected
    for case in range(3):
     group=[r for r in samples if int(r['position'])==position and int(r['form'])==form and int(r['case'])==case];assert len(group)==trials and {int(r['trial'])for r in group}==set(range(trials))
     assert all(int(r['copy'])==copy and int(r['version'])==version and int(r['begin_ns'])>int(select['end_ns'])for r in group)
     if not observed:
      for function,timer in TIMERS.items():local.append(dict(arm=arm,function=function,position=position,copy=copy,form=form,label_version=label,actual_version=version,case=case,**dist([int(r[timer])for r in group])))
   for case in range(3):
    for trial in range(trials):
     four=[next(r for r in samples if int(r['position'])==position and int(r['case'])==case and int(r['trial'])==trial and int(r['form'])==form)for form in range(4)]
     assert all(tuple(r[k]for k in KEY)==tuple(four[0][k]for k in KEY)for r in four)
    matches.append(dict(arm=arm,copy=copy,case=case,trials=trials,forms=4,matched=True,keys=';'.join(KEY),scope='entry diagnostic'if observed else'primary cost'))
    if not observed:
     for function in TIMERS:
      ww=[r for r in local if r['position']==position and r['case']==case and r['function']==function];before=next(r['median_ns']for r in ww if r['form']==0);after=next(r['median_ns']for r in ww if r['form']==3)
      for label in [0,1]:
       value=next(r['median_ns']for r in ww if r['label_version']==label)
       contrasts.append(dict(arm=arm,function=function,copy=copy,position=position,case=case,label_version=label,actual_version=-1 if sham else label,native_before_median_ns=before,native_after_median_ns=after,measured_median_ns=value,delta_vs_native_before_ns=value-before,delta_vs_native_after_ns=value-after,delta_vs_native_mean_ns=value-(before+after)/2,ratio_to_native_mean=2*value/(before+after),scope='Whole successful syscall; native sham is not subtracted'))
  windows.extend(local)
  if not observed:
   for function,timer in TIMERS.items():
    for label in [-1,0,1]:
     group=[r for r in samples if labels[(int(r['copy']),int(r['form']))]==label]
     pooled.append(dict(arm=arm,function=function,label_version=label,actual_version=-1 if sham else label,**dist([int(r[timer])for r in group])))
     for case in range(3):by_size.append(dict(arm=arm,function=function,case=case,length=[12288,28672,2093056][case],label_version=label,actual_version=-1 if sham else label,**dist([int(r[timer])for r in group if int(r['case'])==case])))
  for copy in range(3):
   for version in range(2):
    for index,function in enumerate(TIMERS):
     receipt=[r for r in aa if int(r['copy'])==copy and int(r['version'])==version and r['function']==function];assert len(receipt)==1
     e=next(r for r in reuse.rows(f/f'v{2*copy+version}-f{index}.exports.csv.gz')if r['function']==function);assert int(e['address'])==int(receipt[0]['target'])
     exports.append(dict(arm=arm,copy=copy,version=version,**e))
  if observed:
   assert len(actual)==12 and len({r['slot']for r in actual})==12
   metadata=reuse.rows(f/'admission.csv.gz');assert len(metadata)==12
   for r in metadata:
    v=int(r['version']);function=r['function'];expected=sum(int(x['copy'])==v//2 and int(x['version'])==v%2 for x in samples)
    seen=[x for x in actual if x['slot']==r['slot']];assert len(seen)==1 and int(seen[0]['pid'])==s['pid']and int(seen[0]['calls'])==expected==3
    observations.append(dict(copy=v//2,version=v%2,function=function,pid=s['pid'],slot=r['slot'],expected=expected,actual=int(seen[0]['calls']),scope='separate instrumented diagnostic; no cost credit'))
  else:assert not actual
  reuse.write(out/f'{arm}-samples.csv',samples)
  for values,occurrences in Counter(tuple(r[k]for k in ['check','actual','expected','passed'])for r in check).items():grouped_checks.append(dict(arm=arm,**dict(zip(['check','actual','expected','passed'],values)),occurrences=occurrences))
  admissions.extend(dict(arm=arm,**r)for r in aa);selections.extend(dict(arm=arm,**r)for r in rr);releases.extend(dict(arm=arm,**r)for r in release)
  for version in [-1,0,1]:
   values=[int(r['wall_ns'])for r in rr if int(r['version'])==version]
   if values:latencies.append(dict(arm=arm,version=version,**dist(values),scope='Synchronous selection API; not ordinary-call cost or machine-wide pause'))
  counts['checks']+=len(check);counts['mappings']+=len(samples);counts['loaded_bodies']+=len(aa);counts['released_graphs']+=len(release)
  if observed:counts['observed_mappings']+=len(samples)
  else:
   counts['primary_mappings']+=len(samples);counts['primary_selected_compiled_mappings']+=sum(int(r['version'])>=0 for r in samples)
 ranges=[]
 for arm in ARMS[:-1]:
  for function in TIMERS:
   for version in [0,1]:
    ds=[r['delta_vs_native_mean_ns']for r in contrasts if r['arm']==arm and r['function']==function and r['label_version']==version];ranges.append(dict(arm=arm,function=function,label_version=version,strata=len(ds),minimum_delta_ns=min(ds),median_delta_ns=statistics.median(ds),maximum_delta_ns=max(ds)))
 build=json.loads(gzip.decompress((raw/'controller-build.json.gz').read_bytes()));assert build['rc']==0;attempts.insert(0,dict(stage='host-build',arm='all',rc=0))
 toolchain=json.loads(gzip.decompress((raw/'host-controller-toolchain.json.gz').read_bytes()));assert toolchain['rc']==0;reuse.write(out/'host-controller-toolchain.csv',[dict(tool='clang++-18',version=toolchain['stdout'].strip(),role=toolchain.get('scope','Controller compiler only; BPF objects retained from existing prepared archives'))])
 counts.update(kvm_boots=5,primary_boots=4,observed_boots=1,failed_checks=0,primary_syscall_timings=2*counts['primary_mappings'],observed_compiled_mmap_calls=sum(r['actual']for r in observations if r['function']=='__x64_sys_mmap'),observed_compiled_munmap_calls=sum(r['actual']for r in observations if r['function']=='__x64_sys_munmap'),new_whole_image_credit=0,new_agent_decisions=0)
 assert sum(r['occurrences']for r in grouped_checks)==counts['checks']
 for name,data in [('checks',grouped_checks),('windows',windows),('contrasts',contrasts),('pooled',pooled),('by-size',by_size),('signed-ranges',ranges),('input-matches',matches),('admissions',admissions),('exports',exports),('selections',selections),('selection-latency',latencies),('releases',releases),('attempts',attempts),('observed-entry',observations),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:reuse.write(out/(name+'.csv'),data)
 reuse.write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Both existing exports admit and release; no new original name','admissions.csv;exports.csv;observed-entry.csv','Checked native boundary; not an all-eBPF memory closure'),('overhead','Both ordinary syscall clocks have matching arguments/data/VMA/CPU strata and native shams','pooled.csv;contrasts.csv;input-matches.csv','Existing dispatch substrate in both arms; isolated binding price unmeasured'),('switching','Real two-export view selection and final release checked','selection-latency.csv;releases.csv','API time; no sampled machine pause'),('safety','Every allocation/data/resource/CPU check passes; separate probes enter both actual exports','checks.csv;observed-entry.csv','Finite warmed file mappings; native memory owner'),('usefulness','Already aligned inputs suppress retry benefit; earlier charged agent episodes remain separate','input-matches.csv;../task-agent-component/episode-comparisons.csv','No fresh keep decision or general workload benefit inferred')]])
 table='\n'.join(f"| {r['arm']} | {r['function'].removeprefix('__x64_sys_')} | {r['label_version']} | {r['median_ns']} | {r['p95_ns']} | {r['maximum_ns']} |"for r in pooled)
 signed='\n'.join(f"| {r['arm']} | {r['function'].removeprefix('__x64_sys_')} | {r['label_version']} | {r['minimum_delta_ns']:+.1f} | {r['maximum_delta_ns']:+.1f} |"for r in ranges)
 (out/'analysis.md').write_text(f'''# Matched ordinary mmap and munmap cost of a two-export component

Four uninstrumented real KVM boots compare Linux native, unchanged compiled and scalar-proposal compiled versions with one controller/image. Every one of six immutable views owns both real mmap and unchanged Linux-derived munmap graphs. Native-only sham boots load the same twelve graph inputs but select native for every label. Native-before/after windows bracket the counterbalanced original/proposal labels; three resident copies and reversed consumption retain placement/history variation. A separate fifth short boot supplies actual compiled entry witnesses; its timings never enter the cost tables. [Attempts](attempts.csv), [actual exports](exports.csv).

Every four-form trial matches PID, prealigned address, length (3/7/511 pages), protections, flags, fd, zero offset and before/active VMA counts. All data, CPU and VMA enumeration/checks are outside the two separate CLOCK_MONOTONIC brackets. Both first/last file pages are touched and the first restored before munmap timing; this is a warmed endpoint-touch workload rather than a full-mapping page sweep. Hardware-cache and page-table state are not measured or proven identical by matching these visible inputs. Each VMA adds exactly one map and restores the prior count after unmap. The scalar proposal leaves the already aligned arguments unchanged; every form performs one mmap and one munmap. Thus both ordinary successful syscall costs match semantic work. [Per-trial matches](input-matches.csv), all per-arm samples and [grouped check outcomes](checks.csv). Full ordered check rows remain compressed in raw. Native state still owns permissions, locks and lifetime validation.

| Boot | Syscall | Label (-1 native,0 original,1 proposal) | Median ns | p95 ns | Maximum ns |
|---|---|---:|---:|---:|---:|
{table}

Pooled values are descriptive. [Each mapped size](by-size.csv), [every copy/size cell](windows.csv), [both native brackets and signed contrasts](contrasts.csv) and [all signed ranges](signed-ranges.csv) retain regressions rather than selecting a best loaded copy. Delta is the measured label median minus its two native-neighbor medians' mean. No sham or empty-clock subtraction is applied.

| Boot | Syscall | Label | Minimum signed stratum delta ns | Maximum ns |
|---|---|---:|---:|---:|
{signed}

Both native and compiled phases already use the same 4ef task-entry substrate. These are whole successful mmap/munmap syscall costs through the existing checked native state boundary, not the cost of adding dispatch to upstream Linux or separated JIT/binding/native-callee prices. Munmap's unchanged source object is shared across original/proposal labels, but its separately loaded targets still have distinct placements. Equal/smaller pooled medians cannot price the selector at zero; native shams are different boot histories and no stationary noise model is inferred. This also does not causally measure the cost of adding munmap relative to [the older mmap-only cohort](../task-entry-identical/analysis.md).

All {counts['checks']:,} checks pass across {counts['mappings']:,} mappings, including {counts['primary_mappings']:,} primary mappings/{counts['primary_syscall_timings']:,} ordinary syscall clocks. All 60 graph instances admit and release. The separate observed boot executes {counts['observed_mappings']} mappings and records exactly **{counts['observed_compiled_mmap_calls']} compiled mmap and {counts['observed_compiled_munmap_calls']} compiled munmap calls**, covering every loaded version/copy/size. Native brackets contribute no target hits. [Observed counters](observed-entry.csv) match each view's checked jobs; probes and their objects detach before graph release. Probe timings stay only in their own raw/sample table. No new original name or agent keep decision is credited.

[Selection API latency](selection-latency.csv) remains separate from ordinary calls; no machine-wide pause is measured. [Charged agent component episodes](../task-agent-component/analysis.md) retain workload benefit, qualification/lifecycle cost and the refused episode's loss; this aligned-input control supplies no additional usefulness claim. [The earlier negative shared-mm reversed result](../task-agent-shared-mm/analysis.md) also remains. [Five research questions](research-questions.csv) preserve those scopes. Composition/startup/session cost is not amortized into these single-call prices.

All five boots use one frozen binary, existing image4ef3acb80f74 read in place,4CPUs/2GiB, checked CLOCK_MONOTONIC and TSC before/after, unchanged inherited2048-subprogram ceiling versus upstream256 and million-instruction limit. [Controller toolchain](host-controller-toolchain.csv) is recorded separately. Original/proposal/munmap bodies and field authority are retained objects, not newly rebuilt under the active census compiler. No new verifier, kernel, JIT, KOperation, budget, placeholder or canonical IR/BTF/image copy. Raw:`{raw.relative_to(ROOT)}/`:compressed full tables/serial, real verifier/JIT exports, exact build/commands and prepared/source/guest-launch input archives. Replay `run.py --prepare`, then `--state STATE --arm ARM` for each named arm; read with `report.py --raw RAW --out OUT`.
''')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  r=json.loads(gzip.decompress(receipt.read_bytes()));reuse.write(out/'retirement.csv',r['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit `'+r['result_commit']+'` was pushed, '+str(r['archives_compared'])+' archived build members matched. The completed owned build and older shared-mm full raw were removed after pushed analysis/CSV readback. [Retirements](retirement.csv) are allocated file bytes,not exclusive physical space freed. Latest component-episode/call-cost full raws,six minimal frozen replay inputs and active census remain.\n')
 return dict(counts)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()
