#!/usr/bin/env python3
"""Read matched guest agent episodes with a native CLONE_VM control."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('episode',ROOT/'experiments/eval/agent-evolution/task-agent-episode/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def rows(p):
 return base.base.reuse.rows(p)if p.suffix=='.gz'else list(csv.DictReader(p.open()))
write=base.base.reuse.write

def extract(raw,out):
 counts=base.extract(raw,out);sharing=[];readback=[]
 for arm in ['forward','reverse']:
  folder=raw/arm;summary=json.loads(gzip.decompress((folder/'summary.json.gz').read_bytes()));records=rows(folder/'sharing.csv.gz');assert len(records)==1
  r=records[0];parent=int(r['selected_pid']);child=int(r['control_pid'])
  assert parent==summary['selected_pid']and child==summary['control_pid']and parent!=child
  assert int(r['selected_pgid'])==parent and int(r['control_pgid'])==int(r['private_marker'])==child and r['clone_vm']=='1'and r['worker_uses_libc']=='0'
  sharing.append(dict(arm=arm,**r))
  # Independent sums from all completed raw jobs, including oracle and probes.
  ss=rows(folder/'samples.csv.gz');unit_sum=sum(int(r['completed'])for r in ss);mmap_sum=sum(int(r['mmap_calls'])for r in ss);munmap_sum=sum(int(r['munmap_calls'])for r in ss)
  assert mmap_sum==munmap_sum
  ee=rows(folder/'episodes.csv.gz');cold=int(summary['cold_end_ns'])-int(summary['cold_begin_ns']);retire=int(summary['retirement_end_ns'])-int(summary['retirement_begin_ns'])
  agent=sum(int(r['end_ns'])-int(r['begin_ns'])for r in ee if r['phase']=='agent')+cold+retire
  public=next(r for r in rows(out/'episode-totals.csv')if r['arm']==arm);assert agent==int(public['charged_agent_ns'])
  assert all(int(r['units'])==int(r['completed'])==64 and r['version']=='-1'for r in ss if r['actor']=='1')
  readback.append(dict(arm=arm,raw_completed_units=unit_sum,raw_mmap_calls=mmap_sum,raw_munmap_calls=munmap_sum,raw_charged_agent_ns=agent,charged_total_matches=True,control_jobs=sum(r['actor']=='1'for r in ss)))
 assert sum(r['raw_completed_units']for r in readback)==counts['allocation_units']and sum(r['raw_mmap_calls']for r in readback)==counts['mmap_calls']
 write(out/'sharing.csv',sharing);write(out/'raw-readback.csv',readback)
 diagnostic=json.loads(gzip.decompress((raw/'raw-control-disassembly.json.gz').read_bytes()));assert not diagnostic['calls']and not diagnostic['tls']
 write(out/'raw-control-code.csv',[dict(functions=len(diagnostic['symbols']),direct_calls=len(diagnostic['calls']),tls_operands=len(diagnostic['tls']),scope=diagnostic['scope'])])
 attempts=raw/'reader-attempts.json.gz'
 if attempts.exists():write(out/'reader-attempts.csv',json.loads(gzip.decompress(attempts.read_bytes())))
 phases=rows(out/'phase-scope.csv')
 for r in phases:
  if r['phase']=='KVM-startup-and-common-backing-fork-setup':r['phase']='KVM-startup-and-common-backing-clone-setup';r['note']='Outside measured episode; shared address-space setup is not priced; no lifetime-profit claim'
 write(out/'phase-scope.csv',phases)
 questions=[('coverage','Same original and scalar proposal re-admit; zero new original names','admissions.csv;exports.csv','No coverage-epoch change or new no-hook component'),('overhead','Charged guest episodes match all four useful native jobs','episode-comparisons.csv;cost-components.csv','Composition/startup/common CLONE_VM setup excluded; no isolated call price'),('switching','Actual keep/refuse/monitor/rollback on one selected task while shared-mm control stays native','requests.csv;models.csv;samples.csv','Sequential task work; API latency is not a machine-wide pause'),('safety','Shared private marker, separate groups, byte/address/VMA/retry counts and graph release all checked','sharing.csv;checks.csv;releases.csv','Native mm owner retained; no concurrent VMA interleavings or general compatibility proof'),('usefulness','Retain every signed charged episode, including any refusal or forecast miss','episode-totals.csv;episode-comparisons.csv','Scripted input transition and retained scalar proposal; future profit unproved')]
 write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in questions])
 comparisons=rows(out/'episode-comparisons.csv');totals=rows(out/'episode-totals.csv')
 table='\n'.join(f"| {r['arm']} | {r['copy']} | {r['initial_keep']} | {int(r['native_before_ns'])/1e9:.3f} | {int(r['charged_agent_ns'])/1e9:.3f} | {int(r['native_after_ns'])/1e9:.3f} | {int(r['signed_saving_vs_faster_native_ns'])/1e6:+.3f} |"for r in comparisons)
 sums='; '.join(f"{r['arm']}: {int(r['sum_signed_saving_vs_faster_native_ns'])/1e9:+.3f}s"for r in totals)
 (out/'analysis.md').write_text(f'''# Agent feedback with a native process sharing the selected address space

Two real KVM boots run the existing no-hook mmap agent with a held native **CLONE_VM** process. It shares the selected process's live mm/VMA tree, but has its own stack, descriptor table, PID and process group. The child writes its PID to the parent's private stack marker; parent readback and group identities are retained in [sharing.csv](sharing.csv). The child uses raw syscalls only, closes inherited view/program/manager descriptors except backing and command/report pipes, never selects a compiled view and executes 64 checked native allocations after each selected-task window. The [compiled control readback](raw-control-code.csv) has zero direct calls and zero FS/GS operands in its raw-control body (helpers inlined); the clone assembly trampoline and parent libc are outside that diagnostic. This avoids libc/TLS sharing in the stimulus. Work is sequential between the two tasks: this is not a concurrent mmap stress test. The earlier [separate-mm result](../task-agent-episode/analysis.md) remains its own experiment, not a causal baseline for the new topology.

| Boot | Copy | Initial keep | Native before s | Charged agent s | Native after s | Signed saving vs faster native ms |
|---|---:|---|---:|---:|---:|---:|
{table}

Every native-before, agent and native-after episode completes the same L/N/N/L useful jobs: 1,048,576 raw-hint allocation units, 65,536 aligned units, 65,536 more aligned units and a 64-unit raw probe. The agent additionally qualifies the proposal, executes the input transition while retaining its chosen view, monitors and actually restores original/native code. Every keep still requires all three original/proposal/original trials to beat both neighbors by more than 5%, fewer actual mmap calls, and projected remaining saving above measured qualification. Early refusal only skips measurements after a required conjunct fails. [Native work matches](native-work-matches.csv), [actual model/decisions](models.csv), [request timeline](requests.csv).

{counts['initial_keeps']}/6 initially keep; {counts['post_deployment_rollbacks']} actual deployed proposals later roll back. Aligned monitoring has one mmap per unit in both versions and fails the fewer-call condition independently of timing. Initial refusals remain separate from recovery. {counts['positive_signed_episodes']}/6 charged episodes have positive signed differences; sums against each episode's faster native neighbor are {sums}. [All signed comparisons](episode-comparisons.csv), [per-boot totals](episode-totals.csv). These sequential observations retain unfavorable episodes and both native neighbors. Different copy placement, history and shared-host effects remain; neither local acceptance nor signed differences establish future or causal profit.

The guest CLOCK_MONOTONIC episode includes qualification, useful work, monitoring, view requests, native control probes and checks/reporting. Actual cold loading is allocated once to the first copy; final graph retirement and observed disappearance once to the last. [Cost components](cost-components.csv) partition the charged total without double-counting qualification. These lifecycle intervals are separate from the continuous episode. Host source composition, KVM startup and common backing/CLONE_VM setup are excluded, as are measurement-only native oracle episodes. [Phase scope](phase-scope.csv). Thus no end-to-end agent-lifetime-profit claim is made.

All {counts['checks']:,} checks pass over {counts['allocation_units']:,} completed units and {counts['mmap_calls']:,} actual mmap calls with equal munmap counts. Exact addresses, shared backing bytes, restored common-mm VMA counts, held PIDs, native control retries and original behavior after rollback are checked. All 12 real graph instances load and release; [admissions](admissions.csv), [exports](exports.csv), [releases](releases.csv). An independent raw-job and episode-bound sum reproduces call totals and every charged per-boot wall in [raw-readback.csv](raw-readback.csv). Native Linux retains allocation, locking, permissions and lifetime authority. This finite two-process execution does not prove arbitrary shared-state compatibility, conflicting effects or asynchronous routing.

[Five research questions](research-questions.csv) keep coverage, cost, switching, safety and usefulness separate. The number of original no-hook component demonstrations remains two and whole-image coverage gains zero. [Identical-input ordinary-call measurements](../task-entry-identical/analysis.md) still supply whole-syscall costs; isolated dispatch price is unmeasured. [Selection API latency](publication-cost.csv) is not a machine-wide pause bound. [Observer control tails](../task-switch-matrix/analysis.md) remain unresolved and are not overwritten by this workload study.

Both boots use the same retained 4ef3acb80f74 task-entry kernel, one controller binary, actual TSC before/after, 4 CPUs/2 GiB and unchanged verifier limits (inherited 2048 subprograms versus upstream 256; million instructions). The existing original/proposal objects, field authorities and native memory owner are reused. No new verifier, JIT, kernel rule, KOperation or canonical copy. The first host extraction used a gzip-only helper on a plain output CSV and failed; the corrected complete reader passes without rerunning or changing either guest. [Reader attempts](reader-attempts.csv). Raw: `{raw.relative_to(ROOT)}/`, compressed command/build receipts, full tables and serial, real verifier/JIT exports, prepared/source/guest-launch archives. Replay `run.py --prepare`, then `--state STATE --arm forward` and `--arm reverse`; extract `report.py --raw RAW --out OUT`.
''')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  r=json.loads(gzip.decompress(receipt.read_bytes()));write(out/'retirement.csv',r['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit `'+r['result_commit']+'` was pushed, '+str(r['archives_compared'])+' archived build members matched. The completed owned build and older task-continuity raw were removed after pushed analysis/CSV readback. [Retirements](retirement.csv) record allocated file bytes, not exclusive physical space freed. Latest matrix/shared-mm full raws, six minimal frozen replay inputs and active census remain.\n')
 return counts

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()
