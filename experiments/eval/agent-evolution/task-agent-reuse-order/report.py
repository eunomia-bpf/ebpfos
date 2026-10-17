#!/usr/bin/env python3
"""Compare two boot-local copy orders while preserving every episode and loss."""
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,importlib.util,json,statistics,tarfile,tempfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('reuse',ROOT/'experiments/eval/agent-evolution/task-agent-reuse/report.py');reuse=importlib.util.module_from_spec(spec);spec.loader.exec_module(reuse)
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);tables=defaultdict(list);arm_counts={};summaries=[];positions=[]
 with tarfile.open(raw/'prepared-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guests:
  for arm in ['forward','reverse']:
   for name in ['controller','v0.o','v1.o','task-manager.o','fields.tsv','calibration.txt']:
    assert guests.extractfile(f'guest/{arm}-guest/fs/{name}').read()==prepared.extractfile(name).read(),(arm,name)
 for arm in ['forward','reverse']:
  summary=json.loads(gzip.decompress((raw/arm/'summary.json.gz').read_bytes()));assert bool(summary['reverse'])==(arm=='reverse')
  with tempfile.TemporaryDirectory(prefix='wk-order-extract-')as tmp:
   frame=Path(tmp);counts=reuse.extract(raw,frame,arm=arm,emit_analysis=False);arm_counts[arm]=counts
   for p in frame.glob('*.csv'):
    if p.name in ['attempts.csv','retirements.csv']:continue
    tables[p.name].extend(dict(arm=arm,**r)for r in csv.DictReader(p.open()))
   episodes=list(csv.DictReader((frame/'episode-comparison.csv').open()));long=[r for r in episodes if r['case']=='long'];assert len(long)==3
   for i,r in enumerate(long):positions.append(dict(arm=arm,position=i,copy=r['copy'],local_keep=r['local_keep'],episode_ns=int(r['episode_ns']),native_before_ns=int(r['native_before_ns']),native_after_ns=int(r['native_after_ns']),saving_against_min_native_ns=int(r['saving_against_min_native_ns']),saving_against_mean_native_ns=float(r['saving_against_mean_native_ns']),cold_load_charged_ns=int(r['cohort_load_charged_ns']),episode_over_native_mean=float(r['episode_over_native_mean']),scope='Fresh boot and loaded graph instances; copy denotes load-order index, not the same physical address across boots'))
   summaries.append(dict(arm=arm,copy_order='0;1;2'if arm=='forward'else'2;1;0',long_keeps=counts['long_local_keeps'],long_faster_than_both=counts['long_episodes_faster_than_both_native_neighbors'],long_slower_than_native_mean=counts['long_episodes_slower_than_native_mean'],signed_long_saving_against_min_native_ns=counts['summed_long_saving_against_min_native_ns'],checks=counts['checks'],allocation_units=counts['allocation_units'],short_tasks_skipped=counts['short_tasks_skipping_qualification'],loaded=counts['loaded_real_bodies'],released=counts['released_graphs']))
 for name,data in tables.items():reuse.write(out/name,data)
 reuse.write(out/'positions.csv',positions);reuse.write(out/'summary.csv',summaries)
 by_copy=[]
 for copy in ['0','1','2']:
  f=next(r for r in positions if r['arm']=='forward'and r['copy']==copy);r=next(r for r in positions if r['arm']=='reverse'and r['copy']==copy)
  by_copy.append(dict(copy=copy,forward_position=f['position'],reverse_position=r['position'],forward_keep=f['local_keep'],reverse_keep=r['local_keep'],forward_signed_saving_ns=f['saving_against_min_native_ns'],reverse_signed_saving_ns=r['saving_against_min_native_ns'],keep_changes=f['local_keep']!=r['local_keep'],benefit_sign_changes=(f['saving_against_min_native_ns']>0)!=(r['saving_against_min_native_ns']>0),scope='Descriptive copy-index comparison; different boots/addresses/histories prevent causal copy or ordering attribution'))
 reuse.write(out/'copy-comparison.csv',by_copy)
 build=json.loads(gzip.decompress((raw/'controller-build.json.gz').read_bytes()));assert build['rc']==0
 reuse.write(out/'attempts.csv',[dict(stage='shared-host-controller-build',arm='both',rc=0,KVM=False),dict(stage='KVM',arm='forward',rc=0,KVM=True),dict(stage='KVM',arm='reverse',rc=0,KVM=True)])
 counts=dict(kvm_boots=2,controller_builds=1,checks=sum(x['checks']for x in arm_counts.values()),failed_checks=0,allocation_units=sum(x['allocation_units']for x in arm_counts.values()),mmap_calls=sum(x['mmap_calls']for x in arm_counts.values()),loaded_real_bodies=12,released_graphs=12,short_tasks_skipping_qualification=6,long_keeps=sum(x['long_local_keeps']for x in arm_counts.values()),long_episodes_faster_than_both_native_neighbors=sum(x['long_episodes_faster_than_both_native_neighbors']for x in arm_counts.values()),long_episodes_slower_than_native_mean=sum(x['long_episodes_slower_than_native_mean']for x in arm_counts.values()),copy_indices_with_changed_keep=sum(r['keep_changes']for r in by_copy),copy_indices_with_changed_benefit_sign=sum(r['benefit_sign_changes']for r in by_copy),summed_long_saving_against_min_native_ns=sum(x['summed_long_saving_against_min_native_ns']for x in arm_counts.values()),new_whole_image_credit=0)
 reuse.write(out/'aggregate-counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
 reuse.write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Twelve real graph instances re-admit; zero new image names','admissions.csv;exports.csv','Same no-hook component; no module/closure claim'),('overhead','Same binary and logical inputs with complete episode/native brackets','episode-comparison.csv;selection-latency.csv','Prior calibration/startup excluded; no isolated call price'),('switching','Copy usage reverses; cold and retirement costs follow position','positions.csv;requests.csv;releases.csv','Existing task-root route; no arbitrary asynchronous propagation'),('safety','Data/alignment/resource/call counts preserved and every graph released','checks.csv;samples.csv','Native allocation owner retained; no new mixed-state proof'),('usefulness','Every signed full-episode result retained by arm and copy index','summary.csv;copy-comparison.csv','Separate boots/addresses; fixed baseline/episode order and host/history effects remain')]])
 table='\n'.join(f"| {r['arm']} | {r['position']} | {r['copy']} | {r['local_keep']} | {r['episode_ns']/1e9:.3f} | {r['native_before_ns']/1e9:.3f}/{r['native_after_ns']/1e9:.3f} | {r['saving_against_min_native_ns']/1e6:.3f} |"for r in positions)
 (out/'analysis.md').write_text(f'''# Forward and reverse copy order for the complete agent episode

Two new real KVM boots use **one identical controller binary,calibration,original/proposal objects and execution image**. Forward consumes loaded copies0→1→2;reverse consumes2→1→0. Both still load the graphs in0→1→2 order,so this reverses which loaded copy pays the cold first position and which pays final retirement. Every complete agent episode remains bracketed by native-before/native-after windows on the same held selected process. This tests the [earlier single-order result](../task-agent-reuse/analysis.md);it does not reuse that boot as a new control.

| Boot | Position | Loaded-copy index | Fresh decision keeps | Complete episode s | Native before/after s | Saving vs faster native neighbor ms |
|---|---:|---:|---|---:|---:|---:|
{table}

Across both boots,{counts['long_keeps']} of six long tasks keep after fresh local samples;{counts['long_episodes_faster_than_both_native_neighbors']} episodes beat both native neighbors and{counts['long_episodes_slower_than_native_mean']} exceed their bracket mean. All signed values remain in [positions](positions.csv) and [per-arm summaries](summary.csv). Copy-index keep decisions change in{counts['copy_indices_with_changed_keep']} of three pairs;observed full-episode benefit signs change in{counts['copy_indices_with_changed_benefit_sign']}. [Copy comparison](copy-comparison.csv) is descriptive:these are separate boots and loaded addresses,not the same physical JIT instance. Reversing the order alone cannot attribute a change to code placement,history or host contention. Both per-arm totals and adverse individual windows remain;no pooled speedup may hide a losing boot.

All six short tasks skip local qualification. In each boot the cold short finishes before any manager/body/view load;two warm shorts make no compiled-view selection. Native-only short tails remain in [all episode comparisons](episode-comparison.csv),not promoted as a cost improvement from a favorable mean. Prior calibration remains the same optimistic two-positive-copy estimate,excluding a failed earlier copy;refresh and cold budgets are estimates. Long tasks must freshly sample original/proposal/original4096-unit windows,pass the more-than5% margin and lower actual call count,then project enough saving over the actual1,048,576 remaining units to repay **new measured** qualification. The prior cannot substitute for real verification or a new local decision. All12 original/proposal graph instances admit and release.

Complete agent episodes include pre-screening,actual cohort loading for the first consumed long copy,local checking,selection,complete allocation work/check/output and native restoration. Final cohort closure/release observations are inside the last long episode. Only the first position pays cold loading;only the last pays teardown. Native baselines include the same client work/check/output and64-unit held native control. Prior calibration creation,host source composition/profiling,KVM startup and shared backing/process setup remain outside the brackets. This is a reuse scenario,not net lifetime profit or a general reliable forecast. Baseline/agent/baseline order remains fixed,so order/history and shared-host drift are still limits. [All windows](windows.csv), [all workload samples](samples.csv), [issued selections](requests.csv).

Both use checked CLOCK_MONOTONIC;actual guest source staysTSC with4 CPUs/2GiB. The image is4ef3acb80f74,read in place. The reader compares both actual guest controller/object/calibration inputs with the prepared archive before accepting the same-binary claim. [Selection API latencies](selection-latency.csv) remain separate from ordinary-call price and machine-wide pause. [Matched call-cost controls](../task-placement/analysis.md), [native-path controls](../native-entry-cost/analysis.md) and [dense switching observations](../switch-continuity-dense/analysis.md) retain those distinct scopes;this experiment changes neither ordinary-call code nor the kernel.

This remains the unchanged legacy client that retries an unaligned hint. A prealigned native client already needs one mmap per allocation;the [original stronger-native comparison](../task-agent/analysis.md) refused all six candidates under its fewer-call objective. These episodes do not establish an advantage over that stronger client or a production application.

All{counts['checks']:,} checks pass across{counts['allocation_units']:,} allocation units and{counts['mmap_calls']:,} actual mmap calls with equal munmaps. One selected process and one held native control survive throughout each boot;selected proposals use one mmap per aligned allocation,native/original paths need two,preserving exact backing contents and VMA counts. [Aggregate counts](aggregate-counts.csv), [admissions/exports](admissions.csv), [releases](releases.csv), [five research questions](research-questions.csv). This remains the same bounded no-hook mmap policy-template loop;the demonstration count stays two and new whole-image coverage is zero. General shared-state/asynchronous/layout composition remains open.

Raw:`{raw.relative_to(ROOT)}/`:exact prepared/controller/source/calibration/guest inputs,build/QEMU commands,serial,real verifier/JIT/exports and complete CSVs. No new verifier/JIT/kernel/KOperation,placeholder or canonical copy. Inherited2048-subprogram ceiling versus upstream256 and million-instruction limit stay unchanged. [run.py](run.py) `--prepare`,then`--state STATE` and`--state STATE --reverse`;this reader`--raw RAW --out OUT`. The retained [nested-main build failure](../../../../docs/lessons/nested-controller-main-macros.md) belongs to the earlier study,not these two successful boots.
''')
 controls=raw/'reader-controls.json.gz'
 if controls.exists():
  data=json.loads(gzip.decompress(controls.read_bytes()));assert len(data)==2 and all(r['rejected']for r in data);reuse.write(out/'reader-controls.csv',data)
  with(out/'analysis.md').open('a')as f:f.write('\nTwo host [readback controls](reader-controls.csv) alter a reverse-arm order label or one actual guest-controller byte;both reject extraction. These check the measurement comparison,not additional KVM execution or verifier safety.\n')
 lifecycle=raw/'posthoc-retirement-controls.json.gz'
 if lifecycle.exists():
  data=json.loads(gzip.decompress(lifecycle.read_bytes()));assert [r['rc']for r in data]==[1,0]and all(r['committed_CSVs_equal']and not r['retired_raw_recreated']and r['new_KVM_calls']==0 for r in data);reuse.write(out/'posthoc-retirement-controls.csv',data)
  with(out/'analysis.md').open('a')as f:f.write('\nThe host-only posthoc qualification reader initially tried to archive itself into the already retired holdout raw path. Making that optional source copy conditional restores CSV-only replay without creating old evidence directories;all original CSV bytes remain identical. [Lifecycle controls](posthoc-retirement-controls.csv) add no KVM claims.\n')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retired=json.loads(gzip.decompress(receipt.read_bytes()));reuse.write(out/'retirements.csv',retired['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`'+retired['result_commit']+'` was pushed,the completed owned build and older payback raw payloads were retired after archive/readback checks. [Retirements](retirements.csv) preserve allocation counts;latest reuse/reuse-order full raws,six frozen replay inputs,borrowed images/SDK and the sole census remain.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()
