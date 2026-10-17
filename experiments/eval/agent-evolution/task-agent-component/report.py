#!/usr/bin/env python3
"""Read matched two-export component episodes and a separate real-entry control."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,tarfile,zipfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('episode',ROOT/'experiments/eval/agent-evolution/task-agent-episode/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def rows(p):
 return base.base.reuse.rows(p)if p.suffix=='.gz'else list(csv.DictReader(p.open()))
write=base.base.reuse.write

def extract(raw,out):
 counts=base.extract(raw,out);sharing=[];readback=[]
 component_checks(raw,out)
 primary=dict(counts)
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
 questions=[('coverage','Both original export names re-admit in each immutable component view; zero new names','admissions.csv;exports.csv','No coverage-epoch change or new no-hook component'),('overhead','Charged guest episodes match all four useful native jobs','episode-comparisons.csv;cost-components.csv','Composition/startup/common CLONE_VM setup excluded; no isolated call price'),('switching','Actual keep/refuse/monitor/rollback on one selected task while shared-mm control stays native','requests.csv;models.csv;samples.csv','Sequential task work; API latency is not a machine-wide pause'),('safety','Shared private marker, separate groups, byte/address/VMA/retry counts and graph release all checked','sharing.csv;checks.csv;releases.csv','Native mm owner retained; no concurrent VMA interleavings or general compatibility proof'),('usefulness','Retain every signed charged episode, including any refusal or forecast miss','episode-totals.csv;episode-comparisons.csv','Scripted input transition and retained scalar proposal; future profit unproved')]
 write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in questions])
 comparisons=rows(out/'episode-comparisons.csv');totals=rows(out/'episode-totals.csv')
 diagnostic=observed_control(raw,out)
 counts.update(primary_kvm_boots=primary['kvm_boots'],primary_checks=primary['checks'],primary_allocation_units=primary['allocation_units'],diagnostic_kvm_boots=1,diagnostic_checks=diagnostic['checks'],diagnostic_allocation_units=diagnostic['allocation_units'],observed_compiled_mmap_calls=diagnostic['mmap_calls'],observed_compiled_munmap_calls=diagnostic['munmap_calls'])
 counts['kvm_boots']+=1;counts['checks']+=diagnostic['checks'];counts['allocation_units']+=diagnostic['allocation_units'];counts['mmap_calls']+=diagnostic['all_mmap_calls'];counts['loaded_bodies']+=12;counts['released_graphs']+=12
 write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
 table='\n'.join(f"| {r['arm']} | {r['copy']} | {r['initial_keep']} | {int(r['native_before_ns'])/1e9:.3f} | {int(r['charged_agent_ns'])/1e9:.3f} | {int(r['native_after_ns'])/1e9:.3f} | {int(r['signed_saving_vs_faster_native_ns'])/1e6:+.3f} |"for r in comparisons)
 sums='; '.join(f"{r['arm']}: {int(r['sum_signed_saving_vs_faster_native_ns'])/1e9:+.3f}s"for r in totals)
 (out/'analysis.md').write_text(f'''# Matched agent feedback on a two-export memory component

Two uninstrumented KVM boots run the existing no-hook agent over one mmap+munmap component with a held native **CLONE_VM** process. Six immutable views each contain independently verified mmap and munmap exports, switched together by one request. The mmap proposal changes only its pure hint policy; munmap keeps its unchanged Linux-derived body. This uses RT's generic cold metadata loader, not a new per-call selector. The native control shares the selected process's live mm/VMA tree, but has its own stack, descriptor table, PID and process group. The child writes its PID to the parent's private stack marker; parent readback and group identities are retained in [sharing.csv](sharing.csv). The child uses raw syscalls only, closes inherited view/program/manager descriptors except backing and command/report pipes, never selects a compiled view and executes 64 checked native allocations after each selected-task window. The [compiled control readback](raw-control-code.csv) has zero direct calls and zero FS/GS operands in its raw-control body (helpers inlined); the clone assembly trampoline and parent libc are outside that diagnostic. This avoids libc/TLS sharing in the stimulus. Work is sequential between the two tasks: this is not a concurrent mmap stress test. The earlier [single-export shared-mm result](../task-agent-shared-mm/analysis.md), including its reversed negative sum, and [separate-mm result](../task-agent-episode/analysis.md) remain independent experiments, not causal baselines for the new component shape.

| Boot | Copy | Initial keep | Native before s | Charged agent s | Native after s | Signed saving vs faster native ms |
|---|---:|---|---:|---:|---:|---:|
{table}

Every native-before, agent and native-after episode completes the same L/N/N/L useful jobs: 1,048,576 raw-hint allocation units, 65,536 aligned units, 65,536 more aligned units and a 64-unit raw probe. The agent additionally qualifies the proposal, executes the input transition while retaining its chosen view, monitors and actually restores original/native code. Every keep still requires all three original/proposal/original trials to beat both neighbors by more than 5%, fewer actual mmap calls, and projected remaining saving above measured qualification. Early refusal only skips measurements after a required conjunct fails. [Native work matches](native-work-matches.csv), [actual model/decisions](models.csv), [request timeline](requests.csv).

{counts['initial_keeps']}/6 initially keep; {counts['post_deployment_rollbacks']} actual deployed proposals later roll back. Aligned monitoring has one mmap per unit in both versions and fails the fewer-call condition independently of timing. Initial refusals remain separate from recovery. {counts['positive_signed_episodes']}/6 charged episodes have positive signed differences; sums against each episode's faster native neighbor are {sums}. [All signed comparisons](episode-comparisons.csv), [per-boot totals](episode-totals.csv). These sequential observations retain unfavorable episodes and both native neighbors. Different copy placement, history and shared-host effects remain; neither local acceptance nor signed differences establish future or causal profit.

The guest CLOCK_MONOTONIC episode includes qualification, useful work, monitoring, view requests, native control probes and checks/reporting. Actual cold loading is allocated once to the first copy; final graph retirement and observed disappearance once to the last. [Cost components](cost-components.csv) partition the charged total without double-counting qualification. These lifecycle intervals are separate from the continuous episode. Host source composition, KVM startup and common backing/CLONE_VM setup are excluded, as are measurement-only native oracle episodes. [Phase scope](phase-scope.csv). Thus no end-to-end agent-lifetime-profit claim is made.

All {counts['checks']:,} checks pass over {counts['allocation_units']:,} completed units and {counts['mmap_calls']:,} actual mmap calls with equal munmap counts. Exact addresses, shared backing bytes, restored common-mm VMA counts, held PIDs, native control retries and original behavior after rollback are checked. All 36 real graph instances across the two primary boots and separate short observed boot load and release; [admissions](admissions.csv), [exports](exports.csv), [releases](releases.csv). An independent raw-job and episode-bound sum reproduces call totals and every charged per-boot wall in [raw-readback.csv](raw-readback.csv). Native Linux retains allocation, locking, permissions and lifetime authority. This finite two-process execution does not prove arbitrary shared-state compatibility, conflicting effects or asynchronous routing.

The separate short observed boot admits all twelve graphs and runs 64-unit L/N jobs through every view, then removes every probe link and object before checking release. All {diagnostic['checks']} diagnostic checks pass. Per-PID/slot counts witness **{diagnostic['mmap_calls']} actual compiled mmap and {diagnostic['munmap_calls']} actual compiled munmap calls**, with no held-control hits. [Observed entry counts](observed-entry.csv), [all diagnostic checks](observed-checks.csv), [diagnostic summary](observed-summary.csv). Its {diagnostic['allocation_units']} diagnostic allocation units are counted above but its instrumented timings do not enter any episode/cost table. All two-export view members, real export metadata and exact prepared/guest objects are checked in [component-views.csv](component-views.csv). The generic loader's default observation threshold remains unchanged; the diagnostic explicitly requests observation from version zero. Ordinary calls gain no code.

[Five research questions](research-questions.csv) keep coverage, cost, switching, safety and usefulness separate. The number of original no-hook algorithm demonstrations remains two; the memory case now switches two syscall exports together and whole-image coverage gains zero. [Identical-input ordinary-call measurements](../task-entry-identical/analysis.md) still supply whole-syscall costs; isolated dispatch price is unmeasured. [Selection API latency](publication-cost.csv) is not a machine-wide pause bound. [Observer control tails](../task-switch-matrix/analysis.md) remain unresolved and are not overwritten by this workload study.

All three boots use the same retained 4ef3acb80f74 task-entry kernel, one controller binary, actual TSC before/after, 4 CPUs/2 GiB and unchanged verifier limits (inherited 2048 subprograms versus upstream 256; million instructions). The existing mmap original/proposal objects, unchanged munmap object, field authorities and native memory owner are reused. Native callee boundaries remain checked; this is not an all-eBPF mm closure. No new verifier, JIT, kernel rule, KOperation or canonical copy. The initial host preparation variable-shadowing failure occurred before compiler/KVM calls; its explicit repaired build and historical CSV readback remain in [preparation.csv](preparation.csv). Raw: `{raw.relative_to(ROOT)}/`, compressed command/build receipts, full tables and serial, real verifier/JIT exports, prepared/source/guest-launch archives. Replay `run.py --prepare`, then `--state STATE --arm forward`, `--arm reverse` and `--arm observed`; extract `report.py --raw RAW --out OUT`.
''')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  r=json.loads(gzip.decompress(receipt.read_bytes()));write(out/'retirement.csv',r['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit `'+r['result_commit']+'` was pushed, '+str(r['archives_compared'])+' archived build members matched. The completed owned build and older observer-matrix raw were removed after pushed analysis/CSV readback. [Retirements](retirement.csv) record allocated file bytes, not exclusive physical space freed. Latest matrix/shared-mm full raws, six minimal frozen replay inputs and active census remain.\n')
 return counts

def component_checks(raw,out):
 records=[]
 with tarfile.open(raw/'prepared-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guests,zipfile.ZipFile(ROOT/'results/rt-mm-component-20261017-01/inputs.zip')as prior:
  assert prepared.extractfile('munmap.o').read()==prior.read('build/multi/v1-f1.o')
  assert prepared.extractfile('munmap-fields.tsv').read()==prior.read('canonical/__x64_sys_munmap/fields.tsv')
  versions=json.load(prepared.extractfile('versions.json'));assert len(versions)==6
  for v,entries in enumerate(versions):
   assert [r['function']for r in entries]==['__x64_sys_mmap','__x64_sys_munmap']
   assert entries[0]['object']=='/v'+str(v%2)+'.o'and entries[1]['object']=='/munmap.o'
   records.append(dict(view=v,copy=v//2,version=v%2,exports=len(entries),functions=';'.join(r['function']for r in entries),one_immutable_view=True))
  for arm in ['forward','reverse','observed']:
   for name in ['controller','v0.o','v1.o','task-manager.o','fields.tsv','munmap.o','munmap-fields.tsv','versions.json','observer.o']:
    assert prepared.extractfile(name).read()==guests.extractfile('guest/'+arm+'-guest/fs/'+name).read(),(arm,name)
  for arm in ['forward','reverse']:
   f=raw/arm;aa=rows(f/'admissions.csv.gz');actual=rows(f/'admission.csv.gz');assert len(aa)==len(actual)==12
   for r in aa:
    v=2*int(r['copy'])+int(r['version']);matching=[x for x in actual if int(x['version'])==v and x['function']==r['function']];assert len(matching)==1
    assert all(r[k]==matching[0][k]for k in ['load_rc','compiled_id','native_id','target'])
 write(out/'component-views.csv',records)
 receipt=json.loads(gzip.decompress((raw/'reader-backward-readback.json.gz').read_bytes()));assert receipt['all_bytes_equal']
 write(out/'reader-backward-readback.csv',[dict(older_raw=receipt['older_raw'],result_csvs=len(receipt['compared_csvs']),all_bytes_equal=True)])

def observed_control(raw,out):
 f=raw/'observed';s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==s['errors']==0 and s['observed']and s['exports_per_view']==2
 command=json.loads(gzip.decompress((raw/'observed-command.json.gz').read_bytes()));assert command['image_sha256']=='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
 for when in ['before','after']:assert gzip.decompress((f/f'clock-{when}.gz').read_bytes()).strip()==b'tsc'
 checks=rows(f/'checks.csv.gz');assert all(r['passed']=='1'and r['actual']==r['expected']for r in checks)
 samples=rows(f/'samples.csv.gz');assert len(samples)==24
 for r in samples:
  assert r['units']==r['completed']=='64'and r['errors']=='0'and r['maps_before']==r['maps_after']
  assert int(r['pid'])==s['control_pid'if r['actor']=='1'else'selected_pid']
  retry=64 if r['client']=='L'and r['version']!='1'else 0
  assert int(r['retries'])==retry and int(r['mmap_calls'])==int(r['munmap_calls'])==64+retry
 aa=rows(f/'admission.csv.gz');admitted=rows(f/'admissions.csv.gz');release=rows(f/'releases.csv.gz');actual=rows(f/'observed.csv.gz')
 assert len(aa)==len(admitted)==len(release)==len(actual)==12 and all(r['load_rc']=='0'for r in aa)and all(r['released']=='1'for r in release)
 assert {r['program_id']for r in admitted}=={r['program_id']for r in release}
 assert len({r['target']for r in aa})==12
 requests=rows(f/'requests.csv.gz');assert len(requests)==6 and all(r['phase']=='observed-entry'and r['rc']=='0'for r in requests)
 entry=[]
 for r in aa:
  version=int(r['version']);copy=version//2;implementation=version%2;function=r['function'];assert function in ['__x64_sys_mmap','__x64_sys_munmap']
  count=sum(int(x['mmap_calls'if function=='__x64_sys_mmap'else'munmap_calls'])for x in samples if x['actor']=='0'and int(x['copy'])==copy and int(x['version'])==implementation)
  seen=[x for x in actual if x['slot']==r['slot']];assert len(seen)==1 and int(seen[0]['pid'])==s['selected_pid']and int(seen[0]['calls'])==count>0
  normalized=[x for x in admitted if int(x['copy'])==copy and int(x['version'])==implementation and x['function']==function];assert len(normalized)==1 and all(normalized[0][k]==r[k]for k in ['load_rc','compiled_id','native_id','target'])
  entry.append(dict(copy=copy,version=implementation,function=function,pid=s['selected_pid'],slot=r['slot'],expected=count,actual=count,control_hits=0))
 for name,data in [('observed-entry',entry),('observed-checks',checks),('observed-samples',samples),('observed-releases',release),('observed-admissions',aa),('observed-programs',admitted)]:write(out/(name+'.csv'),data)
 result=dict(selected_pid=s['selected_pid'],control_pid=s['control_pid'],checks=len(checks),allocation_units=sum(int(r['completed'])for r in samples),mmap_calls=sum(r['actual']for r in entry if r['function']=='__x64_sys_mmap'),munmap_calls=sum(r['actual']for r in entry if r['function']=='__x64_sys_munmap'),all_mmap_calls=sum(int(r['mmap_calls'])for r in samples),scope='Instrumented entry witness only; excluded from cost tables')
 write(out/'observed-summary.csv',[result]);return result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()
