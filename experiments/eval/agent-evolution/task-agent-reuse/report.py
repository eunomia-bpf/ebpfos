#!/usr/bin/env python3
"""Read cached pre-screening, local decisions and complete matched episode costs."""
from pathlib import Path
import argparse,csv,gzip,io,json,statistics,tarfile
ROOT=Path(__file__).resolve().parents[4]
def rows(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,data):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000,p
def extract(raw,out,arm="reuse",emit_analysis=True):
 out.mkdir(parents=True,exist_ok=True);f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert s['errors']==int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==0 and s['selected_pid']!=s['control_pid']and s['clock']=='CLOCK_MONOTONIC'
 for phase in ['before','after']:assert gzip.decompress((f/f'clock-{phase}.gz').read_bytes()).strip()==b'tsc'
 cmd=json.loads(gzip.decompress((raw/(arm+'-command.json.gz')).read_bytes()));assert cmd['image_sha256']=='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
 checks=rows(f/'checks.csv.gz');assert all(r['passed']=='1'and r['actual']==r['expected']for r in checks)
 samples=rows(f/'samples.csv.gz');windows=rows(f/'windows.csv.gz');requests=rows(f/'requests.csv.gz');admissions=rows(f/'admissions.csv.gz');episodes=rows(f/'episodes.csv.gz');releases=rows(f/'releases.csv.gz')
 assert len(samples)==54 and len(windows)==27 and len(episodes)==6 and len(admissions)==len(releases)==6 and len(requests)==21
 assert all(r['load_rc']=='0'and int(r['view_fd'])>0 for r in admissions)and len({r['target']for r in admissions})==6 and all(r['released']=='1'for r in releases)and {r['program_id']for r in admissions}=={r['program_id']for r in releases}
 for r in samples:
  assert int(r['pid'])==s['selected_pid'if r['actor']=='0'else'control_pid']and r['completed']==r['units']and r['errors']=='0'and r['maps_before']==r['maps_after']and int(r['maps_before'])>0 and int(r['duration_ns'])>0
  retry=int(r['units'])if r['version']!='1'else 0;assert int(r['retries'])==retry and int(r['mmap_calls'])==int(r['munmap_calls'])==int(r['units'])+retry
  if r['actor']=='1':assert r['version']=='-1'and r['units']=='64'
 for r in windows:
  assert int(r['wall_ns'])==int(r['end_ns'])-int(r['begin_ns'])>0
  selected=[x for x in samples if x['case']==r['case']and x['copy']==r['copy']and x['phase']==r['phase']and x['actor']=='0'];assert len(selected)==1 and selected[0]['units']==r['units']and selected[0]['version']==r['version']and int(selected[0]['duration_ns'])<int(r['wall_ns'])
 for r in requests:assert r['rc']=='0'and int(r['wall_ns'])==int(r['end_ns'])-int(r['begin_ns'])>0
 calibration=json.loads(gzip.decompress((raw/'calibration.json.gz').read_bytes()));assert calibration['failed_copy_excluded']and calibration['positive_timing_copies']==2
 order=[2,1,0]if s.get("reverse",False)else[0,1,2]
 assert [int(r["copy"])for r in episodes if r["case"]=="long"]==order
 results=[]
 for e in episodes:
  name=e['case'];copy=e['copy'];units=int(e['units']);short=name!='long';assert units==(65536 if short else 1048576)
  ww={r['phase']:r for r in windows if r['case']==name and r['copy']==copy};rr=[r for r in requests if r['case']==name and r['copy']==copy];ss={r['phase']:r for r in samples if r['case']==name and r['copy']==copy and r['actor']=='0'}
  assert int(e['prior_saving_ns'])==calibration['saving_ns']and int(e['prior_units'])==32768
  cost=calibration['estimated_refresh_ns']+(calibration['estimated_cold_ns']if name=='cold-short'or(name=='long'and int(copy)==order[0])else 0);assert int(e['prior_cost_ns'])==cost
  attempt=calibration['saving_ns']*units>cost*32768;assert bool(int(e['prefilter_attempt']))==attempt==(not short)
  before=int(ww['before-native']['wall_ns']);after=int(ww['after-native']['wall_ns']);assert int(e['before_wall_ns'])==before and int(e['after_wall_ns'])==after
  begin=int(e['episode_begin_ns']);end=int(e['episode_end_ns']);wall=int(e['episode_wall_ns']);assert wall==end-begin>0 and int(ww['before-native']['end_ns'])<begin and int(ww['after-native']['begin_ns'])>end
  assert begin<int(ww['chosen-work']['begin_ns'])<int(ww['chosen-work']['end_ns'])<end
  gain=qualified=0;keep=False
  if attempt:
   b,p,a=[int(ss[k]['duration_ns'])for k in ['local-before','local-proposal','local-after']];gain=max(0,min(b,a)-p);qualified=int(e['qualification_ns']);assert gain==int(e['minimum_local_saving_ns'])and int(e['local_units'])==4096
   # The local decision is between the final original window and its issued publication.
   decision=begin+qualified;publish=next(r for r in rr if r['phase']in ['keep','rollback']);assert int(ww['local-after']['end_ns'])<decision<int(publish['begin_ns'])
   keep=p*100<min(b,a)*95 and int(ss['local-proposal']['mmap_calls'])<int(ss['local-before']['mmap_calls'])and int(ss['local-proposal']['mmap_calls'])<int(ss['local-after']['mmap_calls'])and gain*units>qualified*4096
   assert int(publish['version'])==int(keep)
   if int(copy)==order[0]:assert begin<int(e['cohort_load_begin_ns'])<int(e['cohort_load_end_ns'])<int(ww['local-before']['begin_ns'])
  else:
   assert len(ww)==3 and int(e['qualification_ns'])==int(e['minimum_local_saving_ns'])==0
   assert not any(r['phase'].startswith('local')or r['phase']in ['keep','rollback']for r in rr)
   if name=='cold-short':assert int(e['cohort_load_begin_ns'])==int(e['cohort_load_end_ns'])==0 and not rr
  assert bool(int(e['local_keep']))==keep and int(ss['chosen-work']['version'])==(int(keep)if attempt else-1)
  results.append(dict(case=name,copy=copy,units=units,prefilter_attempt=attempt,local_keep=keep,qualification_ns=qualified,minimum_saving_per4096_ns=gain,episode_ns=wall,native_before_ns=before,native_after_ns=after,episode_over_native_mean=2*wall/(before+after),saving_against_min_native_ns=min(before,after)-wall,saving_against_mean_native_ns=(before+after)/2-wall,cohort_observed_load_ns=int(e['cohort_load_end_ns'])-int(e['cohort_load_begin_ns']),cohort_load_charged_ns=(int(e['cohort_load_end_ns'])-int(e['cohort_load_begin_ns']))if begin<int(e['cohort_load_begin_ns'])<int(e['cohort_load_end_ns'])<end else 0,scope='Matched same-task complete episode; prior calibration creation/startup excluded; fixed order and host interference remain'))
 exports=[]
 for c in range(3):
  for v in range(2):
   r=next(x for x in rows(f/f'copy{c}-version{v}.exports.csv.gz')if x['function']=='__x64_sys_mmap');exports.append(dict(copy=c,version=v,**r))
 with tarfile.open(raw/'prepared-inputs.tar.gz')as now,tarfile.open(ROOT/'results/wk-task-agent-20261017T100419Z/prepared-inputs.tar.gz')as original:
  for name in ['v0.o','v1.o','task-manager.o','fields.tsv','policy-native.o']:assert now.extractfile(name).read()==original.extractfile(name).read(),name
 long=[r for r in results if r['case']=='long'];short=[r for r in results if r['case']!='long'];counts=dict(kvm_boots=1,host_failed_builds=int((raw/'initial-controller-build.json.gz').exists()),checks=len(checks),failed_checks=0,loaded_real_bodies=6,released_graphs=6,selected_processes=1,held_native_controls=1,allocation_units=sum(int(r['completed'])for r in samples),mmap_calls=sum(int(r['mmap_calls'])for r in samples),short_tasks_skipping_qualification=len(short),long_local_keeps=sum(r['local_keep']for r in long),long_episodes_faster_than_both_native_neighbors=sum(r['saving_against_min_native_ns']>0 for r in long),long_episodes_slower_than_native_mean=sum(r['saving_against_mean_native_ns']<0 for r in long),summed_long_saving_against_min_native_ns=sum(r['saving_against_min_native_ns']for r in long),new_whole_image_credit=0)
 latency=[]
 for phase in sorted({r['phase']for r in requests}):
  data=[int(r['wall_ns'])for r in requests if r['phase']==phase];latency.append(dict(phase=phase,samples=len(data),minimum_ns=min(data),median_ns=statistics.median(data),maximum_ns=max(data),scope='Synchronous selection API only; not ordinary-call price or machine-wide pause'))
 corrected=json.loads(gzip.decompress((raw/'controller-build.json.gz').read_bytes()));assert corrected['rc']==0
 attempts=[]
 if(raw/'initial-controller-build.json.gz').exists():
  build=json.loads(gzip.decompress((raw/'initial-controller-build.json.gz').read_bytes()));assert build['rc']!=0 and 'conflicting types for' in build['stderr'];attempts.append(dict(stage='initial-host-build',rc=build['rc'],KVM=False,note='Nested main macro leaves duplicate entrypoint; no guest execution'))
 attempts.extend([dict(stage='corrected-host-build',rc=0,KVM=False,note='Explicit controller library mode'),dict(stage='reuse-KVM',rc=0,KVM=True,note='One actual four-CPU/2GiB run')])
 assert sum(r['cohort_load_charged_ns']for r in results)==results[-1]['cohort_observed_load_ns']>0
 for name,data in [('checks',checks),('samples',samples),('windows',windows),('requests',requests),('admissions',admissions),('exports',exports),('episodes',episodes),('episode-comparison',results),('releases',releases),('selection-latency',latency),('attempts',attempts),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),data)
 if not emit_analysis:return counts
 table='\n'.join(f"| {r['case']} | {r['copy']} | {r['prefilter_attempt']} | {r['local_keep']} | {r['episode_ns']/1e9:.3f} | {r['native_before_ns']/1e9:.3f}/{r['native_after_ns']/1e9:.3f} | {r['saving_against_min_native_ns']/1e6:.3f} |"for r in results)
 (out/'analysis.md').write_text(f'''# Reusing calibration before paying qualification

One real KVM run uses the prior mmap policy calibration to skip all three short tasks **before local qualification**. The cold short task finishes before any manager/body/view loading;two later short tasks reuse resident inputs without selecting a compiled view. Longer tasks re-admit the same real bodies and take a fresh local original/proposal/original sample before any keep. This addresses the [previous cost gate](../task-agent-payback/analysis.md),which rejected short deployments only after paying their qualification cost.

Prior calibration is deliberately imperfect:it takes the smaller positive rate from the two previous timing-qualified copies and excludes the third failed copy. The projected refresh budget divides the prior full qualification by24 to estimate one4096-unit trial rather than three32768-unit trials;the first attempt also includes the prior measured cold setup estimate. This is an estimated pre-screen,not a verifier verdict,automatic stale-data safety guarantee or measured new refresh cost. The agent keeps a longer task only if a new4096-unit original/proposal/original trial is more than5% faster than both original windows,uses fewer mmap calls and projects enough saving over the actual1,048,576 remaining units to repay its **new measured** episode preparation. Cached measurements cannot authorize execution:all six original/proposal graphs load through the real verifier again.

| Task | Copy | Attempt refresh | Keep after fresh sample | Complete agent episode s | Native before/after s | Saving vs faster native neighbor ms |
|---|---|---|---|---:|---:|---:|
{table}

The [episode comparison](episode-comparison.csv) retains every signed result;{counts['long_local_keeps']} of three longer tasks keep the proposal,and{counts['long_episodes_faster_than_both_native_neighbors']} episodes are shorter than both adjacent native baselines. {counts['long_episodes_slower_than_native_mean']} exceed their native-bracket mean. This is a finite matched observation,not causal compiler speedup or guaranteed future profitability. The first consumed long task keeps={long[0]['local_keep']} and has signed saving{long[0]['saving_against_min_native_ns']/1e6:.3f}ms against its faster native neighbor. Skipped short episodes retain signed savings{','.join(format(r['saving_against_min_native_ns']/1e6,'.3f')for r in short)}ms;native-bracket variation and favorable means do not establish a policy speedup when all those short windows stay native. Zero local qualification is directly observed;the foregone qualification is not re-executed on those same short tasks. The same selected PID/backing/input/address/content/VMA checks hold across native-before,complete-agent-episode,native-after. Order stays fixed;shared-host interference,cache history and future drift remain. Rejected proposals and adverse episode tails are not dropped.

Complete episode timing uses checked CLOCK_MONOTONIC and includes pre-screening,actual local qualification,selection,full client work/checks/output and native restoration. Loading the entire six-body cohort is inside the first long episode;closing all views/manager and observing graph release is inside the last. Intermediate tasks reuse those resident objects,so one cold charge and one teardown charge are retained rather than omitted or multiplied per task. Native baseline windows include the same complete client work/check/output and one64-unit held native-control probe;local refresh also includes its native-control probes. [All windows](windows.csv), [all workload samples](samples.csv), [selections](requests.csv). The old calibration's creation/composition/native profiling,KVM startup and shared backing/process setup before the first baseline remain excluded;this is a reuse scenario,not full agent-lifetime net profit. The pre-screen can miss useful tasks and relies on a planned horizon;only the measured horizons are executed here.

All{counts['checks']:,} checks pass across{counts['allocation_units']:,} allocation units and{counts['mmap_calls']:,} actual mmap calls with equal munmaps. A held unselected process always takes the original two-mmap retry path while selected proposal calls need one;both preserve exact aligned contents and no retained VMAs. All six loaded graphs release after native restoration. [Counts](counts.csv), [admission/export receipts](admissions.csv), [releases](releases.csv). This is the same ordinary no-hook `__x64_sys_mmap` agent loop;the demonstration count stays two and new whole-image coverage is zero. Native allocation/locking/state ownership remains below the checked boundary;general mixed-state/asynchronous/layout composition is open.

[Selection latency](selection-latency.csv) stays separate from ordinary-call cost and machine-wide pause. The [matched operation-cost](../task-placement/analysis.md), [native-path control](../native-entry-cost/analysis.md) and [dense worker observations](../switch-continuity-dense/analysis.md) retain those different scopes. No empty bracket/native-control subtraction supplies an isolated dispatch price.

Raw:`{raw.relative_to(ROOT)}/`:exact derived objects/source/controller/calibration,build/QEMU commands,serial,real verifier/JIT/exports and full CSVs. Image4ef3acb80f74 is read in place with4 CPUs/2GiB and actualTSC before/after. Inherited2048-subprogram ceiling versus upstream256 and million-instruction budget remain unchanged. No new kernel/verifier/JIT/KOperation or canonical copies. The initial study retained a host-only nested-main-macro failure;explicit library mode repairs that fixture. A corrected replay need not reproduce that historical failure. [All actual attempts](attempts.csv) distinguish any retained build failure from the one KVM run. Replay:`run.py --prepare`,then`--state STATE`;this reader`--raw RAW --out OUT`.
''')
 write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Same six real bodies re-admit; no new image names','admissions.csv;exports.csv','No whole-module or closed-image claim'),('overhead','Complete agent/native episode brackets plus separate selection API','episode-comparison.csv;selection-latency.csv','Prior calibration creation/startup excluded; no isolated call price'),('switching','Selected view keeps or rolls back; skipped tasks avoid qualification; all graphs release','episodes.csv;requests.csv;releases.csv','Existing task-entry route; not arbitrary asynchronous propagation'),('safety','Exact data/alignment/call/resource checks with actual verifier admission','checks.csv;samples.csv','Native owner remains; no new mixed-state proof'),('usefulness','Cached pre-screen precedes cold loading; local refresh and complete longer episodes measured','episode-comparison.csv','Imperfect selected calibration; fixed order/interference/future uncertainty retained')]])
 controls=raw/'reader-controls.json.gz'
 if controls.exists():
  data=json.loads(gzip.decompress(controls.read_bytes()));assert len(data)==2 and all(r['rejected']for r in data);write(out/'reader-controls.csv',data)
  with(out/'analysis.md').open('a')as f:f.write('\nTwo host [reader controls](reader-controls.csv) falsify a final keep or omit the cold-load interval from the episode;both reject extraction. They test receipt readback,not extra KVM execution.\n')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retired=json.loads(gzip.decompress(receipt.read_bytes()));write(out/'retirements.csv',retired['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`'+retired['result_commit']+'` was pushed,the owned build and older pushed holdout raw payloads were retired after archive/readback checks. [Retirements](retirements.csv) retain allocation counts. Latest payback/reuse full raws,six older frozen replay inputs,borrowed images/SDK and the active census remain;no canonical input removed.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()
