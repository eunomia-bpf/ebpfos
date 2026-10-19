"""Publish only completed checked primary boots; preserve failed attempts separately."""
from pathlib import Path
import gzip,json,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measurement import table,table_rows
from replay import invoke,check
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked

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
 table(HERE,'progress',[dict(stage='six checked primary KVM boots andpacked replay complete'if complete else'checked primary prefix;pricing incomplete',actual_KVM_attempts=result['boots']+1,eligible_KVM_boots=result['boots'],zero_KVM_staging_refusals=1,primary_jobs=result['jobs'],native_sibling_jobs=result['jobs'],service_processes_checked=result['service_processes_checked'],requests_checked=result['requests_checked'],compatibility_checks=result['compatibility_checks'],ordinary_syscalls=result['ordinary_syscalls'],keeps=result['keeps'],new_source_variants=0,new_linked_names=0)])
 app=table_rows(HERE,'application-summary');priced=[r for r in app if r['boot'].startswith('priced')]
 columns=['| '+r['boot']+' | '+f"{float(r['median_gain'])*100:+.3f}%"+' | '+r['wins']+'/32 | '+f"{int(r['charged_cost_ns'])/1e9:.3f} s"+' | '+f"{float(r['projected_credit_ns'])/1e9:.3f} s"+' | '+('keep proposal'if r['kept']=='1'else'rollback to native')+' |'for r in priced]
 future=table_rows(HERE,'future');kept=sum(5000 for r in priced if r['kept']=='1');rolled=sum(5000 for r in priced if r['kept']=='0')
 limits='Final pricing remains incomplete; counted/native controls receive no application-benefit orkeep credit.'if not complete else'All three independently loaded probe-free copies andevery native-only/counted control remain reported;no favorable placement isselected.'
 replay_line='Packed-table replay remains pending.'if not complete else f"All {len(checked)} primary tables replay byte-identically from six original packed guest exports,with zero compiler/KVM calls. [Readback](packed-replay.csv),[archives](archives.csv)."
 summary=table_rows(HERE,'joint-summary');joint_lines=[]
 for r in summary:
  if r['boot'].startswith('priced'):joint_lines.append('| '+r['boot']+' | '+r['metric']+' | '+f"{float(r['proposal_over_native']):.3f}×"+' | '+f"{float(r['proposal_over_original']):.3f}×"+' | '+f"{float(r['proposal_over_adaptive']):.3f}×"+' |')
 costs=table_rows(HERE,'study-cost')[0]
 analysis=f'''# Agent deployment to a persistent credential-service application

Raw: `{raw.relative_to(ROOT)}/`. **{result['boots']} eligible primary KVM boots** complete **{result['jobs']:,} selected jobs and{result['jobs']:,} native sibling jobs**. These are provided local credential-service C fixtures,not packaged production applications. Every inventory process refreshes andtransmits a poisoned full4,097-ID vector over real pipes for256 requests;the unselected native authorization sibling consumes a packed record andchecks allow/deny decisions. Request/validation logic isunchanged;the application honors the shared clock andoptional compact measurement output. The agent offers RT's existing eight-GID batch-copy graph against the original-source graph. Adaptive isanother retained alternative. No new source variant,target,linked name,kernel image ornative boundary isadded. [Fixed plan](plan.json),[actual inputs](inputs.csv).

| Probe-free placement | Full selected-job gain | At least5% wins | Charged cost | Projected credit | Decision |
|---|---:|---:|---:|---:|---|
{chr(10).join(columns) if columns else'| pending | pending | pending | pending | pending | pending |'}

{limits} The unchanged plan fixes5000 future jobs,5% median gain and75% wins before measurement. Reference selection requires beating both the faster corresponding native window andunchanged compiled body;payback must exceed the actual declared preparation+qualification charge. Probe-free decisions run **{kept:,} actual future primary processes selected to the proposal and{rolled:,} actual future primary processes natively**,each witha native sibling. These placement receipts are not per-call counters;counted controls independently join actual selected TGIDs to offered execution versions. [Decisions](measurement-decisions.csv),[actual future jobs](future.csv).

Complete primary job windows include controller RPC,fork/exec,compatibility checks,service requests,output andwait. Native-only boots spawn directly. Native-selection/original/proposal/adaptive phases within a compiled boot share its controller. Do not interpret cross-boot orphase timings asan isolated source-code regression. Joint/sibling prices are retained independently of the primary-only decision:

| Placement | Complete window | Proposal/native | Proposal/original | Proposal/adaptive |
|---|---|---:|---:|---:|
{chr(10).join(joint_lines) if joint_lines else'| pending | pending | pending | pending | pending |'}

[Every joint pair](joint-pairs.csv),[overlap andall job walls](joint-jobs.csv),[all alternatives](measurement-phases.csv). Positive concurrent service overlap isrequired in every actual job. A primary gain does not imply joint improvement orsuperiority over uniform adaptive. This isnot the stronger RT per-process necessity/mutable-state acceptance result. There isno equivalent sched_ext hook for getgroups.

All **{result['requests_checked']:,} full replies**,**{result['compatibility_checks']:,} compatibility checks** andnative/compiled fault-prefix stdout comparisons pass. Each client validates every ID,count,checksum,membership result andserial. Compact output records per-batch validation counts,input sums,response digest andmin/median/p95/p99/max;individual per-request duration rows are not retained inthis cohort. It changes logging work andcannot be compared causally with the failed full-table cohort. [Functional parts](functional-01.csv),[functional prefix](functional-counted-01.csv). These are bounded valid/error-input observations,not a proof for all mapping/credential races ormutable sharing.

The counted control requires exactly272 target calls per selected service root and512 per ordinary-loop root,joined to its actual original/proposal/adaptive version,andzero in native phases/unselected sibling roots. Four compatibility BusyBox descendants per service job are separate from these root counters andreceive no root-TGID attribution. All counted future jobs remain native withzero compiled root entries. [Counted versions](counted-versions.csv),[all joins](measurement-task-engagement-01.csv),[fresh real loads](loads.csv),[binding identities](version-bindings.csv). Real compiled private helpers/native imports remain in the prepared graphs;no placeholders orbody rewriting. Source-equivalent/all-eBPF closure andindependent universal admission ofevery private callback remain open.

Matched ordinary-call prices use the identical512-call aligned4,097-GID loop,CLOCK_MONOTONIC andthe same objects/native neighbors. These include user loops,clock reads andthe full syscall path,not isolated binding cost. Adaptive prices andevery counted/native sham remain. [Prices](call-summary.csv),[pairs](call-pairs.csv). Compose/select API walls include IPC andjournaling;they are not an isolated switching pause. [API/full rounds](costs.csv).

The initial full-table counted guest reaches results export butmisses the unchanged1200s deadline;no functional/timing completion credit isgiven. Its original partial serial,actual input archive andfailure remain under `{raw.relative_to(ROOT)}/full-table-pilot/`. The next staging collision refuses before QEMU andgets no execution credit. Both actual host walls arecharged before every primary decision. [Attempts](attempts.csv),[preparation](preparation.csv). The cohort keeps all kernel/time limits andthe same workload/horizon/thresholds. Current initial intake,pilot/collision andcompact rebuild charge excludes earlier RT source-authoring/build work,which remains unamortized. Current measured preparation+all primary guest rounds is **{int(costs['total_measured_lower_bound_ns'])/1e9:.3f} s**;outer primary boot/export andprior RT work areexcluded,so this is a study-cost lower bound rather than net profit. Allcontrols andnegative outcomes remain visible.

The reused source compiler is RT's frozen0d3c5f9ab+NULL64391e131 with60dbe85f4 source/import localization;current user clients arebuilt withClang/LLVM18.1.3. Actual image is retained ed435a749,Linux7.1.8,bzImage SHAfdc2a01f8a48d25aff4810d8987e2003edc977f1e6e41d0d5388905f6a269e13,4CPUs/4096MiB,unchanged1M instruction budget,inherited2048-subprogram cap versus upstream256. This cohort isseparate from the aa8331 whole-image census. Canonical IR/BTF/images areborrowed;the kernel gitlink andverifier semantics areunchanged. [RT source study](../../rt-live/groups-bulk-20261019-01-analysis.md).

The common client adds only independent peer argv anda shared basename job tag;the optional application summary mode still checks every response. All33 shared measurement host controls pass,including real native process roles/output paths. {replay_line} Finished duplicate exports/builds retire only after exact analysis/key CSV push;the sole incremental whole-image batch continues.
'''
 # Link either representation without guessing when a table crosses1MB.
 for name in ['functional','functional-counted','measurement-task-engagement']:
  if(HERE/(name+'.csv')).exists():analysis=analysis.replace('('+name+'-01.csv)','('+name+'.csv)')
 removed=old-{p.name for p in HERE.glob('*.csv')}
 with locked(ROOT)as phase:
  (HERE/'analysis.md').write_text(analysis)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],removed=[str((HERE/n).relative_to(ROOT))for n in removed],note=f"WK checked credential-service prefix:{result['boots']} primary KVM,{result['jobs']} selected/native sibling jobs,{result['requests_checked']} validated replies. Failed full-table export andzero-KVM staging walls charged;no timing credit forfailed attempts. Fixed5000 horizon;all alternative/joint/ordinary/API scopes retained;new source variants/names0."+(' Six-boot packed replay verified.'if complete else' Pricing incomplete.'))
 state['phase']='six primary KVM/all checks/packed replay verified;publication queued'if complete else'checked primary prefix;remaining boots pending';state_path.write_text(json.dumps(state));print(json.dumps(dict(result=result,complete=complete)),flush=True)
if __name__=='__main__':main()
