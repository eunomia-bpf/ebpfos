#!/usr/bin/env python3
"""Read cold-inclusive task horizons without amortizing a refused first proposal."""
from pathlib import Path
import argparse,gzip,importlib.util,json,tarfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('demand',ROOT/'experiments/eval/agent-evolution/task-agent-demand/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
rows=base.rows;write=base.write
PRIMARY=['demand-short-forward','demand-long-forward','demand-long-reverse','demand-short-reverse'];ARMS=PRIMARY+['observed'];HORIZONS={a:(2097152 if '-long-'in a else 524288)for a in ARMS}
def extract(raw,out):
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));assert plan['horizons']==HORIZONS;clock_ready=[]
 with tarfile.open(raw/'guest-launch-inputs.tar.gz')as t:
  for arm in ARMS:
   s=json.loads(gzip.decompress((raw/arm/'summary.json.gz').read_bytes()));assert s['legacy_units']==HORIZONS[arm]and s['demand_admission']
   order='observed'if arm=='observed'else arm.rsplit('-',1)[1];init=t.extractfile('guest/'+arm+'-guest/fs/init').read();assert f'/controller {order} demand {HORIZONS[arm]} >'.encode()in init
   repaired=b'controller skipped:'in init;wait=raw/arm/'clock-wait-seconds.gz';nominal=int(gzip.decompress(wait.read_bytes()))if wait.exists()else''
   if repaired:assert isinstance(nominal,int)and 0<=nominal<=60
   else:assert arm=='demand-short-forward'
   clocks=[gzip.decompress((raw/arm/('clock-'+side+'.gz')).read_bytes()).strip().decode()for side in ['before','after']];assert clocks==['tsc','tsc']
   clock_ready.append(dict(arm=arm,clock_before=clocks[0],clock_after=clocks[1],skip_unless_ready=repaired,nominal_one_second_waits=nominal,scope='Startup readiness only; nominal sleeps are not an elapsed-time measurement; startup excluded'))
 counts=base.extract(raw,out,primary_arms=PRIMARY);totals=rows(out/'episode-totals.csv');comparisons=rows(out/'episode-comparisons.csv');models=rows(out/'models.csv');loads=rows(out/'admission-totals.csv');data=[]
 write(out/'clock-readiness.csv',clock_ready)
 for arm in PRIMARY:
  n=HORIZONS[arm];tt=next(x for x in totals if x['arm']==arm);load=next(x for x in loads if x['arm']==arm);cc=[x for x in comparisons if x['arm']==arm];mm=[x for x in models if x['arm']==arm]
  assert all(int(x['matched_units'])==n+131136 for x in cc)and all(int(x['remaining_units'])==(n if x['client']=='L'else 65536)for x in mm)
  data.append(dict(arm=arm,legacy_units_per_episode=n,aligned_units_per_episode=131072,raw_probe_units_per_episode=64,matched_total_units_per_episode=n+131136,initial_keeps=int(tt['initial_keeps']),post_deployment_rollbacks=int(tt['post_deployment_rollbacks']),positive_signed_episodes=int(tt['positive_signed_episodes']),sum_signed_saving_ns=int(tt['sum_signed_saving_vs_faster_native_ns']),cold_ns=int(load['pre_episode_cold_ns']),admission_inside_qualification_ns=int(load['admission_ns']),initial_qualification_ns=sum(int(x['qualification_ns'])for x in mm if x['client']=='L'),monitor_qualification_ns=sum(int(x['qualification_ns'])for x in mm if x['client']=='N'),scope='Actual horizons, decisions and fully charged signed sums; no cross-boot noise subtraction'))
 write(out/'horizon-work.csv',data)
 forecasts=[]
 for c in comparisons:
  d=next(x for x in models if x['arm']==c['arm']and x['copy']==c['copy']and x['client']=='L');projected=int(d['minimum_saving_per4096_ns'])*int(d['remaining_units'])
  forecasts.append(dict(arm=c['arm'],copy=c['copy'],legacy_units=HORIZONS[c['arm']],initial_keep=c['initial_keep'],local_cost_fits=d['cost_fits'],projected_legacy_saving_numerator_ns=projected,projection_denominator=4096,charged_initial_qualification_ns=int(d['qualification_ns']),projected_margin_after_qualification_ns=projected/4096-int(d['qualification_ns']),signed_full_episode_saving_ns=int(c['signed_saving_vs_faster_native_ns']),full_episode_positive=int(c['signed_saving_vs_faster_native_ns'])>0,native_before_ns=int(c['native_before_ns']),native_after_ns=int(c['native_after_ns']),scope='Local legacy projection versus observed complete charged episode; later monitoring and history differ; no causal prediction proof'))
 write(out/'forecast-outcomes.csv',forecasts)
 misses=[r for r in forecasts if r['initial_keep']in ['True','1']and not r['full_episode_positive']];counts['kept_episodes_without_positive_complete_saving']=len(misses);write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
 miss_text=(str(len(misses))+' kept episodes have nonpositive complete signed differences;the worst is '+f"{min(r['signed_full_episode_saving_ns']for r in misses)/1e6:.3f}"+'ms.')if misses else'No kept episode has a nonpositive complete signed difference in these observations.'
 questions=[('coverage','Same two original exports; actual chosen-task witnesses; zero new names','observed-entry.csv;admissions.csv;exports.csv','No new coverage epoch or all-eBPF closure'),('overhead','All live profile/compose-delivery/admission/qualification/monitor/restore/retire costs retained','cost-components.csv;live-arrival.csv','Installed tools, startup and common setup excluded; no isolated call price'),('switching','Per-task original/proposal views and restore on the same live kernel/PID','requests.csv;sharing.csv','Sequential shared-mm work; no machine-wide pause bound'),('safety','Normal verifier and real metadata; equal useful work, bytes, addresses, retries and release checked','native-work-matches.csv;checks.csv;releases.csv','Fixed scalar policy/native memory owner; finite inputs, no arbitrary shared-state proof'),('usefulness','Only requested horizon differs; all first refusals and signed outcomes remain','horizon-work.csv;models.csv;episode-comparisons.csv','Sequential shared-host boots; fixed observation-to-template heuristic, not general search or causal/lifetime profit')]
 write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in questions])
 table='\n'.join(f"| {r['arm']} | {r['legacy_units_per_episode']:,} | {r['initial_keeps']}/3 | {r['post_deployment_rollbacks']} | {r['positive_signed_episodes']}/3 | {r['cold_ns']/1e9:.3f} | {r['sum_signed_saving_ns']/1e9:+.3f} |"for r in data)
 (out/'analysis.md').write_text(f'''# Task horizon with live proposal and verification costs

Raw: `{raw.relative_to(ROOT)}/`. Five real KVM boots use one controller and unchanged4ef3acb80f74 kernel,4 CPUs/2GiB,one guest CLOCK_MONOTONIC reader and binary serial delivery. Four uninstrumented primaries run short-forward,long-forward,long-reverse,short-reverse;one short observed boot measures actual entries separately. This continues the [negative on-demand result](../task-agent-demand/analysis.md),not a new component demonstration. The common controller takes an explicit requested legacy horizon;defaults remain1,048,576. Here short=524,288 and long=2,097,152 allocation units. Its userspace alarm allows360s for the longer completed work;QEMU timeout480s. Kernel/verifier budgets do not change. The [prepared launch and summary](horizon-work.csv) must agree with the recorded plan and exact initial guest command. Every native and agent useful window is independently checked against that horizon.

| Boot | Legacy units/episode | Keeps | Later rollbacks | Positive episodes | Charged cold s | Signed sum vs faster native s |
|---|---:|---:|---:|---:|---:|---:|
{table}

The only experimental input changed between short and long labels is requested useful legacy work and the corresponding remaining-work input to the unchanged decision rule. All arms use demand admission:four actual graphs at the beginning of each copy qualification,twelve eventually loaded. Every native-before/agent/native-after episode on the same selected task completes that arm's legacy units,two65,536-unit aligned jobs and a64-unit raw probe. Each accepted proposal must still pass all three4096-unit original/proposal/original trials by>5% against both neighbors,make fewer actual mmap calls,and project remaining saving above measured qualification. Early refusal only follows a failed conjunct. After the useful legacy job,the input changes while the view stays selected;actual aligned trials then cause rollback. [Every native work match](native-work-matches.csv),[trials](trials.csv),[recomputed decisions](models.csv),[signed copies](episode-comparisons.csv). First refusals and negative differences stay charged and are never redistributed across longer or successful copies. Both native neighbors and their history variation remain;different copy consumption order and sequential shared-host boots do not establish a causal or reliable future benefit.

Native4096-unit profile observations trigger fresh source-template composition only after boot. Actual proposal bytes arrive in the same live kernel/PID and equal the newly compiled artifact;the proposal is absent from initial guest filesystems. [Native profile](native-profile.csv),[fresh compilation commands](live-compilation.csv),[arrival/wait](live-arrival.csv). This is a fixed observation-to-scalar-template heuristic,not LLM search. The original Linux-derived mmap body changes only its pure hint policy;munmap retains its unchanged Linux-derived body. Both independently verified exports switch together through immutable per-task views. Native callees remain checked boundaries;this is not an all-eBPF mm closure or arbitrary data-layout migration.

[Forecast and outcomes](forecast-outcomes.csv) retain each local remaining-legacy projection,its qualification charge,actual keep and complete signed outcome. The local forecast prices the initial qualification;it does not predict later monitoring cost or eliminate native-history variation. A positive local margin therefore supplies no proof of positive complete-episode or future profit.

{miss_text} Per-boot signed sums do not hide those individual outcomes.

All actual profile/preparation,host composition/transfer wait and manager setup are charged once to the first copy. Every demand load stays inside its initial qualification and agent wall;[admission placement](admission-placement.csv) checks0→4→8→12 graphs and exact chronology. [Cost components](cost-components.csv) split admission out of qualification without adding a second charge. All useful work,monitoring,selections,checks/reporting and restore stay inside the agent wall. Final retirement is charged once to the last copy. Native oracle windows,installed compiler/harness builds,startup and common backing/CLONE_VM setup remain excluded. Host command times are nested in the guest wait and never added across clocks. [Phase scope](phase-scope.csv),[independent raw sum](raw-readback.csv). Thus signed observations are cold-inclusive guest episode comparisons,not agent-lifetime profit.

All {counts['checks']:,} checks pass;all {counts['released_graphs']} real graphs release. Primary and diagnostic jobs complete {counts['allocation_units']:,} allocation units,plus {counts['native_profile_units']:,} native profile units. The held native control shares actual CLONE_VM state but retains its own PID/group,stack and descriptor table;its raw-syscall-only body has no direct libc calls or FS/GS operands. Shared private-marker identity,backing bytes,addresses,retries and restored VMA counts are checked. [Sharing](sharing.csv),[raw worker](raw-control-code.csv),[all functional samples](samples.csv),[real metadata](exports.csv). These sequential finite checks do not prove concurrent mm compatibility or arbitrary policy correctness;native Linux owns permissions,locking and lifetime.

The separate demand probe boot observes960 compiled mmap+960 compiled munmap calls across all twelve exact selected-PID slots,zero native-control hits. It restores native selection before loader work,then releases every graph. [Observed requests](observed-requests.csv),[entry witnesses](observed-entry.csv),[diagnostic checks](observed-checks.csv),[releases](observed-releases.csv). Its instrumented durations enter no primary benefit table. Duplicate and outside-range requests refuse without adding graphs. Original demonstration count stays two,total memory-component exports two,and distinct link gains zero.

[Five research questions](research-questions.csv) retain separate claims. [Matched ordinary-call costs](../task-component-cost/analysis.md) and [switching progress tails](../task-switch-matrix/analysis.md) stay separate from these workload outcomes. [Selection API duration](publication-cost.csv) gives no machine-wide pause bound;whole syscalls give no isolated binding price. No new kernel,verifier,JIT,KOperation or code cache. Inherited2048 subprograms versus upstream256 and million processed instructions stay disclosed and unchanged. Raw stores compressed tables,serial,commands,normal verifier metadata and source/prepared/initial-guest/derived-arrival archives;no canonical IR/BTF/image copy. Replay`run.py --prepare`,all five`--state STATE --arm ARM`,then`report.py --raw RAW --out OUT`.
''')
 for name in ['reader-controls','reader-backward-readback']:
  p=raw/(name+'.json.gz')
  if p.exists():
   r=json.loads(gzip.decompress(p.read_bytes()));write(out/(name+'.csv'),r if isinstance(r,list)else[r])
   with(out/'analysis.md').open('a')as f:f.write('\n[Host '+name+']('+name+'.csv) retain extraction diagnostics;no new KVM calls.\n')
 p=raw/'attempts/long-forward-clock-mismatch/attempt.json.gz'
 if p.exists():
  r=json.loads(gzip.decompress(p.read_bytes()));assert r['timing_excluded']and r['clock_before']=='tsc-early'and r['clock_after']=='tsc';write(out/'excluded-attempts.csv',[r])
  counts.update(excluded_kvm_boots=1,total_kvm_attempts=counts['kvm_boots']+1,excluded_functional_checks=r['functional_checks'],excluded_released_graphs=r['released_graphs']);write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
  with(out/'analysis.md').open('a')as f:f.write('\n[An additional real KVM attempt](excluded-attempts.csv) completed '+str(r['functional_checks'])+' functional checks and12 releases,but clock readbacks changed tsc-early→tsc;its timing enters no comparison. Commands,serial,outputs,arrival and initial source remain under attempts/long-forward-clock-mismatch/. The old ten-second startup wait fell through;the generic launcher now waits up to60 seconds and skips the controller unless actual tsc is recorded. Final readback remains strict. The retained successful short-forward boot used the original startup script;remaining boots use the repaired readiness rule. Startup is excluded,configuration and verifier budgets unchanged;neither startup variation nor this repair supplies causal performance attribution. Five included boots plus one excluded attempt are six real KVM attempts.\n')
 p=raw/'retirement.json.gz'
 if p.exists():
  r=json.loads(gzip.decompress(p.read_bytes()));write(out/'retirement.csv',r['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter pushed result`'+r['result_commit']+'`,'+str(r['archives_compared'])+' archived members matched;the completed own build and older transport full raw were removed after analysis/CSV readback. [Allocated-file retirements](retirement.csv) are not net physical bytes freed. Latest demand/cold-horizon full raws,six minimal replay inputs and active census remain.\n')
 p=raw/'post-retirement-readback.json.gz'
 if p.exists():
  r=json.loads(gzip.decompress(p.read_bytes()));write(out/'retirement-readback.csv',[r])
  with(out/'analysis.md').open('a')as f:f.write('\n[Post-retirement readback](retirement-readback.csv) reproduces both retained CSV sets with deleted paths absent;no new KVM calls.\n')
 p=raw/'reader-repair.json.gz'
 if p.exists():
  r=json.loads(gzip.decompress(p.read_bytes()));write(out/'reader-repair.csv',[r])
  with(out/'analysis.md').open('a')as f:f.write('\n[Reader/publication repair](reader-repair.csv):a base-reader KeyError in a renamed retained-study field initially stopped final extraction,but dependent publication still ran and cleanup commit'+r['bad_cleanup_commit']+' briefly contained an intermediate analysis. This corrected final horizon analysis restores the verified result;all'+str(r['original_result_CSVs_byte_identical'])+' original result CSVs and'+str(r['retained_demand_CSVs_byte_identical'])+' retained-demand generated CSVs are byte-identical. Raw initial failure and base source remain compressed. No new KVM or changed measurement.\n')
 return counts
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
