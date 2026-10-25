"""Publish matched ordinary-call paths without labeling them binding-only costs."""
from pathlib import Path
import gzip,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measure.measurement import table,table_rows
from report import report
from replay import check
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/mprotect-cost-current.json';state=json.loads(state_path.read_text())
 raw,work=Path(state['raw']),Path(state['build']);result=report(raw,HERE)
 with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  z.writestr('repository/runtime/__init__.py','')
  for name in ['runtime/measure/measurement.py','runtime/link/kernel_switch.py','runtime/link/transactions.py','experiments/eval/mprotect-path-cost-20261019/report.py']:z.write(ROOT/name,'repository/'+name)
 checks=check(raw,HERE);assert len(checks)==14;table(HERE,'packed-replay',checks)
 with zipfile.ZipFile(raw/'derived-build.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in work.rglob('*'):
   if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(work).parts:z.write(p,str(p.relative_to(work)))
 for p in raw.glob('*.zip'):
  with zipfile.ZipFile(p)as z:assert z.testzip()is None
 table(HERE,'archives',[dict(archive=str(p.relative_to(ROOT)),bytes=p.stat().st_size,CRC='pass',canonical_copies=0)for p in raw.glob('*.zip')])
 repeat=table_rows(HERE,'replication');summary=table_rows(HERE,'call-summary');costs=table_rows(HERE,'costs')
 lines=[]
 for mode in ['unlocked','locked','noop']:
  r=next(r for r in repeat if r['mode']==mode)
  lines.append(f"| {mode} | {float(r['min_original_over_native']):.3f}–{float(r['max_original_over_native']):.3f}× | {float(r['min_original_minus_native_ns']):+.1f}–{float(r['max_original_minus_native_ns']):+.1f} ns | {float(r['min_proposal_over_native']):.3f}–{float(r['max_proposal_over_native']):.3f}× |")
 priced=[r for r in costs if r['boot'].startswith('priced')]
 lo=min(float(r['warm_api_median_ns'])for r in priced)/1e6;hi=max(float(r['warm_api_median_ns'])for r in priced)/1e6
 analysis=f'''# Ordinary mprotect cost through the live memory component

Raw: `{raw.relative_to(ROOT)}/`. **Six real KVM boots,1,800 complete jobs and {result['timed_syscalls']:,} timed ordinary mprotect syscalls** price the already linked `is_mergeable_anon_vma` component. The native,unchanged compiled andkept cap64 bodies use the same populated pages,COW history,protection directions and CLOCK_MONOTONIC brackets. [Fixed plan](plan.json),[actual inputs](inputs.csv),[every syscall-loop window](call-samples.csv),[all matched pairs](call-pairs.csv).

| Path | Unchanged/native | Unchanged minus native per syscall | Proposal/native |
|---|---:|---:|---:|
{chr(10).join(lines)}

Ranges are three independent probe-free boots' medians,16 matched pairs perboot andpath. Each original/proposed window uses the faster of its three corresponding native windows. Two separate native-only boots retain the same phase labels as shams;the counted boot isexcluded from pricing. [All per-boot values andshams](call-summary.csv),[replication](replication.csv). These are **ordinary syscall-loop costs**,including the libc syscall wrapper,user loop,VM work andTLB effects. They are not an isolated source-helper call orbinding-only price. Policy work differs deliberately:the actual proposal defers VMA joins. This cannot establish a source-equivalent compiler optimization.

The client maps five real anonymous pages,touches the three-page interior,andchecks a real COW child write before timing. Each changing-path job performs4,096 pairs of middle-page PROT_NONE/READWRITE syscalls after32 warmup pairs. Locked mode mlocks the entire three-page interior andretains12KB VmLck;unlocked/noop modes retain0KB. Noop repeatedly requests unchanged READWRITE. All timed calls return0,all1,800 COW checks and1,800 inaccessible-page fault controls pass,contents remain unchanged,andthe full mapping unmaps tozero remaining VMAs/finalVmLck. CPU1 isread back before/after each span. Checks/setup/warmup/faults/cleanup stay outside the inner syscall bracket butinside the common full-job window. The fault client accepts SIGSEGV orSIGBUS. [Actual functional/resource rows](call-samples.csv).

The separate counted boot witnesses8,259–8,261 compiled target entries per changing-path job;noop jobs have3 lifetime entries,andnative phases0. These counters cover the whole job,including setup/warmup/fault/cleanup,not only the timed interval;noop timing isnot attributed tothat small number of helper calls. [All TGIDs](engagement.csv). Native andunchanged compiled bodies retain one VMA in the measured three-page region;the proposal retains three. Locked microbench pages have the same lock flags across that whole interior,unlike the [default-locked secret-buffer application](../agent-applications-20261019/analysis.md),whose adjacent guards differ. A locked syscall-path result isnot a locked cryptographic application benefit.

Both actual complete objects freshly load onthe same image andbind tothereal native entry;every jump resolves tothe exported target andfinally restores native bytes. [Loader attempts](loads.csv),[entry bytes](entry-bytes.csv). Real compiled callees/checked native imports remain,no placeholders,new kfunc,KOperation,verifier rule orbudget change. The exact original/proposal/service inputs are reused fromthe [kept-policy transfer](../agent-applications-20261019/analysis.md);no new proposal,keep decision orlinked name isclaimed. All-eBPF/source-equivalent closure andprivate per-process helper selection remain unproved.

Warm retained-selection API medians are {lo:.3f}–{hi:.3f}ms across the priced boots. [Complete API/round scopes](costs.csv) keep those requests separate from ordinary calls andthe full300-job client round;an isolated global switching pause remains unmeasured. Native means unchanged Linux paths onthe same L1-enabled image,not a pristine-stock substrate comparison. Image aa8331b8475b57d0676b27329adc333513a81245f5b35337f5c82a2bd6f7ad83,4CPUs/4096MiB,TSC before/after,unchanged1M verifier instruction budget andinherited2048-subprogram cap versus upstream256. Three placed copies andnative shams bound observed variation without claiming universal timing robustness.

All14 primary tables replay byte-identically fromsix original packed guest outputs with0 compiler/KVM calls. [Replay](packed-replay.csv),[compressed actual inputs](archives.csv). Canonical whole IR/BTF/image are borrowed. This second small WK build andduplicate exports retire after exact analysis/key CSV push;the independent whole-image batch andbounded P9 collector continue.
'''
 with locked(ROOT)as phase:
  (HERE/'analysis.md').write_text(analysis)
  table(HERE,'progress',[dict(stage='six real KVM boots and14 packed-table replays verified',boots=6,jobs=1800,timed_syscalls=result['timed_syscalls'],new_linked_names=0)])
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK prices the actual memory component’s ordinary mprotect path:6KVM/1800 jobs/14745600 timed syscalls,three independent probe-free placements,locked/unlocked/noop native andunchanged controls. Functional/COW/fault/locking/cleanup and14 packed tables pass. Not isolated helper/binding cost ornew application/proposal/link credit;no verifier/image/budget change.')
 state['phase']='six KVM/1800 jobs/14745600 timed syscalls verified;publication queued';state_path.write_text(json.dumps(state));print(json.dumps(result),flush=True)

if __name__=='__main__':main()
