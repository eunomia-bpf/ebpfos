"""Publish measured transfer scope, including negative application controls."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measure.measurement import table,table_rows
from report import report
from replay import check
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/agent-applications-current.json';state=json.loads(state_path.read_text())
 raw,work=Path(state['raw']),Path(state['build']);result=report(raw,HERE)
 with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  z.writestr('repository/runtime/__init__.py','')
  for n in ['runtime/measure/measurement.py','runtime/link/kernel_switch.py','runtime/link/transactions.py','experiments/eval/agent-applications-20261019/report.py']:
   z.write(ROOT/n,'repository/'+n)
 checks=check(raw,HERE);table(HERE,'packed-replay',checks)
 (raw/'host-preparation-failures.log.gz').write_bytes(gzip.compress((ROOT/'.build/wk-whole-kernel/agent-applications.log').read_bytes(),mtime=0))
 log=(ROOT/'.build/wk-whole-kernel/agent-applications.log').read_text()
 assert '/runtime/errors.py'in log and "No module named 'kvm_guest'"in log
 table(HERE,'host-preparation-refusals',[
  dict(stage='snapshot intake',diagnostic='unnecessary nonexistent runtime/errors.py reference',KVM_calls=0,repair='remove the nonexistent unused module from intake',raw='host-preparation-failures.log.gz'),
  dict(stage='frozen transport import',diagnostic="No module named 'kvm_guest'",KVM_calls=0,repair='preserve tools/kvm_guest.py at its relative source location',raw='host-preparation-failures.log.gz')])
 # Borrowed canonical image/BTF/whole IR are never included. Keep all actual
 # derived application/controller inputs and the headers used by its build.
 with zipfile.ZipFile(raw/'derived-build.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in work.rglob('*'):
   if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(work).parts:z.write(p,str(p.relative_to(work)))
 for p in raw.glob('*.zip'):
  with zipfile.ZipFile(p)as z:assert z.testzip()is None
 table(HERE,'archives',[dict(archive=str(p.relative_to(ROOT)),bytes=p.stat().st_size,CRC='pass',canonical_copies=0)for p in raw.glob('*.zip')])
 summary=table_rows(HERE,'application-summary');cost=next(r for r in table_rows(HERE,'costs')if r['boot']=='priced')
 repeat=next(r for r in table_rows(HERE,'replication')if r['workload']=='hash-unlocked')
 table(HERE,'progress',[dict(stage='all KVM boots andpacked replay verified',boots=result['boots'],jobs=result['jobs'],new_linked_names=0)])
 lines=[]
 for algorithm,label in [('hash','Keyed BLAKE2b record authentication'),('sign','Ed25519 signed records'),('box','X25519/XSalsa20 authenticated mailbox')]:
  for mode in ['unlocked','locked']:
   w=algorithm+'-'+mode
   full=next(r for r in summary if r['boot']=='priced'and r['workload']==w and r['bracket']=='complete-job')
   inner=next(r for r in summary if r['boot']=='priced'and r['workload']==w and r['bracket']=='inner-library')
   lines.append(f"| {label}, {mode} | {100*float(full['median_gain']):.3f}% | {full['wins_at_least_5pct']}/16 | {100*float(inner['median_gain']):.3f}% |")
 analysis=f'''# Application transfer of the kept memory policy

Raw: `{raw.relative_to(ROOT)}/`. **Six real KVM boots and {result['jobs']:,} complete jobs** extend the positive [bounded memory loop](../agent-evolution-memory-20261018/analysis.md) to three more library-based clients. These are small purpose-built clients of the unchanged distro libsodium library, not packaged production applications. The source-derived original/cap64 proposal objects, writer authority and global service are byte-identical to the [retained-version experiment](../global-resident-versions/analysis.md). Both bodies freshly verify and bind to the real `is_mergeable_anon_vma` entry. No new source proposal, agent keep decision or linked-name credit is claimed. [Actual inputs](inputs.csv), [fixed plan](plan.json), [boots](boots.csv), [successful loads](loads.csv).

Every client processes 64-byte records with a protected 128-byte key/nonce/counter state. Keyed BLAKE2b performs 4,096 measured authentication pairs after 512 warmups; Ed25519 sign/verify and X25519/XSalsa20 box/open perform 256 pairs after 32 warmups. These intentionally different computation costs test whether the earlier protection-heavy benefit transfers. Each has an explicitly unlocked case and a default-locked control. Locked cases actually retain 4 KB VmLck; unlocked cases check sodium_munlock zeroing and retain 0 KB. Fixed record inputs and protection patterns stay identical between native, unchanged compiled and proposal phases. [Per-job effects](application-effects.csv).

| Client and buffer mode | Lower complete-job wall | Qualifying 5% wins | Lower inner-loop wall |
|---|---:|---:|---:|
{chr(10).join(lines)}

Each gain above is the primary observer-free boot's median of 16 matched samples, requiring improvement over **both** the faster of three corresponding native samples and the unchanged compiled version. Negative means slower. Four reversed-order rounds have a warmup in each phase. Separate native-before/native-after boots execute the same labels and are retained as shams. Two additional probe-free boots reload and verify the same objects independently: unlocked keyed authentication retains **{100*float(repeat['min_boot_median_gain']):.3f}–{100*float(repeat['max_boot_median_gain']):.3f}% lower complete-job wall** across three placed copies, with {repeat['wins_at_least_5pct']}/48 qualifying wins. Per-boot medians, other workloads and negative controls remain in [replication](replication.csv); these three copies do not establish universal placement robustness. The observer-free populations are separate from counted execution. No future jobs or amortized credit are invented for this transfer experiment; the original agent loop's kept decision and charged costs remain its own result. [All pairs](application-pairs.csv), [native shams and counted cases](application-summary.csv), [complete common-client data](measurement-jobs.csv).

All {result['measured_operations']:,} measured library pairs pass their authentication/data check. All {result['COW_checks']:,} COW tests, {result['expected_faults']:,} expected guard/protection faults and {result['authentication_refusals']:,} tampered-record refusals pass; every tracked allocation is freed, its user page has no remaining VMA, and final VmLck is zero. The counted arm checks every primary TGID: compiled versions execute in each of the 240 linked jobs and never in 360 native jobs, including both locked/unlocked populations. Actual entry jumps resolve to loaded exports and final bytes restore native. [Engagement](engagement.csv), [entry readback](entry-bytes.csv). The counters establish job-lifetime execution, not instruction counts inside the timing window. Real compiled callees remain; no placeholder or new verifier/kernel/budget rule is introduced. Full-object admission is not universal source equivalence or an all-eBPF closure proof.

Probe-free warm selection API median is {float(cost['warm_api_median_ns'])/1e6:.3f} ms across eight retained selections, with two actual target loads. Complete client round is {float(cost['full_guest_round_ns'])/1e9:.3f} s for all 600 jobs, including startup, qualification, requests and cleanup. [API and round costs](costs.csv), [incremental host preparation](preparation.csv). These are neither ordinary-call binding cost nor isolated switching pause, and do not price another agent proposal. All application and command brackets use CLOCK_MONOTONIC with TSC confirmed before/after. Image aa8331b8475b57d0676b27329adc333513a81245f5b35337f5c82a2bd6f7ad83, four CPUs/4096 MiB; unchanged 1M verifier budget and inherited 2048-subprogram cap versus upstream256. Native Linux is the baseline; sched_ext has no equivalent hook on this memory predicate. Global entry scope only; private per-process helper selection remains open.

The first preparation stops were host-only: an unnecessary missing module reference and the frozen transport's omitted tools/kvm_guest.py relative dependency. Neither launched a guest. The repaired snapshot retains the consumed helper and complete source layout; the exact diagnostic log is compressed in the raw run. All {len(checks)} primary tables reconstruct byte-identically from the six original packed outputs with zero compiler/KVM calls. [Replay](packed-replay.csv), [archives](archives.csv). Derived inputs and raw outputs remain compressed until this analysis and CSVs are pushed, then duplicate exports and this finished build can retire. Canonical IR/BTF/image remain borrowed.
'''
 with locked(ROOT)as phase:
  (HERE/'analysis.md').write_text(analysis)
  paths=[p for p in HERE.iterdir()if p.is_file()]
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in paths],note=f'WK applies the kept memory policy tothree additional real libsodium clients,locked/unlocked:6KVM/{result["jobs"]} jobs,three probe-free placements,actual body/entry/counter/readback andpacked replay. Allpositive/negative application results retained;0 new source proposals/coverage. Host-only snapshot failures retained;no kernel/verifier/budget change.')
 state['phase']='six real KVM boots/3600 jobs andpacked replay verified;publication queued';state_path.write_text(json.dumps(state))
 print(json.dumps(result),flush=True)

if __name__=='__main__':main()
