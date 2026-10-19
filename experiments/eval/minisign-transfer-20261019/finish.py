"""Publish the packaged-application transfer with its actual scope and costs."""
from pathlib import Path
import gzip,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measurement import table,table_rows
from report import report
from replay import check
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/minisign-current.json';state=json.loads(state_path.read_text())
 raw,work=Path(state['raw']),Path(state['build']);result=report(raw,HERE)
 with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  z.writestr('repository/runtime/__init__.py','')
  for name in ['runtime/measurement.py','runtime/kernel_switch.py','runtime/transactions.py','experiments/eval/minisign-transfer-20261019/report.py']:z.write(ROOT/name,'repository/'+name)
 checks=check(raw,HERE);table(HERE,'packed-replay',checks)
 with zipfile.ZipFile(raw/'derived-build.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in work.rglob('*'):
   if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(work).parts:z.write(p,str(p.relative_to(work)))
 for p in raw.glob('*.zip'):
  with zipfile.ZipFile(p)as z:assert z.testzip()is None
 table(HERE,'archives',[dict(archive=str(p.relative_to(ROOT)),bytes=p.stat().st_size,CRC='pass',canonical_copies=0)for p in raw.glob('*.zip')])
 repetitions=table_rows(HERE,'replication');costs=[r for r in table_rows(HERE,'costs')if r['boot'].startswith('priced')]
 lines=[]
 for r in repetitions:
  if r['bracket']!='application-batch':continue
  lines.append(f"| {r['workload']} | {100*float(r['min_boot_median_gain']):+.3f}% to {100*float(r['max_boot_median_gain']):+.3f}% | {r['wins_at_least_5pct']}/48 |")
 lo=min(float(r['warm_api_median_ns'])for r in costs)/1e6;hi=max(float(r['warm_api_median_ns'])for r in costs)/1e6
 roundlo=min(int(r['full_client_round_ns'])for r in costs)/1e9;roundhi=max(int(r['full_client_round_ns'])for r in costs)/1e9
 analysis=f'''# Kept memory policy on unchanged packaged minisign

Raw: `{raw.relative_to(ROOT)}/`. **Six real KVM boots and 2,400 complete jobs** run the unchanged Ubuntu **minisign 0.11-1 amd64** binary against native Linux, the unchanged compiled `is_mergeable_anon_vma`, and the already kept cap64 memory policy. This adds a packaged application to the library-client population without changing its source or libsodium defaults. It transfers one kept proposal; it adds no agent proposal, keep decision or linked name. [Package and binary](package.csv), [actual inputs](inputs.csv), [plan](plan.json).

| Application batch | Benefit over matched reference: three probe-free boot medians | Gains of at least 5% |
|---|---:|---:|
{chr(10).join(lines)}

Positive means faster; negative means slower. Each loaded copy supplies 16 pairs per workload. The reference is the faster corresponding native phase and unchanged compiled body. [All command batches and complete harness windows](application-pairs.csv), [native shams and counted arm](application-summary.csv), [three independent copies](replication.csv). The counted run is excluded from pricing. Native-only boots retain the phase labels as shams. Host load, process and allocator history, and placement remain observed timing variation; these results do not isolate a causal compiler regression. No additional policy is kept from this transfer. The earlier **35.817% bounded unlocked-library result does not establish a packaged signing benefit**.

Small jobs run eight ordinary signing or verification commands on 64-byte payloads; large jobs run two on 1 MiB payloads. A disposable experimental key uses minisign's normal `-W` unencrypted-key mode, without overriding library memory locking. All commands use the distribution binary, actual libc/libsodium, and normal program options. The wrapper pins CPU1 and children inherit it. The CLOCK_MONOTONIC command-batch window includes fork/exec, loader, normal file and cryptographic work, wait, and small driver bookkeeping. Separate complete-harness windows also include validation and cleanup. Neither window measures binding-only cost. [Every window](application-effects.csv), [actual command PIDs and statuses, first part](application-children-01.csv), [second part](application-children-02.csv).

All **{result['timed_commands']:,} timed commands** and {result['readback_commands']:,} readback verification commands succeed. Every verified output matches the original payload byte for byte. All 2,400 altered-payload controls return the application's refusal status 1; temporary signatures and verified outputs are removed. Payloads and fixture signatures are fixed across variants. These are single-guest tmpfs command batches. Persistent-storage throughput, encrypted-key KDF performance and concurrent production traffic remain unmeasured.

The counted boot observes **33 compiled target entries per signing child and 8 per verification child**, with zero in corresponding native phases. [Engagement](engagement.csv) separates timed command TGIDs from validation children and the wrapper. Counts cover each command's lifetime, including loader, startup and exit. They do not locate calls within application main or establish the hot protected-buffer pattern of the earlier library client. Thus the packaged workload actually engages the replacement, even though it shows no benefit here.

Both original and proposed complete objects freshly verify and bind to the real native entry in each compiled boot. Every jump is read back against its loaded export; final native bytes restore. [Loads](loads.csv), [entry bytes](entry-bytes.csv). The existing global service retains two verified versions and selects them at switch points. Warm API medians span **{lo:.3f}–{hi:.3f} ms**; complete 400-job client rounds span **{roundlo:.3f}–{roundhi:.3f} s** across probe-free boots. [Costs](costs.csv). API wall includes IPC, journaling and readback; it does not isolate a whole-system pause. No new compiler rule, KOperation, verifier extension or budget change is used. Real compiled bodies and checked native imports remain. All-eBPF and source-equivalent closure remain unproved.

The image is aa8331b8475b57d0676b27329adc333513a81245f5b35337f5c82a2bd6f7ad83: 4 CPUs, 4096 MiB, TSC read back before and after, unchanged 1M instruction budget, inherited 2,048-subprogram cap versus upstream 256. Native means unchanged Linux paths on this L1-enabled image. A pristine-stock substrate comparison, private per-process helper selection and isolated ordinary binding cost remain open. The separate mprotect syscall-path price is not subtracted from application wall.

All **{len(checks)} primary tables** replay byte-identically from six original packed KVM outputs with zero compiler or KVM calls. [Replay](packed-replay.csv), [compressed actual inputs and readers](archives.csv). Canonical IR, BTF and image are borrowed. The small second WK build and duplicate normalized views retire after exact analysis/key CSV push; the independent P9 whole-image batch continues.
'''

 with locked(ROOT)as phase:
  (HERE/'analysis.md').write_text(analysis)
  table(HERE,'progress',[dict(stage='six actual KVM boots andpacked-table replays verified',boots=6,jobs=2400,timed_commands=result['timed_commands'],new_policy_proposals=0,new_linked_names=0)])
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK transfers the kept bounded memory policy tounchanged packaged minisign:6actual KVM/2400 jobs,12000 timed commands,12000 verified-output readbacks and2400 tamper refusals. Three probe-free placements,native/unchanged/count/sham controls andpacked-table replay retained. No new proposal/keep/link credit;cost scopes separate;canonical inputs borrowed.')
 state['phase']='six KVM/2400 jobs verified;publication queued';state_path.write_text(json.dumps(state));print(json.dumps(result),flush=True)

if __name__=='__main__':main()
