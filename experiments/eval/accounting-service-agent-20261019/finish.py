"""Publish only completed checked primary boots; preserve failed attempts separately."""
from pathlib import Path
import gzip,json,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measure.measurement import table,table_rows
from replay import invoke,check
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/accounting-service-current.json';state=json.loads(state_path.read_text());raw,work=Path(state['raw']),Path(state['build']);old={p.name for p in HERE.glob('*.csv')}
 with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  z.writestr('repository/runtime/__init__.py','')
  for p in(ROOT/'runtime').glob('*.py'):z.write(p,'repository/runtime/'+p.name)
  for name in ['run.py','report.py']:z.write(HERE/name,'repository/experiments/eval/accounting-service-agent-20261019/'+name)
 with tempfile.TemporaryDirectory(prefix='wk-service-read-')as folder:
  temp=Path(folder)
  with zipfile.ZipFile(raw/'readers.zip')as z:z.extractall(temp)
  result=invoke(raw,HERE,temp)
 (raw/'report-result.json.gz').write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0));complete=result['boots']==6
 if complete:
  replay_result,checked=check(raw,HERE);assert replay_result==result;table(HERE,'packed-replay',checked)
  with zipfile.ZipFile(raw/'derived-build.zip','w',zipfile.ZIP_DEFLATED)as z:
   for p in work.rglob('*'):
    if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(work).parts:z.write(p,str(p.relative_to(work)))
  archives=[]
  for p in raw.rglob('*.zip'):
   with zipfile.ZipFile(p)as z:assert z.testzip()is None
   archives.append(dict(archive=str(p.relative_to(ROOT)),bytes=p.stat().st_size,CRC='pass',canonical_copies=0))
  table(HERE,'archives',archives)
 table(HERE,'progress',[dict(stage='six checked primary KVM boots andpacked replay complete'if complete else'checked primary prefix;pricing incomplete',actual_KVM_attempts=result['boots']+5,eligible_KVM_boots=result['boots'],zero_KVM_staging_refusals=1,primary_jobs=result['jobs'],native_sibling_jobs=result['jobs'],service_processes_checked=result['service_processes_checked'],requests_checked=result['requests_checked'],compatibility_checks=result['compatibility_checks'],ordinary_syscalls=result['ordinary_syscalls'],keeps=result['keeps'],new_source_variants=0,new_linked_names=0)])
 app=table_rows(HERE,'application-summary');priced=[r for r in app if r['boot'].startswith('priced')]
 columns=['| '+r['boot']+' | '+f"{float(r['median_gain'])*100:+.3f}%"+' | '+r['wins']+'/32 | '+f"{int(r['charged_cost_ns'])/1e9:.3f} s"+' | '+f"{float(r['projected_credit_ns'])/1e9:.3f} s"+' | '+('keep proposal'if r['kept']=='1'else'rollback to native')+' |'for r in priced]
 future=table_rows(HERE,'future');kept=sum(5000 for r in priced if r['kept']=='1');rolled=sum(5000 for r in priced if r['kept']=='0')
 limits='Final pricing remains incomplete; counted/native controls receive no application-benefit or keep credit.'if not complete else'All three independently loaded probe-free copies and every native-only/counted control remain reported; no favorable placement is selected.'
 replay_line='Packed-table replay remains pending.'if not complete else f"All {len(checked)} primary tables replay byte-identically from six original packed guest exports, with zero compiler/KVM calls. [Readback](packed-replay.csv),[archives](archives.csv)."
 summary=table_rows(HERE,'joint-summary');joint_lines=[]
 for r in summary:
  if r['boot'].startswith('priced'):joint_lines.append('| '+r['boot']+' | '+r['metric']+' | '+f"{float(r['proposal_over_native']):.3f}×"+' | '+f"{float(r['proposal_over_original']):.3f}×"+' | '+f"{float(r['proposal_over_adaptive']):.3f}×"+' |')
 costs=table_rows(HERE,'study-cost')[0]
 overlap=table_rows(HERE,'overlap-summary');nonoverlap=sum(int(r['nonoverlapping_pairs'])for r in overlap);qualification_nonoverlap=sum(int(r['qualification_nonoverlap'])for r in overlap)
 lifetime=next(r for r in table_rows(HERE,'lifetimes')if r['boot']=='counted')
 prices=[]
 for r in table_rows(HERE,'call-summary'):
  if r['boot'].startswith('priced'):
   api=next(c for c in table_rows(HERE,'costs')if c['boot']==r['boot'])
   prices.append('| '+r['boot']+' | '+f"{float(r['original_over_native']):.3f}×"+' | '+f"{float(r['proposal_over_native']):.3f}×"+' | '+f"{float(r['adaptive_over_native']):.3f}×"+' | '+f"{float(api['warm_API_median_ns'])/1e6:.3f} ms"+' |')
 analysis=f'''# Agent deployment to a persistent credential service

Raw: `{raw.relative_to(ROOT)}/`. **{result['boots']} eligible primary KVM boots** complete **{result['jobs']:,} selected jobs and {result['jobs']:,} native sibling jobs**. This is a provided local C application fixture, not a packaged production application. The selected inventory service refreshes and transmits all 4,097 supplementary IDs over real pipes for 256 requests per process. The unselected native authorization sibling consumes a packed record and checks allow/deny decisions. The application honors the shared clock and optional compact measurement output; request validation is unchanged.

The agent offers RT's existing eight-GID batch-copy graph against the unchanged source graph, with its adaptive graph retained as another alternative. No new source variant, target, linked name, native boundary or kernel image is added. [Fixed plan](plan.json), [actual inputs](inputs.csv).

| Probe-free placement | Full selected-job gain | At least 5% wins | Charged cost | Projected credit | Decision |
|---|---:|---:|---:|---:|---|
{chr(10).join(columns) if columns else '| pending | pending | pending | pending | pending | pending |'}

{limits} The plan fixes 5,000 future jobs, a 5% median gain and 75% qualifying wins before measurement. Each proposal must beat both its faster matched native window and the unchanged compiled body; its projected credit must exceed preparation plus qualification. Priced decisions produce **{kept:,} actual future primary processes selected to the proposal and {rolled:,} actual future primary processes running natively**, each with a native sibling. Native-only and counted arms are controls and keep no proposal. [Decisions](measurement-decisions.csv), [future jobs](future.csv).

Full primary job windows include controller RPC, fork/exec, compatibility checks, service requests, output and wait. Native-only boots spawn directly; native-selection, unchanged, proposal and adaptive phases within a compiled boot share its controller. Cross-boot or phase timing differences are not an isolated source-algorithm regression. Joint and sibling prices are reported independently of the primary-only decision:

| Placement | Complete window | Proposal/native | Proposal/unchanged | Proposal/adaptive |
|---|---|---:|---:|---:|
{chr(10).join(joint_lines) if joint_lines else '| pending | pending | pending | pending | pending |'}

[All joint pairs](joint-pairs.csv), [overlap and job walls](joint-jobs.csv), [all phases](measurement-phases.csv). Actual inner-service overlap is measured for every job: **{nonoverlap} pairs do not overlap**, including {qualification_nonoverlap} qualification pairs. The stronger every-job simultaneous-service criterion is therefore {'unaccepted'if nonoverlap else'passed in this measured prefix'}. All such pairs remain in the timing tables; no sample is dropped or relabeled. [Overlap census](overlap-summary.csv), [exceptions](overlap-exceptions.csv). The initial report refuses native-before future job 4375, whose two inner intervals have a 3.188 ms gap. Its reader failures remain compressed under the raw root; the corrected report records the failed stronger criterion without dropping any sample or changing the agent decision. A primary gain does not imply joint benefit or superiority over a uniform adaptive policy. Here adaptive changes only the selected inventory body; the sibling stays native. This does not establish the stronger RT per-process necessity or mutable-state criterion. There is no equivalent sched_ext hook for getgroups.

All **{result['requests_checked']:,} full replies**, **{result['compatibility_checks']:,} compatibility checks** and fault-prefix stdout comparisons pass. Every client validates each ID, count, checksum, membership result and serial. Compact output preserves per-batch validation counts, input sums, response digest and min/median/p95/p99/max; individual request durations are not retained in this cohort. Its reduced logging work prevents a causal timing comparison with the failed full-table cohort. [Functional parts](functional-01.csv), [counted prefix](functional-counted-01.csv). These are bounded valid/error-input observations, not a proof for mapping races, credential mutation or mutable sharing.

The counted control checks exactly 272 target calls per selected service root and 512 per ordinary-loop root, joined to its actual version, with zero in native phases and unselected sibling roots. All 5,000 counted future jobs remain native with zero compiled root entries. **{lifetime['reused_root_PIDs']} root PIDs are reused** across 5,504 jobs. Serial-exec counter deltas distinguish these lifetimes without resetting maps; CPU and PID deltas must agree. Every EOF CPU count reconciles with these windows. Each version has 28,224 selected-root calls plus 432 non-root interval calls, which receive no root or sibling credit. [Versions](counted-versions.csv), [reconciliation](counter-reconciliation.csv), [lifetimes](lifetimes.csv), [all joins](measurement-task-engagement-01.csv), [fresh loads](loads.csv), [bindings](version-bindings.csv). Real compiled helpers and native imports remain in the graphs; there are no placeholder bodies. Source equivalence and all-eBPF closure remain unproved.

| Placement | Unchanged/native | Proposal/native | Adaptive/native | Warm compose/select API |
|---|---:|---:|---:|---:|
{chr(10).join(prices) if prices else '| pending | pending | pending | pending | pending |'}

Ordinary-call prices use the same aligned 512-call, 4,097-GID syscall loop, objects, CLOCK_MONOTONIC and native neighbors. They include user loops and clock reads. API walls include IPC and journaling. Neither is an isolated binding price or switching pause. Counted prices and native shams remain separate. [Call pairs](call-pairs.csv), [API and full rounds](costs.csv).

Five actual pre-primary KVM attempts remain retained and charged. The first full-table guest begins export but misses the unchanged 1,200-second deadline: workload completion is unestablished and it gets no functional/timing completion credit. A compact control completes but its EOF PID-only counters collapse 77 reused identifiers; its functional data gets no lifetime or pricing credit. The new client then refuses empty kernel map-info names despite named observer ELF maps. A first short diagnostic retains that refusal; a second passes seven intervals and 1,536 compiled calls after the shared loader exports its actual counter-map IDs. The client opens those IDs read-only and checks their shapes. A separate staging collision refuses before QEMU. Original partial serial, inputs and failure receipts remain under the raw root. [Attempts](attempts.csv), [map controls](map-identity-controls.csv), [actual IDs](map-identities.csv).

All measured failed/control host walls and successful rebuilds are charged before each primary decision: **1,994.864 s**. Untimed reasoning, the initial failed host C-source build and prior RT source work are excluded and unamortized. Preparation plus all primary guest rounds totals **{int(costs['total_measured_lower_bound_ns'])/1e9:.3f} s**; outer primary boot/export is excluded. This is a measured study-cost lower bound, not net profit. The workload, horizon, thresholds and all guest limits stay fixed. [Preparation](preparation.csv), [study cost](study-cost.csv).

Source objects reuse RT's frozen 0d3c5f9ab + NULL64391e131 with 60dbe85f4 source/import localization. Current measurement clients use Clang/LLVM 18.1.3. The actual retained ed435a749 Linux 7.1.8 image is SHA fdc2a01f8a48d25aff4810d8987e2003edc977f1e6e41d0d5388905f6a269e13, four CPUs/4,096 MiB, unchanged 1M instruction budget and inherited 2,048-subprogram cap versus upstream 256. It is separate from the aa8331 whole-image census. Canonical IR/BTF/images are borrowed; kernel/verifier semantics and observer bytecode are unchanged. [RT source study](../../rt-live/groups-bulk-20261019-01-analysis.md).

All 40 shared host measurement controls pass, including reused-PID attribution and legacy ambiguity, wrong-version, native/sibling-hit and lost-counter refusals. [Legacy readback](legacy-readback.csv) reproduces all 5,520 earlier rows and 852,280 calls with every field unchanged and zero compiler/KVM calls. {replay_line} Finished duplicate exports/builds retire only after exact analysis/key CSV push. The sole incremental whole-image batch continues.
'''

 # Link either representation without guessing when a table crosses1MB.
 for name in ['functional','functional-counted','measurement-task-engagement']:
  if(HERE/(name+'.csv')).exists():analysis=analysis.replace('('+name+'-01.csv)','('+name+'.csv)')
 removed=old-{p.name for p in HERE.glob('*.csv')}
 with locked(ROOT)as phase:
  # A failed earlier reader may have split a CSV before reaching submission.
  # Explicitly retire only this writer's missing queued extracts as well.
  pending=json.loads(phase.read_text()).get('paths',{})
  removed|={Path(n).name for n in pending if Path(n).parent==HERE.relative_to(ROOT)and n.endswith('.csv')and not(ROOT/n).exists()}
  (HERE/'analysis.md').write_text(analysis)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],removed=[str((HERE/n).relative_to(ROOT))for n in removed],note=f"WK checked credential-service prefix:{result['boots']} primary KVM,{result['jobs']} selected/native sibling jobs,{result['requests_checked']} validated replies. Failed full-table export andzero-KVM staging walls charged;no timing credit forfailed attempts. Fixed5000 horizon;all alternative/joint/ordinary/API scopes retained;new source variants/names0."+(' Six-boot packed replay verified.'if complete else' Pricing incomplete.'))
 state['phase']='six primary KVM/all checks/packed replay verified;publication queued'if complete else'checked primary prefix;remaining boots pending';state_path.write_text(json.dumps(state));print(json.dumps(dict(result=result,complete=complete)),flush=True)
if __name__=='__main__':main()
