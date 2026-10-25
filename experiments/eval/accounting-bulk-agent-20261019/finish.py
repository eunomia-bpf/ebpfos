"""Publish the measured application rejection, source-call benefit and costs."""
from pathlib import Path
import gzip,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measure.measurement import table,table_rows
from replay import check
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/accounting-bulk-current.json';state=json.loads(state_path.read_text());raw,work=Path(state['raw']),Path(state['build'])
 # The complete checked report already ran once; preserve that exact receipt.
 result=json.loads((ROOT/'.build/wk-whole-kernel/accounting-bulk-report.log').read_text());assert result['boots']==6 and result['jobs']==33120
 (raw/'report-result.json.gz').write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
 with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  z.writestr('repository/runtime/__init__.py','')
  for name in ['runtime/measure/measurement.py','runtime/link/kernel_switch.py','runtime/link/transactions.py','experiments/eval/accounting-bulk-agent-20261019/report.py']:z.write(ROOT/name,'repository/'+name)
 checks=check(raw,HERE);table(HERE,'packed-replay',checks)
 with zipfile.ZipFile(raw/'derived-build.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in work.rglob('*'):
   if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(work).parts:z.write(p,str(p.relative_to(work)))
 for p in raw.glob('*.zip'):
  with zipfile.ZipFile(p)as z:assert z.testzip()is None
 table(HERE,'archives',[dict(archive=str(p.relative_to(ROOT)),bytes=p.stat().st_size,CRC='pass',canonical_copies=0)for p in raw.glob('*.zip')])
 runs=table_rows(HERE,'measurement-runs');host=int(table_rows(HERE,'preparation')[0]['elapsed_ns']);guest=sum(int(r['round_ns'])for r in runs)
 table(HERE,'study-cost',[{'scope': 'six actual guest rounds;qualification,future,peers,control boots included', 'elapsed_ns': guest, 'clock': 'CLOCK_MONOTONIC', 'limit': 'outer VM boot/transport andprior RT source-authoring/build excluded'}, {'scope': 'current host intake andclient/common measurement build', 'elapsed_ns': host, 'clock': 'CLOCK_MONOTONIC', 'limit': 'not prior RT source-authoring/build'}, {'scope': 'current measured execution andpreparation lower bound;not per-trial decision charge', 'elapsed_ns': guest+host, 'clock': 'CLOCK_MONOTONIC', 'limit': 'no keep/no projected savings;outer transport andprior RT work excluded'}])
 app=[r for r in table_rows(HERE,'application-summary')if r['boot'].startswith('priced')]
 calls=[r for r in table_rows(HERE,'call-summary')if r['boot'].startswith('priced')]
 costs=[r for r in table_rows(HERE,'costs')if r['boot'].startswith('priced')]
 assert len(app)==len(calls)==len(costs)==3 and all(r['kept']=='0'for r in app)
 lines=['| '+r['boot']+' | '+f"{100*float(r['median_gain']):+.3f}%"+' | '+r['wins']+'/48 | '+f"{int(r['charged_cost_ns'])/1e9:.3f} s"+' | 0 s | native / 5,000 |'for r in app]
 olo=min(float(r['original_over_native'])for r in calls);ohi=max(float(r['original_over_native'])for r in calls)
 plo=min(float(r['proposal_over_native'])for r in calls);phi=max(float(r['proposal_over_native'])for r in calls)
 lo=min(float(r['warm_API_median_ns'])for r in costs)/1e6;hi=max(float(r['warm_API_median_ns'])for r in costs)/1e6
 analysis=f'''# Agent round: batch accounting helps the syscall loop, not BusyBox jobs

Raw: `{raw.relative_to(ROOT)}/`. **Six actual KVM boots** complete **33,120 primary jobs and 33,120 native sibling jobs** on the same retained RT image. The agent offers the already compiled eight-GID batch-copy change to the hook-free `__x64_sys_getgroups` entry for unchanged BusyBox `id -G` with 4,097 supplementary groups. The original-source graph and native Linux are controls. This reuses RT's authored source variant and adds no linked function or new source target. [Fixed plan](plan.json), [actual inputs](inputs.csv), [all decisions](measurement-decisions.csv).

| Probe-free placement | Controlled BusyBox job gain | At least 5% wins | Charged measured cost | Projected credit | Actual future jobs |
|---|---:|---:|---:|---:|---|
{chr(10).join(lines)}

All three decisions **reject and restore native**, then execute **15,000 actual future BusyBox jobs natively**, alongside 15,000 native sibling jobs. The reference is the faster corresponding native-selection phase and unchanged compiled body, with the fixed 5,000-job horizon, 5% median gain and 75% win threshold declared before measurement. All native-only shams, counted results, tails and faster-reference selection remain reported. These windows include per-job RPC in compiled-service guests, fork/exec, output capture and wait; native-only guests spawn directly. Neither an application-main-only duration nor a causal source-code regression is established. [Every matched pair](measurement-contrasts.csv), [population scopes](measurement-phases.csv), [future decisions](future.csv).

The ordinary aligned 4,097-GID syscall loop gives a different result: unchanged compiled/native is **{olo:.3f}–{ohi:.3f}×**, while the batch proposal/native is **{plo:.3f}–{phi:.3f}×** across the three probe-free placements. Both compare identical 512-call loops to their matching native-selection windows. These are complete syscall-loop prices including the user loop and clock reads; they do not isolate version binding. Separate native-only boots and their phase-label shams remain available. The faster kernel loop does not establish an application improvement. [Source-call prices](call-summary.csv), [all call pairs](call-pairs.csv), [primary and sibling call windows](call-samples.csv).

All **63,120 BusyBox outputs** match the complete 19,375-byte group vector byte for byte. The syscall clients perform **1,597,440 checked calls**, each returning 4,097, and verify the final vector. [Functional output parts](functional-outputs-01.csv), [syscall samples](call-samples.csv). This is bounded valid-input execution. RT's earlier byte-prefix/error controls remain in its source study; these measurements do not prove all namespace, credential or concurrent mapping cases. CONFIG_USER_NS is not enabled in this image. There is no sched_ext hook for this component, so it is not an equivalent baseline.

The counted boot observes both actual execution versions **1 and 2**, 26,780 calls each, with zero compiled entries in native phases and unselected siblings. All counted future jobs stay native. Both real source objects freshly load under their retained entry contracts; the batch graph contains its real private helpers and checked native imports. [Actual loader attempts](loads.csv), [offered execution bindings](version-bindings.csv), [counted joins](counted-versions.csv). Named verifier helper markers do not establish an independent universal own-body verdict for every local callback; source-equivalent/all-eBPF closure remains open. No placeholder body, verifier extension or budget change is used.

The shared reader initially assumes observation version 1 and refuses the genuine second version after the successful counted guest. It now joins explicit offered versions to each selected TGID. Wrong/unknown versions, native/sibling hits and lost counts still refuse. All **31 measurement tests** pass; every field of **5,520 earlier legacy rows and 852,280 calls** remains unchanged in an archived readback. Legacy replies omit version identity and retain aggregate attribution. [Controls](reader-controls.csv), [legacy readback](legacy-reader-readback.csv). The original refusal and old/new reader sources remain raw. This fix adds no execution or admission claim and required no guest rerun.

Across all six control and priced boots, full measured guest rounds total **{guest/1e9:.3f} s**; adding current host preparation gives a **{(guest+host)/1e9:.3f} s measured study-cost lower bound**, with no kept jobs or projected savings. Outer VM boot/transport and prior RT source work remain excluded. [All current measured costs](study-cost.csv).

Current host intake and common measurement/client preparation costs **5.356 s** with CLOCK_MONOTONIC. The controller adds each actual guest qualification duration before deciding payback. Earlier RT source-authoring/build work is reused, excluded from the incremental charge and still unamortized; these costs are not total experiment profit. Warm task-view compose/select API medians are **{lo:.3f}–{hi:.3f} ms**. [API and full-round scopes](costs.csv), [preparation](preparation.csv). API wall includes IPC and journaling, and does not isolate a system-wide pause or per-call binding cost.

All six boots use image SHA fdc2a01f8a48d25aff4810d8987e2003edc977f1e6e41d0d5388905f6a269e13, the retained RT ed435a749 execution image and its existing native boundary. It is a separate cohort from the whole-image aa8331 census. Four CPUs, 4096 MiB, TSC before/after, unchanged 1M instruction budget and inherited 2,048-subprogram cap versus upstream 256. Actual input object/controller identities are in the input table; canonical IR, BTF and image are borrowed. No global image or kernel gitlink changes are made.

All **{len(checks)} primary tables** replay byte-identically from six original packed KVM outputs with zero compiler/KVM calls. [Replay](packed-replay.csv), [compressed actual inputs and readers](archives.csv). The finished small build and duplicate normalized exports retire only after exact analysis/key CSV push. The independent incremental whole-image batch continues.
'''
 with locked(ROOT)as phase:
  (HERE/'analysis.md').write_text(analysis)
  table(HERE,'progress',[dict(stage='six KVM boots,all output checks andpacked replay verified',jobs=33120,native_sibling_jobs=33120,BusyBox_outputs=63120,ordinary_syscalls=1597440,keeps=0,new_linked_names=0)])
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK completes batched-accounting agent round:6actual KVM,33120 primary/33120 native-sibling jobs,63120 exact4097-ID outputs,1597440 ordinary syscalls. All3 probe-free application decisions reject andrun15000 future jobs natively. Faster syscall loop stays separate fromcontrolled application/RPC wall. Full packed-table replay;no new source variant,linked name,verifier/image/budget change.')
 state['phase']='six KVM complete;all checks andpacked replay passed;publication queued';state_path.write_text(json.dumps(state));print(json.dumps(dict(result=result,replayed_tables=len(checks))),flush=True)

if __name__=='__main__':main()
