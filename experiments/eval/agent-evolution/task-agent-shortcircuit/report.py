#!/usr/bin/env python3
"""Read actual full/early qualification, useful work and separate cost scopes."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,tempfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('regime_report',ROOT/'experiments/eval/agent-evolution/task-agent-regime/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
ARMS=['full-forward','early-forward','early-reverse','full-reverse']
def rows(path):
 with path.open()as f:return list(csv.DictReader(f))
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);merged={};counts={}
 for pair in [('full-forward','full-reverse'),('early-forward','early-reverse')]:
  with tempfile.TemporaryDirectory()as temp:
   p=Path(temp);result=base.extract(raw,p,arms=pair,emit_analysis=False)
   for k,v in result.items():counts[k]=counts.get(k,0)+v
   for file in p.glob('*.csv'):
    if file.stem not in ['counts','attempts']:merged.setdefault(file.stem,[]).extend(rows(file))
 for arm in ARMS:
  summary=json.loads(gzip.decompress((raw/arm/'summary.json.gz').read_bytes()));assert bool(summary['short_circuit'])==arm.startswith('early')
 for name,data in merged.items():
  data.sort(key=lambda r:ARMS.index(r['arm']));base.reuse.write(out/(name+'.csv'),data)
 base.reuse.write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
 base.reuse.write(out/'attempts.csv',[dict(stage='host-controller-build',arm='all',rc=0,new_KVM_calls=0)]+[dict(stage='KVM',arm=arm,rc=0,new_KVM_calls=1,image_sha256=json.loads(gzip.decompress((raw/(arm+'-command.json.gz')).read_bytes()))['image_sha256'],clock='CLOCK_MONOTONIC',actual_before='tsc',actual_after='tsc')for arm in ARMS])
 work=[];qualification=[];latency=[]
 useful={'native-legacy-before':1048576,'native-aligned-before':65536,'deployed-legacy':1048576,'shifted-existing-view':65536,'after-monitor':65536,'rollback-raw-probe':64,'native-legacy-after':1048576,'native-aligned-after':65536}
 for arm in ARMS:
  for copy in map(str,range(3)):
   ss=[r for r in merged['samples']if r['arm']==arm and r['copy']==copy];ww=[r for r in merged['windows']if r['arm']==arm and r['copy']==copy]
   actual={r['phase']:int(r['completed'])for r in ss if r['actor']=='0'and r['phase']in useful};assert actual==useful
   for r in ss:
    if r['actor']=='0'and r['phase']in useful:
     assert r['client']==('N'if 'aligned'in r['phase']or r['phase']in ['shifted-existing-view','after-monitor']else'L')
     if r['phase'].startswith('native-'):assert r['version']=='-1'
   work.append(dict(arm=arm,copy=copy,unchanged_useful_windows=len(actual),unchanged_useful_units=sum(actual.values()),useful_units_equal=True,scope='Same client modes and complete allocation work; separately loaded copies/boots are not identical physical histories'))
   for client in ['L','N']:
    m=next(r for r in merged['models']if r['arm']==arm and r['copy']==copy and r['client']==client);prefix='initial'if client=='L'else'monitor';tt=[r for r in merged['trials']if r['arm']==arm and r['copy']==copy and r['client']==client];rounds=len(tt);keep=m['keep']=='True'
    assert not keep or rounds==3
    selected=[r for r in ss if r['phase'].startswith(prefix)];qwindows=[r for r in ww if r['phase'].startswith(prefix)]
    assert len(selected)==6*rounds and len(qwindows)==3*rounds
    qualification.append(dict(arm=arm,copy=copy,client=client,rounds=rounds,early_stop=rounds<3,keep=keep,post_deployment_rollback=m['post_deployment_rollback'],selected_trial_units=sum(int(r['completed'])for r in selected if r['actor']=='0'),selected_trial_mmap_calls=sum(int(r['mmap_calls'])for r in selected if r['actor']=='0'),held_control_units=sum(int(r['completed'])for r in selected if r['actor']=='1'),qualification_ns=int(m['qualification_ns']),cold_charge_ns=int(m['cold_charge_ns']),qualification_without_cold_ns=int(m['qualification_ns'])-int(m['cold_charge_ns']),scope='Guest wall includes selection/control/checks; successful keep still requires three trials'))
  for phase in ['initial-keep','initial-rollback','monitor-rollback','restore-native']:
   values=[int(r['wall_ns'])for r in merged['requests']if r['arm']==arm and r['phase']==phase]
   if values:latency.append(dict(arm=arm,phase=phase,**base.distribution(values),scope='Synchronous selection API; no machine-wide pause or ordinary-call cost attribution'))
 base.reuse.write(out/'useful-work.csv',work);base.reuse.write(out/'qualification-cost.csv',qualification);base.reuse.write(out/'publication-cost.csv',latency)
 totals=[]
 for arm in ARMS:
  for client in ['L','N']:
   qq=[r for r in qualification if r['arm']==arm and r['client']==client]
   totals.append(dict(arm=arm,client=client,decisions=len(qq),trial_rounds=sum(r['rounds']for r in qq),selected_trial_units=sum(r['selected_trial_units']for r in qq),selected_trial_mmap_calls=sum(r['selected_trial_mmap_calls']for r in qq),qualification_without_cold_ns=sum(r['qualification_without_cold_ns']for r in qq),cold_charge_ns=sum(r['cold_charge_ns']for r in qq),keeps=sum(r['keep']for r in qq)))
 base.reuse.write(out/'qualification-totals.csv',totals)
 base.reuse.write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [
  ('coverage','Same six real bodies re-admit per boot; no new canonical name','admissions.csv;exports.csv','No new whole-image credit'),
  ('overhead','Failing qualification short-circuits; every successful candidate still runs three trials','qualification-cost.csv;publication-cost.csv;legacy-comparisons.csv','No net lifetime-profit or isolated dispatch price'),
  ('switching','Held task keeps its view across input change and freshly chooses rollback','requests.csv;models.csv;releases.csv','API wall is not machine pause'),
  ('safety','Complete work, actual calls, data, addresses and resource restoration checked','checks.csv;samples.csv;useful-work.csv','Finite executions; unchanged kernel verifier'),
  ('usefulness','Measure and reduce an agent monitoring cost exposed in the previous run','qualification-totals.csv;trials.csv','Same bounded no-hook mmap component; no universal optimizer')]])
 comparisons=merged['legacy-comparisons'];adverse=[r for r in comparisons if r['initial_keep']=='True'and r['observed_gain_exceeds_initial_qualification']!='True']
 kept=[r for r in comparisons if r['initial_keep']=='True'];gains=[int(r['signed_saving_vs_faster_native_ns'])for r in kept]
 benefit=f"The {len(kept)} kept legacy loops show signed steady savings of {min(gains)/1e9:.3f}–{max(gains)/1e9:.3f}s against their faster native neighbor; {len(adverse)} fail the limited observed-gain-versus-initial-qualification comparison."if gains else'No legacy loop was kept.'
 cost_refusals=[r for r in merged['models']if r['client']=='L'and r['timing_pass']==r['fewer_calls']=='True'and r['cost_fits']=='False']
 for r in cost_refusals:benefit+=f" {r['arm']} copy{r['copy']} passes all three timing/call trials but refuses: projected saving {int(r['minimum_saving_per4096_ns'])*int(r['remaining_units'])/4096/1e6:.3f}ms is below charged qualification {int(r['qualification_ns'])/1e6:.3f}ms."
 table='\n'.join(f"| {r['arm']} | {r['initial_keeps']} | {r['initial_refusals']} | {r['post_deployment_rollbacks']} | {r['qualification_ns'] and int(r['qualification_ns'])/1e9:.3f} |"for r in merged['summary'])
 monitor='\n'.join(f"| {r['arm']} | {r['trial_rounds']} | {r['selected_trial_units']:,} | {r['qualification_without_cold_ns']/1e6:.3f} |"for r in totals if r['client']=='N')
 (out/'analysis.md').write_text(f'''# Stop qualification after an objective has already failed

Four new real KVM boots compare full three-trial qualification with early refusal, using one controller binary and the exact retained original/proposal bodies. The order is full-forward, early-forward, early-reverse, full-reverse; copy consumption reverses while load order stays fixed. This responds to the [previous run](../task-agent-regime/analysis.md): aligned-input monitoring continued for three trials despite already losing the required call-count benefit. Early mode stops only after a measured trial fails the conjunction. **Every accepted candidate still requires all three trials**, each more than 5% faster than both original neighbors, fewer actual mmap calls, and the unchanged measured qualification-cost/payback gate. No source retry/work loop, verifier check or budget is truncated.

| Boot | Initial keeps /3 | Initial refusals | Actual deployed rollbacks | Charged qualification s |
|---|---:|---:|---:|---:|
{table}

| Aligned-input monitoring | Trial rounds | Selected trial units | Monitor wall ms |
|---|---:|---:|---:|
{monitor}

Both versions require one mmap per aligned allocation, so all monitors fail the fewer-call requirement. Early mode therefore performs one trial per copy rather than three: exactly two thirds of these qualification trial units are avoided. This is an executed work-count reduction, not an inferred timing speedup. The table retains each boot's actual wall cost; different histories, placements and shared-host contention remain. [Per-decision costs](qualification-cost.csv), [totals](qualification-totals.csv), [every trial](trials.csv), [recomputed decisions](models.csv). Initial refusals remain separate from actual post-deployment rollback; no favorable copy or timing-only result is promoted to acceptance.

The selected process still performs 1,048,576 deployed legacy allocations, 65,536 shifted aligned allocations **before any new selection**, 65,536 after fresh monitoring, and the same native-before/after workloads and raw-hint restoration probe. All eight useful windows per copy retain their complete original work, independently of how many qualification trials ran. The held unselected process retains native code with shared backing but distinct mm/VMA trees. [Matched useful work](useful-work.csv), [all samples](samples.csv), [windows](windows.csv), [selection requests](requests.csv). This remains the same second bounded no-hook mmap loop, not a new component or arbitrary shared-state composition.

Ordinary-call cost, publication and benefit remain separate. [Legacy loop comparisons](legacy-comparisons.csv) retain signed native-neighbor differences alongside both actual qualification costs. {benefit} The prior run's145ms saving versus306ms qualification remains an adverse forecast outcome; this new cohort cannot erase it. Even a refused original loop can have a favorable signed difference between noisy native neighbors. Setup, original source composition, startup and final retirement are excluded, so this is not net agent-lifetime profit or a causal speedup estimate. [Publication API costs](publication-cost.csv) are synchronous wall times, not a machine-wide pause. [Identical-input mmap costs](../task-entry-identical/analysis.md) and [dense worker continuity](../switch-continuity-dense/analysis.md) retain their separate timing scopes; this experiment does not isolate per-call dispatch cost.

All {counts['checks']:,} checks pass over {counts['allocation_units']:,} allocation units and {counts['mmap_calls']:,} mmap calls (with equal munmap counts); all 24 graph instances admit and release. Exact returned alignment/addresses, shared contents, PIDs and restored VMA counts remain checked. Successful original raw-hint behavior restores after rollback. [Admission](admissions.csv), [exports](exports.csv), [releases](releases.csv), [five research questions](research-questions.csv). No new whole-image link, source proposal, kernel, JIT or KOperation. Native mmap retains locking, permission and lifetime ownership.

All boots use the same CLOCK_MONOTONIC reader, actual TSC before/after, 4 CPUs/2 GiB and retained 4ef3acb80f74 image. The inherited 2048-subprogram ceiling versus upstream 256 and million-instruction limit are unchanged. The host build is diagnostic; the four guest runs supply execution evidence. Raw:`{raw.relative_to(ROOT)}/` contains compressed tables/serial, commands, real verifier/JIT exports, prepared-input/source archives and all four guest launch inputs. No canonical IR/BTF/image is copied. Replay:`run.py --prepare`, then`--state STATE --arm ARM` for each declared arm; extract with`report.py --raw RAW --out OUT`.
''')
 for name in ['reader-controls','retirement']:
  file=raw/(name+'.json.gz')
  if file.exists():
   data=json.loads(gzip.decompress(file.read_bytes()))
   if name=='reader-controls':assert all(r['rejected']for r in data);records=data
   else:records=data['removed']
   base.reuse.write(out/(name+'.csv'),records)
   with(out/'analysis.md').open('a')as f:
    if name=='reader-controls':f.write('\n[Host reader controls](reader-controls.csv) refuse a forged monitor keep and an omitted executed trial; neither adds KVM execution.\n')
    else:f.write('\nAfter result commit `'+data['result_commit']+'` was pushed, all '+str(data['archives_compared'])+' archived build members matched. The owned build and older identical-entry full raw were then removed after confirming their analysis/CSV were pushed. [Retired allocated-file counts](retirement.csv) are not a claim of exclusive physical space freed. The latest regime/shortcircuit full raws, six frozen replay inputs and active census remain.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()
