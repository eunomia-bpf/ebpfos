#!/usr/bin/env python3
"""Read every identical-input syscall, signed copy contrast and native sham."""
from pathlib import Path
from collections import defaultdict
import argparse,gzip,importlib.util,json,statistics,tarfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('reuse',ROOT/'experiments/eval/agent-evolution/task-agent-reuse/report.py');reuse=importlib.util.module_from_spec(spec);spec.loader.exec_module(reuse)
ARMS=['active-forward','sham-forward','sham-reverse','active-reverse']
IMAGE='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
KEY=['pid','argument','length','prot','flags','backing_fd','offset','maps_before']
def dist(values):
 v=sorted(values);assert v
 return dict(samples=len(v),minimum_ns=v[0],median_ns=statistics.median(v),p95_ns=v[min(len(v)-1,int(.95*len(v)))],maximum_ns=v[-1])
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);windows=[];contrasts=[];pooled=[];attempts=[];admissions=[];exports=[];selections=[];latencies=[];releases=[];counts=defaultdict(int);matches=[]
 with tarfile.open(raw/'prepared-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guest:
  for arm in ARMS:
   for name in ['controller','v0.o','v1.o','task-manager.o','fields.tsv']:
    assert prepared.extractfile(name).read()==guest.extractfile(f'guest/{arm}-guest/fs/{name}').read(),(arm,name)
 for arm in ARMS:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));sham=arm.startswith('sham');reverse=arm.endswith('reverse')
  assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==s['errors']==0 and s['sham']==sham and s['reverse']==reverse and s['clock']=='CLOCK_MONOTONIC'
  for when in ['before','after']:assert gzip.decompress((f/f'clock-{when}.gz').read_bytes()).strip()==b'tsc'
  command=json.loads(gzip.decompress((raw/f'{arm}-command.json.gz').read_bytes()));assert command['image_sha256']==IMAGE
  attempts.append(dict(stage='KVM',arm=arm,rc=0,pid=s['pid'],clock='CLOCK_MONOTONIC',actual_before='tsc',actual_after='tsc',image_sha256=IMAGE,version=gzip.decompress((f/'version.gz').read_bytes()).decode().strip()))
  check=reuse.rows(f/'checks.csv.gz');samples=reuse.rows(f/'samples.csv.gz');aa=reuse.rows(f/'admissions.csv.gz');rr=reuse.rows(f/'requests.csv.gz');release=reuse.rows(f/'releases.csv.gz')
  assert all(r['passed']=='1'and r['actual']==r['expected']for r in check)
  assert len(samples)==1116 and len(aa)==len(release)==6 and len(rr)==12
  assert len({r['target']for r in aa})==6 and all(r['load_rc']=='0'and int(r['view_fd'])>0 for r in aa)
  assert {r['program_id']for r in aa}=={r['program_id']for r in release}and all(r['released']=='1'for r in release)
  for r in samples:
   assert int(r['pid'])==s['pid']and r['cpu_before']==r['cpu_after']=='0'and r['maps_before']==r['maps_after']and int(r['maps_before'])>0
   assert int(r['maps_active'])==int(r['maps_before'])+1 and r['argument']==r['result']and r['errno']==r['content_errors']==r['unmap_rc']=='0'
   assert int(r['syscall_ns'])==int(r['end_ns'])-int(r['begin_ns'])>0 and int(r['unmap_ns'])>0 and int(r['empty_ns'])>=0
   assert int(r['argument'])==0x4000000000+int(r['case'])*0x400000 and int(r['length'])==[12288,28672,2093056][int(r['case'])]and r['prot']=='3'and r['flags']=='1'and r['offset']=='0'
  for position in range(3):
   copy=2-position if reverse else position;order=[1,0]if bool(position%2)^reverse else[0,1];schedule=[-1,*order,-1]
   for form,label in enumerate(schedule):
    version=-1 if sham else label;select=next(r for r in rr if int(r['position'])==position and int(r['form'])==form)
    assert int(select['copy'])==copy and int(select['version'])==version and select['rc']=='0'and int(select['wall_ns'])==int(select['end_ns'])-int(select['begin_ns'])>0
    expected=-1 if version<0 else int(next(r['view_fd']for r in aa if int(r['copy'])==copy and int(r['version'])==version));assert int(select['descriptor'])==expected
    for case in range(3):
     group=[r for r in samples if int(r['position'])==position and int(r['form'])==form and int(r['case'])==case];assert len(group)==31 and {int(r['trial'])for r in group}==set(range(31))
     assert all(int(r['copy'])==copy and int(r['version'])==version and int(r['begin_ns'])>int(select['end_ns'])for r in group)
     windows.append(dict(arm=arm,position=position,copy=copy,form=form,label_version=label,actual_version=version,case=case,**dist([int(r['syscall_ns'])for r in group])))
   for case in range(3):
    for trial in range(31):
     four=[next(r for r in samples if int(r['position'])==position and int(r['case'])==case and int(r['trial'])==trial and int(r['form'])==form)for form in range(4)]
     assert all(tuple(r[k]for k in KEY)==tuple(four[0][k]for k in KEY)for r in four)
    matches.append(dict(arm=arm,copy=copy,case=case,trials=31,forms=4,matched=True,keys=';'.join(KEY)))
    ww=[r for r in windows if r['arm']==arm and r['position']==position and r['case']==case];before=next(r['median_ns']for r in ww if r['form']==0);after=next(r['median_ns']for r in ww if r['form']==3)
    for label in [0,1]:
     measured=next(r['median_ns']for r in ww if r['label_version']==label)
     contrasts.append(dict(arm=arm,copy=copy,position=position,case=case,label_version=label,actual_version=-1 if sham else label,native_before_median_ns=before,native_after_median_ns=after,measured_median_ns=measured,delta_vs_native_before_ns=measured-before,delta_vs_native_after_ns=measured-after,delta_vs_native_mean_ns=measured-(before+after)/2,scope='Whole successful mmap syscall; native sham is not subtracted'))
  for label in [-1,0,1]:
   group=[r for r in samples if (int(r['form'])in [0,3]if label<0 else int(r['form'])in [1,2]and int(r['form'])==next(x['form']for x in windows if x['arm']==arm and x['position']==int(r['position'])and x['label_version']==label))]
   pooled.append(dict(arm=arm,label_version=label,actual_version=-1 if sham else label,**dist([int(r['syscall_ns'])for r in group])))
  for c in range(3):
   for v in range(2):
    e=next(r for r in reuse.rows(f/f'copy{c}-version{v}.exports.csv.gz')if r['function']=='__x64_sys_mmap');receipt=next(r for r in aa if int(r['copy'])==c and int(r['version'])==v);assert int(e['address'])==int(receipt['target'])
    exports.append(dict(arm=arm,copy=c,version=v,**e))
  for name,data in [('checks',check),('samples',samples)]:reuse.write(out/f'{arm}-{name}.csv',data)
  admissions.extend(dict(arm=arm,**r)for r in aa);selections.extend(dict(arm=arm,**r)for r in rr);releases.extend(dict(arm=arm,**r)for r in release)
  for version in [-1,0,1]:
   v=[int(r['wall_ns'])for r in rr if int(r['version'])==version]
   if v:latencies.append(dict(arm=arm,version=version,**dist(v),scope='Synchronous task selection only; not ordinary-call cost or machine-wide pause'))
  counts['checks']+=len(check);counts['mmap_calls']+=len(samples);counts['compiled_calls']+=sum(int(r['version'])>=0 for r in samples);counts['loaded_bodies']+=len(aa);counts['released_graphs']+=len(release)
 counts.update(kvm_boots=4,failed_checks=0,new_whole_image_credit=0)
 build=json.loads(gzip.decompress((raw/'controller-build.json.gz').read_bytes()));assert build['rc']==0
 attempts.insert(0,dict(stage='host-build',arm='all',rc=0))
 if(raw/'initial-controller-build.json.gz').exists():
  failed=json.loads(gzip.decompress((raw/'initial-controller-build.json.gz').read_bytes()));assert failed['rc']!=0 and 'agent_payback.h' in failed['stderr'];attempts.insert(0,dict(stage='initial-host-build-missing-transitive-header',arm='none',rc=failed['rc']))
 ranges=[]
 for arm in ARMS:
  for version in [0,1]:
   ds=[r['delta_vs_native_mean_ns']for r in contrasts if r['arm']==arm and r['label_version']==version];ranges.append(dict(arm=arm,label_version=version,strata=len(ds),minimum_delta_ns=min(ds),median_delta_ns=statistics.median(ds),maximum_delta_ns=max(ds)))
 for name,data in [('windows',windows),('contrasts',contrasts),('pooled',pooled),('signed-ranges',ranges),('input-matches',matches),('admissions',admissions),('exports',exports),('selections',selections),('selection-latency',latencies),('releases',releases),('attempts',attempts),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:reuse.write(out/(name+'.csv'),data)
 reuse.write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Same source root; 24 graph instances; no new image names','admissions.csv;exports.csv','Checked native closure; no all-eBPF closure credit'),('overhead','Identical syscall arguments and effects for native/original/proposal; all signed strata retained','pooled.csv;contrasts.csv;input-matches.csv','Whole syscall on existing substrate; not isolated binding cost'),('switching','Active and native-sham selections measured separately; all graphs release','selection-latency.csv;releases.csv','API wall time, not machine-wide pause'),('safety','Exact addresses, data, CPU and VMA checks pass after real admission','*-checks.csv;*-samples.csv','Finite warmed mappings; native owner retained'),('usefulness','Aligned input suppresses retry-removal benefit by construction','input-matches.csv','No new agent keep decision or application benefit')]])
 table='\n'.join(f"| {r['arm']} | {r['label_version']} | {r['actual_version']} | {r['samples']} | {r['median_ns']} | {r['p95_ns']} | {r['maximum_ns']} |"for r in pooled)
 signed='; '.join(f"{r['arm']} v{r['label_version']} {r['minimum_delta_ns']:+.1f}..{r['maximum_delta_ns']:+.1f}ns"for r in ranges)
 (out/'analysis.md').write_text(f'''# PoC8: identical-input native, original and proposed mmap entry cost

Four new real KVM boots use one controller and the same six resident graph inputs. Active schedules select Linux native, unchanged compiled source and the scalar hint proposal at the ordinary `__x64_sys_mmap` entry. Native-sham schedules load the same six bodies/views but select native for every label. Forward/reverse schedules reverse consumption of loaded copies and alternate original/proposal order; native windows bracket both compiled labels. This closes the unequal-input/computation gap in [the earlier policy-plus-mapping cost](../task-placement/analysis.md). No component-specific test hook, source-call observer or userspace policy computation is inside the timer.

All versions receive exactly the same already aligned address, length, protection, flags, backing descriptor and zero offset, with the same caller PID and pre-call VMA count within each stratum. The pure proposal leaves that address unchanged. It therefore changes neither the result nor the number of mmap calls in this control. Three lengths (3/7/511 pages) and31 trials per form/copy produce{counts['mmap_calls']:,} successful mmap calls;{counts['compiled_calls']:,} are selected compiled entries in active boots. [Input matches](input-matches.csv) validate every four-form trial, rather than comparing a prepared native argument with a changed compiled argument. Page materialization, expected argument computation, byte checks, mmap enumeration, output and munmap are outside the ordinary mmap syscall clock. The same warmed backing is reused; this is not cold allocation or complete client-work cost.

| Boot | Label (-1 native,0 original,1 proposal) | Actual selected version | Calls | Median ns | p95 ns | Maximum ns |
|---|---:|---:|---:|---:|---:|---:|
{table}

Pooled medians are descriptive; [all copy/size windows](windows.csv), [signed native brackets](contrasts.csv) and every raw sample stay authoritative. Compiled/sham-label minus native-bracket-mean stratum ranges:{signed}. No best-copy selection, sham subtraction, clock-cost subtraction or confidence interval turns those observations into an isolated framework price. The two sham boots expose chronology/host variation without executing a compiled target. They are separate boots/addresses and do not establish a stationary noise model. All tails and both native neighbors remain visible. Empty brackets are in the per-arm sample CSVs.

Both native and compiled phases already run RT's task-dispatch kernel. Thus this is whole successful syscall cost for an unchanged compiled wrapper or extra scalar computation through the checked native allocation boundary, not the cost of adding dispatch to unmodified Linux, nor a separated JIT/binding/native-boundary price. Six exports per boot have distinct real JIT targets and task selections name those graphs; unchanged original execution has no semantic marker, and this uninstrumented study adds no new sampled real-entry name. The [earlier native-only kernel comparison](../native-entry-cost/analysis.md) remains a different bundle comparison. [Selection API latencies](selection-latency.csv), cold load/export and view-publication intervals in [admissions](admissions.csv), and per-sample munmap durations remain separate. API latency is not machine-wide pause; [dense continuity](../switch-continuity-dense/analysis.md) supplies separate sampled-progress observations.

All{counts['checks']:,} checks pass;24/24 graph instances release. Exact return addresses, shared bytes and VMA counts match. The native stateful mmap owner still supplies permission, locking and lifetime handling. No new verifier/JIT/kernel/KOperation, placeholder, budget or full-source compiler change; original/proposal objects are retained from the [actual native-profile composition](../task-agent/analysis.md), not rebuilt under current census rules. This is a control on the existing second no-hook function loop, not another component demonstration or new whole-image admission. It establishes no fresh keep decision or general application benefit; [complete agent episodes](../task-agent-reuse-order/analysis.md) retain workload benefit and adverse first-task costs separately. [Five research questions](research-questions.csv).

Raw:`{raw.relative_to(ROOT)}/`:one exact source/controller/objects archive, real KVM commands/serial, verifier/JIT exports and full per-arm CSVs. All boots use image4ef3acb80f74 read in place,4CPUs/2GiB, checked CLOCK_MONOTONIC and actual TSC before/after. Inherited2048-subprogram ceiling versus upstream256 and million-instruction limit remain unchanged. No canonical IR/BTF/image is copied. The retained initial host build failed on a missing transitive `agent_payback.h`;the corrected frozen source includes it. That failed build ran no KVM guest. [Attempts](attempts.csv). Replay:`run.py --prepare`,then`--state STATE --arm ARM` for each of the four named arms;read with`report.py --raw RAW --out OUT`.
''')
 publication=raw/'publication-index.json.gz'
 if publication.exists():
  data=json.loads(gzip.decompress(publication.read_bytes()));assert data['rows'][0]['cached_size']==0 and data['rows'][1]['cached_size']>0
  reuse.write(out/'publication-index.csv',data['rows'])
  with(out/'analysis.md').open('a')as f:f.write('\nThe first private-index publication was stopped before changing HEAD while it waited on file data. A metadata-only replay reproduces the existing zero-stat-cache trap from `read-tree HEAD`;copying the shared cached index and holding its lock publishes only the selected files/lesson paragraph. [Index metadata](publication-index.csv) adds no KVM or timing result. Foreign lesson edits remain in the working tree.\n')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retired=json.loads(gzip.decompress(receipt.read_bytes()));reuse.write(out/'retirements.csv',retired['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`'+retired['result_commit']+'` was pushed,the completed build and older full reuse raw were retired after archived inputs and pushed extracts matched. [Retirements](retirements.csv) record allocated regular-file counts;the latest reuse-order/identical-entry full raws and active census remain.\n')
 return dict(counts)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()
