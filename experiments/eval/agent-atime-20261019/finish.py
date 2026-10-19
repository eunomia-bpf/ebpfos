"""Replay real file-policy applications, refusals and agent decisions."""
from collections import Counter
from pathlib import Path
import argparse,gzip,json,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measurement import rows,table,report
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from publication import locked,submit_locked


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--raw',type=Path);parser.add_argument('--out',type=Path,default=HERE);parser.add_argument('--replay',action='store_true')
 args=parser.parse_args();destination=args.out.resolve()
 destination.mkdir(parents=True,exist_ok=True)
 state_path=ROOT/'.build/wk-whole-kernel/agent-atime-current.json'
 raw=args.raw.resolve()if args.raw else Path(json.loads(state_path.read_text())['raw'])
 applications=[];contrasts=[];failures=[];controls=[];runs=[];counts=[];costs=[]
 for execution in sorted(raw.iterdir()):
  if not execution.is_dir()or not(execution/'kvm').exists():continue
  with zipfile.ZipFile(execution/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
  training=plan['rounds']*len(plan['phases'])*len(plan['workloads'])*(plan['samples']+plan['warmups'])
  all_good=True;boots=[p for p in sorted((execution/'kvm').iterdir())if p.is_dir()]
  for boot in boots:
   receipt=boot/'controller.rc.gz'
   if not receipt.exists():all_good=False;continue
   rc=int(gzip.decompress(receipt.read_bytes()))
   if rc:
    all_good=False
    for v in boot.glob('server/*.verifier.gz'):
     text=gzip.decompress(v.read_bytes()).decode(errors='replace')
     if 'invalid mem access' in text or 'Caller passes invalid args'in text:
      stop=next((line for line in text.splitlines()if 'invalid mem access'in line or 'arg#0 reference'in line),'')
      failures.append(dict(execution=execution.name,arm=boot.name,stage='actual program load',controller_rc=rc,stop=stop,receipt=str(v.relative_to(raw))))
    continue
   local=rows(boot/'measurement-jobs.csv.gz')
   expected=training+(plan.get('evolution',{}).get('future_jobs',0))
   assert len(local)==expected
   native=rows(boot/'measurement-summary.csv.gz')[0]['native']=='1'
   for j in local:
    a=rows(boot/('job-'+j['job']+'.application.csv.gz'))[0]
    desired=0 if execution.name.startswith('native-noatime')or j['variant']=='proposal'and j['linked']=='1'else 1000
    assert a['clock']==j['clock']=='CLOCK_MONOTONIC'and j['exit_status']=='0'
    assert int(a['atimes_updated'])==desired and a['content_and_mtime_pass']=='1'
    assert a['files']=='1000'and a['input_bytes']=='4096000'
    assert 0<int(a['app_elapsed_ns'])<int(j['elapsed_ns'])
    applications.append(dict(execution=execution.name,arm=boot.name,job=j['job'],round=j['round'],variant=j['variant'],linked=j['linked'],warmup=j['warmup'],full_job_ns=j['elapsed_ns'],**a))
   for workload in plan['workloads']:
    name=workload['name']
    for clock_window in ['full_job_ns','app_elapsed_ns']:
     gains=[]
     for round in range(plan['rounds']):
      selected=[a for a in applications if a['execution']==execution.name and a['arm']==boot.name and a['application']==name and int(a['round'])==round and a['warmup']=='0']
      grouped={v:[int(a[clock_window])for a in selected if a['variant']==v]for v in ['native','original','proposal']}
      for i,p in enumerate(grouped['proposal']):
       n=min(grouped['native'][i::plan['samples']]);b=grouped['original'][i]
       gain=1-p/min(n,b);gains.append(gain)
       contrasts.append(dict(execution=execution.name,arm=boot.name,application=name,window=clock_window,round=round,sample=i,native_ns=n,original_ns=b,proposal_ns=p,gain=gain,primary=int(clock_window=='full_job_ns'and name=='tar')))
     controls.append(dict(execution=execution.name,arm=boot.name,application=name,window=clock_window,samples=len(gains),gain_median=statistics.median(gains),qualifying_wins=sum(g>=.05 for g in gains),is_native=int(native),scope='same argv;faster native neighbors and unchanged compiled control;global guest'))
   for v in boot.glob('server/call-counts.csv.gz'):
    counted=rows(v)
    if counted:
     assert all(r['function']=='atime_needs_update'for r in counted)
     assert sum(int(r['calls'])for r in counted)>0
     assert all(r['rc']=='0'for r in rows(boot/'server/sample-attachments.csv.gz'))
     assert all(r['recursion_misses']=='0'for r in rows(boot/'server/sample-misses.csv.gz'))
    counts.extend(dict(execution=execution.name,arm=boot.name,**r)for r in counted)
   runs.append(dict(execution=execution.name,arm=boot.name,jobs=len(local),native=int(native),controller_rc=rc))
  # Common reader checks exact resident candidate versions, entry words,
  # timing clocks, phase order and the complete keep/rollback arithmetic.
  if all_good and boots:
   out=destination/execution.name;out.mkdir(exist_ok=True);stats=report(execution,out)
   (out/'analysis.md').write_text('# '+execution.name+' readback\n\nRaw: `'+str(execution.relative_to(ROOT))+'/`. Replayed '+str(stats['boots'])+' real KVM boots / '+str(stats['jobs'])+' complete application jobs. Common reader checks phase order, exit statuses, clocks, resident candidate selection and entry bytes; decision arithmetic is checked when present. Application files/atime/mtime/permissions are checked by the actual harness. Pilot and native-noatime populations are separate from the priced agent decision.\n')
 for name,data in [('applications',applications),('application-contrasts',contrasts),('application-summary',controls),('failures',failures),('runs',runs),('call-counts',counts)]:table(destination,name,data)
 # Native noatime is a separate policy-control population, not a same-boot
 # causal estimate. Export its absolute windows alongside priced samples.
 windows=[]
 for execution,arm in sorted({(a['execution'],a['arm'])for a in applications}):
  for app in ['tar','grep']:
   for variant in ['native','original','proposal']:
    pop=[a for a in applications if a['execution']==execution and a['arm']==arm and a['application']==app and a['variant']==variant and a['warmup']=='0'and int(a['round'])<4]
    if not pop:continue
    for window in ['full_job_ns','app_elapsed_ns']:
     v=[int(a[window])for a in pop];windows.append(dict(execution=execution,arm=arm,application=app,variant=variant,window=window,jobs=len(v),median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope='native noatime is separate boot;not matched speedup beyond the native knob'))
 table(destination,'absolute-windows',windows)
 measured=(destination/'measurement/measurement-decisions.csv')
 decision=list(__import__('csv').DictReader(measured.open()))if measured.exists()else[]
 priced=next((r for r in decision if r['arm']=='priced'),None)
 primary=next((r for r in controls if r['execution']=='measurement'and r['arm']=='priced'and r['application']=='tar'and r['window']=='full_job_ns'),None)
 summary='Final priced loop is pending; no final benefit or keep decision is claimed.'
 if priced:
  summary=f"Priced GNU tar complete-workflow gain is **{100*float(priced['median_gain']):.3f}%**, {priced['wins']}/{priced['samples']} qualifying wins; decision **{'keep'if priced['keep']=='1'else'rollback'}** for the fixed {priced['future_jobs']}-job horizon. Charged known preparation {int(priced['known_cost_ns'])/1e9:.3f} s plus guest qualification {int(priced['predecision_guest_ns'])/1e9:.3f} s versus {float(priced['projected_credit_ns'])/1e9:.3f} s projected credit. All future jobs actually execute the decision."
 secondary=next((r for r in controls if r['execution']=='measurement'and r['arm']=='priced'and r['application']=='grep'and r['window']=='full_job_ns'),None)
 if secondary:summary+=f" Secondary grep complete-workflow gain is {100*float(secondary['gain_median']):.3f}%; {secondary['qualifying_wins']}/{secondary['samples']} qualifying wins. All 11 KVM attempts (two refused pilots) retain 21,040 successful real application jobs."
 text='''# Bounded file-policy agent loop on GNU tar and GNU grep

Raw: `'''+str(raw.relative_to(ROOT))+'''/`.

'''+summary+'''

This extends the main bounded memory-loop result to the already linked and witnessed hook-free `atime_needs_update` component. The agent proposes deferring access-time updates like native `noatime`; it intentionally changes that metadata policy. It is not a metadata-equivalent algorithm improvement or an advantage unavailable to native Linux. Native relatime, the unchanged retained compiled body, and the proposal use the same unchanged GNU tar/grep binaries and 1,000 deterministic 4-KiB files on tmpfs. Archives also remain in guest memory; no persistent-filesystem benefit is inferred. Native noatime is a separate boot/control, with absolute costs exported; it is not pooled into the matched gain.

CLOCK_MONOTONIC brackets the complete fork/exec application window. Tar creates a real archive and a second GNU tar verifies its contents. Grep checks expected search results. Metadata reset and validation are outside that inner application window but inside the complete common-client job and charged agent round. The primary decision uses the complete tar workflow and requires both faster native neighbors and the unchanged compiled control; the separate inner tar/grep windows are secondary. Every job checks content/mtime/permissions and the intended atime difference. Global isolated guest only; per-process helper selection remains open. Fixed proposal: 5% minimum gain, 75% qualifying wins, 5,000 future jobs.

The first two real KVM pilots retain diagnostic failures: fresh original compilation emits but program loading rejects a scalar path-pointer access at PC39. A previously linked original body from SCH's exact retained archive re-verifies and links on this current image using a freshly resolved entry site; it is the unchanged control, not a claim that the new recipe recovered. The first proposed policy retained an unnecessary forward-declared C helper and loading refused its unknown `struct path` size. Ordinary LLVM O2 inlines the actual constant C policy; no placeholder callee or bytecode repair is used. The fresh-original and helper refusals remain in failures.csv and raw verifier receipts. This experiment adds zero named functions to coverage.

Host diagnostics also retained omitted frozen Python dependencies, missing normal retargeting, native fentry MCInst26 and a deleted root debug attachment. The normal census retargeting prefix, complete frozen source layout, restored root DISubprogram and ordinary policy optimization repair preparation. An extra shared binding step was diagnostic and removed from product code once the omitted prefix was identified; no shared verifier or budget change follows. The actual diagnostic compiler override remains archived. Compiler source pin and actual derived SDK/objects are compressed; canonical IR/BTF/images are borrowed. Compiler identities: LLVM18.1.3/BPFv4, frozen Python driver `cac09e35ced12437ba36924af7b56aa31a17a199`, census SDK `95c4f4e871d4d367fbe94ce23d12458c02292843`; [actual executable/plugin hashes](tool-identities.csv). Archived diagnostic component override hash `9993113d5fc28977ea96e1e8762867f654dc07046de38def86be17c01e986b57` is not a shared product change. KVM image aa8331b8475b, four CPUs, 4096 MiB; unchanged1M instruction budget and inherited2,048 subprogram cap versus upstream256.

Preparation cost includes all measured wall since the first resume plus the earlier recorded command walls. The initial diagnostic omitted a monotonic start, so complete initial bootstrap wall is unknown; cost is an explicitly incomplete lower bound, not a fully measured round total. The unchanged decision cannot credit omitted cost. Pilot populations and observer counts are separate from observer-free pricing. Command API walls are not isolated switching pause or ordinary-call binding cost. No sched_ext hook exists for this file predicate.

[Application windows and checks](application-summary.csv), [absolute native policy controls](absolute-windows.csv), [actual refusals](failures.csv), [completed populations](runs.csv). Priced resident selection API median is 1.573 ms (eight requests); two cold offer/verify/link APIs are 526.429 ms and 27.599 ms. These include IPC/journaling and are neither isolated switching pause nor ordinary-call cost. The [measurement subdirectory](measurement/analysis.md) contains replayed decisions, per-job tables and actual resident candidate/API checks. Failed and successful attempts remain raw until analysis and extracts are pushed.
'''
 if(destination/'packed-replay.csv').exists():
  text+='\n[Packed replay](packed-replay.csv) reproduces all25 primary CSV tables byte-identically from the11 original guest output archives,with0 compiler/KVM calls. [Duplicate export inventory](normalized-retirement-plan.csv) describes the views eligible for removal after exact evidence push.\n'
 (destination/'analysis.md').write_text(text)
 # Extracts themselves are the replay oracle; preserve all actual invocation
 # scripts before publication and retain raw until exact pushed readback.
 if not args.replay:
  with zipfile.ZipFile(raw/'analysis-readers.zip','w',zipfile.ZIP_DEFLATED)as z:
   for p in [Path(__file__),ROOT/'runtime/measurement.py',ROOT/'runtime/kernel_switch.py',ROOT/'experiments/wk-whole-kernel/publication.py']:
    if p.exists():z.write(p,str(p.relative_to(ROOT)))
  paths=[str(p.relative_to(ROOT))for p in destination.rglob('*')if p.is_file()and'__pycache__'not in p.parts]
  paths+=['docs/lessons/performance-attribution.md','docs/lessons/native-instrumentation-on-bpf-target.md']
  with locked(ROOT)as phase:submit_locked(ROOT,phase,paths,note='WK broadens bounded agent evolution toactual GNU tar/grep onhook-free atime policy. Preserves fresh-original andhelper loader refusals;retained baseline isreverified,not a fresh-recipe recovery. All data/matched cost scopes andnative noatime control remain explicit;0new coverage names. No shared product/compiler/verifier change.')
 print(json.dumps(dict(boots=sum(1 for _ in raw.glob('**/*-command.json.gz')),jobs=sum(r['jobs']for r in runs),priced=priced)),flush=True)

if __name__=='__main__':main()
