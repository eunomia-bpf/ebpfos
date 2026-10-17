#!/usr/bin/env python3
"""Read same-guest native profiling, live composition, admission and feedback."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,tarfile,zipfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('episode',ROOT/'experiments/eval/agent-evolution/task-agent-episode/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def rows(p):
 return base.base.reuse.rows(p)if p.suffix=='.gz'else list(csv.DictReader(p.open()))
write=base.base.reuse.write

def extract(raw,out):
 counts=base.extract(raw,out,live_proposal=True);sharing=[];readback=[]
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
 control=default_control(raw,out)
 counts['live_loop_checks']=counts['checks'];counts['live_loop_releases']=counts['released_graphs']
 counts['default_transport_checks']=control['checks'];counts['default_transport_mappings']=control['mappings'];counts['default_transport_releases']=control['releases']
 counts['kvm_boots']+=1;counts['checks']+=control['checks'];counts['loaded_bodies']+=12;counts['released_graphs']+=control['releases']
 live=live_checks(raw,out)
 counts['native_profile_units']=sum(r['profile_units']for r in live)
 counts['native_profile_mmap_calls']=sum(r['profile_mmap_calls']for r in live)
 counts['total_completed_allocation_units']=counts['allocation_units']+counts['native_profile_units']+counts['default_transport_mappings']
 counts['total_mmap_calls_with_profile_and_control']=counts['mmap_calls']+counts['native_profile_mmap_calls']+counts['default_transport_mappings']
 counts['live_source_compositions']=len(live)
 controls=raw/'reader-controls.json.gz'
 if controls.exists():
  checks=json.loads(gzip.decompress(controls.read_bytes()));assert all(r['rejected']for r in checks);write(out/'reader-controls.csv',checks)
 write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
 for name in ['episode-comparisons','legacy-comparisons']:
  data=rows(out/(name+'.csv'))
  for r in data:r['scope']='Guest profile+live composition/transfer+admission and episode/retirement charged; tool installation, harness, startup/common setup excluded; no causal/lifetime profit'
  write(out/(name+'.csv'),data)
 components=rows(out/'cost-components.csv')
 for r in components:
  if r['component']=='cold-load':r['component']='native-profile-live-proposal-admission'
 write(out/'cost-components.csv',components)
 phases=rows(out/'phase-scope.csv')
 for r in phases:
  if r['phase']=='cold-graph-load':r['phase']='native-profile-live-proposal-admission';r['note']='Guest clock charges profile, wait for host compilation/serial delivery, and real admission once to first copy'
  if r['phase']=='component-source-composition':r['clock']='guest CLOCK_MONOTONIC';r['wall_ns']='';r['charged_to_agent']='True';r['note']='Nested within charged guest wait; host diagnostic wall never added again'
 write(out/'phase-scope.csv',phases)
 questions=rows(out/'research-questions.csv')
 for r in questions:
  if r['question']=='overhead':r['result']='Guest clock includes native profiling, live proposal compilation/upload, admission, decision episodes and retirement';r['limit']='Installed compiler/harness, KVM startup/common setup excluded; no isolated ordinary-call price'
  if r['question']=='usefulness':r['result']='Actual native retries select bounded scalar template after boot; fresh body arrives, admits, is kept/refused and later rolled back';r['limit']='Fixed template heuristic and scripted workload change; no LLM search or general OS evolution proof'
 write(out/'research-questions.csv',questions)
 table='\n'.join(f"| {r['arm']} | {r['copy']} | {r['initial_keep']} | {int(r['native_before_ns'])/1e9:.3f} | {int(r['charged_agent_ns'])/1e9:.3f} | {int(r['native_after_ns'])/1e9:.3f} | {int(r['signed_saving_vs_faster_native_ns'])/1e6:+.3f} |"for r in comparisons)
 sums='; '.join(f"{r['arm']} {int(r['sum_signed_saving_vs_faster_native_ns'])/1e9:+.3f}s"for r in totals)
 (out/'analysis.md').write_text(f'''# A proposal compiled after observing the running task

Raw: `{raw.relative_to(ROOT)}/`. Two primary real KVM boots and one short observed boot use one unchanged 4ef3acb80f74 kernel, 4 CPUs/2 GiB and one controller binary. Each selected task first measures 4096 native legacy allocations and 4096 already-aligned allocations. Legacy requests actually retry once per unit; aligned requests never retry. Only then does the host select the existing segregated scalar-policy template, compile its pure SSA, compose it with the original Linux-derived mmap IR and emit a fresh BPF object. The original canonical IR is read in place. No proposal object is present in any initial guest filesystem. ASCII serial delivery supplies the actual object to the **same running kernel and PID**, which loads it through the normal verifier with the real unchanged munmap body and checked native callee boundaries. [Native profile](native-profile.csv), [arrival readback and clocks](live-arrival.csv), [actual source commands](live-compilation.csv), [component views](component-views.csv).

This closes the earlier studies' preloaded-proposal gap. It is a bounded observation-to-template heuristic, not an LLM policy search. The generic LLVM scalar-policy composer is installed before boot; its acyclic/effect-free shape checks do not replace BPF verification or prove useful behavior. The same strict three-trial local objective subsequently keeps or refuses the proposal. The live component has two exports, mmap and unchanged munmap, selected together for one process. A held native CLONE_VM control shares its actual private address space but has independent stack, descriptors, PID and process group. Its raw syscall worker uses no libc or TLS; the private-stack marker, distinct groups, VMA restoration, bytes, alignment, actual calls and complete work are checked. Work between tasks is sequential. [Sharing](sharing.csv), [compiled worker diagnostic](raw-control-code.csv), [checks](checks.csv), [real exports](exports.csv).

| Boot | Copy | Initial keep | Native before s | Charged agent s | Native after s | Signed saving vs faster native ms |
|---|---:|---|---:|---:|---:|---:|
{table}

Every native-before, agent and native-after episode completes identical L/N/N/L useful jobs: 1,048,576 raw-hint units, two 65,536-unit aligned jobs and a 64-unit raw probe. Each accepted candidate must beat both original neighbors by more than 5% in all three 4096-unit trials, use fewer actual mmap calls and project enough remaining saving to repay measured qualification plus the first cold charge. Early refusal is allowed only after a conjunct fails. The retained view spans the actual input change; fresh monitoring then decides whether to restore original code. Native selection is restored before the native-after episode. [Matched jobs](native-work-matches.csv), [all decisions](models.csv), [trials](trials.csv), [selection requests](requests.csv).

{counts['initial_keeps']}/6 initial keeps, {counts['post_deployment_rollbacks']} actual later rollbacks and {counts['positive_signed_episodes']}/6 positive charged episode differences; signed per-boot sums against each faster native neighbor: {sums}. All refusals and negative outcomes remain. Fixed neighbor order, JIT copy placement, execution history and shared-host contention prevent causal or future-profit conclusions. The earlier reversed [shared-mm negative sum](../task-agent-shared-mm/analysis.md) and [preloaded component result](../task-agent-component/analysis.md) remain independent observations.

**One guest CLOCK_MONOTONIC charges the cold phase:** native profiling and preparation, waiting while the host compiles and serially delivers the proposal, and real graph admission. The three adjacent intervals in [live-arrival.csv](live-arrival.csv) sum exactly to cold wall. This is charged once to the first consumed copy; final graph retirement once to the last. Host compiler command walls are diagnostics **nested inside the wait**, never added across clocks. The wait includes the polled QEMU/ASCII-serial delivery path; it is not a compiler-only or production delivery price. Qualification, useful work, monitoring, restoration, checks and reporting between each actual agent episode's bounds are charged without double-counting. [Cost partition](cost-components.csv), [episode comparisons](episode-comparisons.csv), [phase scope](phase-scope.csv). Installed compiler/harness builds, KVM startup and common backing/CLONE_VM setup remain excluded; native oracle episodes are measurement overhead. Thus even this expanded charge is not end-to-end agent-lifetime profit.

All {counts['checks']:,} execution checks pass; {counts['allocation_units']:,} matched/diagnostic allocation units are separate from the {counts['native_profile_units']:,} charged native profiling units. All 36 live-loop graph instances admit and release; a fourth KVM runs the old preloaded short cost controller through the default launcher without a serial callback, adding 12 diagnostic admissions/releases and 36 mappings. [Default transport control](default-transport.csv). A separate short observed boot witnesses {diagnostic['mmap_calls']} compiled mmap and {diagnostic['munmap_calls']} compiled munmap calls, all twelve exact slots on the selected PID, with no native-control hits. Its timings do not enter benefit tables. [Entry counts](observed-entry.csv), [releases](releases.csv), [observed releases](observed-releases.csv). Proposal bytes read back from guest output equal the actual freshly compiled object; old foundational originals, authority files and unchanged munmap remain exact. [Live arrival](live-arrival.csv), [compilation](live-compilation.csv).

[Five research questions](research-questions.csv) keep coverage, ordinary-call cost, switching, safety and usefulness distinct. Whole-image link gains and new original no-hook algorithm demonstrations are zero; the existing memory component now completes an in-guest-profile → host-source-composition → verifier → per-process switch → measure → keep/rollback loop without a reboot. [Matched ordinary mmap/munmap costs](../task-component-cost/analysis.md) and [predicate progress tails](../task-switch-matrix/analysis.md) remain separate measurements. [Selection API duration](publication-cost.csv) is not ordinary-call cost or a machine-wide pause bound. Native Linux retains memory permissions, locking and lifetime ownership. Finite checks do not prove arbitrary policy/shared-state correctness or all-eBPF closure. No verifier/JIT/kernel/budget change; inherited 2048 subprograms versus upstream 256 and million-instruction limit remain disclosed.

Replay `run.py --prepare`, then `--state STATE --arm forward`, `reverse`, `observed`; archive the initial guest launch inputs and extract with `report.py --raw RAW --out OUT`. Compressed raw includes actual source, prepared initial objects, derived arrival objects/IR, host command receipts, serial, verifier metadata and all measurements; no canonical IR/BTF/image copy. [Attempts](attempts.csv). Host reader controls, when present in [reader-controls.csv](reader-controls.csv), falsify arrived object bytes or remove the first cold charge and must refuse extraction; they add no KVM result.
''')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  r=json.loads(gzip.decompress(receipt.read_bytes()));write(out/'retirement.csv',r['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit `'+r['result_commit']+'` was pushed, '+str(r['archives_compared'])+' archived build members matched. The completed owned build and older preloaded-component raw were removed after pushed analysis/CSV readback. [Retirements](retirement.csv) record allocated file bytes, not exclusive physical space freed. Latest call-cost/live-proposal full raws, six minimal frozen replay inputs and active census remain.\n')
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
   for name in ['controller','v0.o','task-manager.o','fields.tsv','munmap.o','munmap-fields.tsv','versions.json','observer.o']:
    assert prepared.extractfile(name).read()==guests.extractfile('guest/'+arm+'-guest/fs/'+name).read(),(arm,name)
  for arm in ['forward','reverse']:
   f=raw/arm;aa=rows(f/'admissions.csv.gz');actual=rows(f/'admission.csv.gz');assert len(aa)==len(actual)==12
   for r in aa:
    v=2*int(r['copy'])+int(r['version']);matching=[x for x in actual if int(x['version'])==v and x['function']==r['function']];assert len(matching)==1
    assert all(r[k]==matching[0][k]for k in ['load_rc','compiled_id','native_id','target'])
 write(out/'component-views.csv',records)

def default_control(raw,out):
 f=raw/'default-control';s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==s['errors']==0 and s['observed']and not s['reverse']and not s['sham']
 for when in ['before','after']:assert gzip.decompress((f/f'clock-{when}.gz').read_bytes()).strip()==b'tsc'
 command=json.loads(gzip.decompress((raw/'default-control-command.json.gz').read_bytes()));assert command['image_sha256']=='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
 checks=rows(f/'checks.csv.gz');assert all(r['passed']=='1'and r['actual']==r['expected']for r in checks)
 samples=rows(f/'samples.csv.gz');aa=rows(f/'admission.csv.gz');admitted=rows(f/'admissions.csv.gz');release=rows(f/'releases.csv.gz');actual=rows(f/'observed.csv.gz');assert len(samples)==36 and len(aa)==len(admitted)==len(release)==len(actual)==12
 assert {r['program_id']for r in admitted}=={r['program_id']for r in release}and all(r['released']=='1'for r in release)
 for r in samples:assert r['errno']==r['content_errors']==r['unmap_rc']=='0'and r['maps_before']==r['maps_after']and r['argument']==r['result']and int(r['pid'])==s['pid']
 for r in aa:
  seen=[x for x in actual if x['slot']==r['slot']];assert len(seen)==1 and seen[0]['calls']=='3'and int(seen[0]['pid'])==s['pid']
 # The actual default-control inputs already live in this run's capsule.
 # Do not keep an older full raw alive merely for a duplicate input archive.
 with tarfile.open(raw/'default-control-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guests,tarfile.open(ROOT/'results/wk-task-agent-20261017T100419Z/prepared-inputs.tar.gz')as foundation:
  for name in prepared.getnames():assert prepared.extractfile(name).read()==guests.extractfile('guest/default-control-guest/fs/'+name).read()
  for name in ['v0.o','v1.o','task-manager.o','fields.tsv']:assert prepared.extractfile(name).read()==foundation.extractfile(name).read()
 result=dict(checks=len(checks),mappings=len(samples),releases=len(release),compiled_mmap_hits=18,compiled_munmap_hits=18,on_serial=False,scope='Old short controller through default transport; no benefit or cost estimate')
 write(out/'default-transport.csv',[result]);return result

def live_checks(raw,out):
 records=[];profiles=[];commands=[]
 with tarfile.open(raw/'prepared-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guests:
  assert 'v1.o'not in prepared.getnames()
  for arm in ['forward','reverse','observed']:
   assert 'guest/'+arm+'-guest/fs/v1.o'not in guests.getnames()
   f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert s['live_proposal']
   profile=rows(f/'profile.csv.gz');assert len(profile)==2 and [r['client']for r in profile]==['L','N']
   for r in profile:
    assert int(r['pid'])==s['selected_pid']and r['units']==r['completed']=='4096'and r['errors']=='0'and r['maps_before']==r['maps_after']
    retry=4096 if r['client']=='L'else 0
    assert int(r['retries'])==retry and int(r['mmap_calls'])==int(r['munmap_calls'])==4096+retry
    profiles.append(dict(arm=arm,**r))
   arrival=raw/'arrivals'/arm;event=json.loads(gzip.decompress((arrival/'profile-event.json.gz').read_bytes()));delivery=json.loads(gzip.decompress((arrival/'delivery.json.gz').read_bytes()))
   assert event['profile']['pid']==delivery['profile_pid']==s['selected_pid']
   with tarfile.open(arrival/'derived-inputs.tar.gz')as derived:
    body=derived.extractfile('v1.o').read();assert body==gzip.decompress((f/'arrived-v1.o.gz').read_bytes())and len(body)==delivery['bytes']
    obligations=json.load(derived.extractfile('obligations.json'))
   for phase in ['policy-bpf-build','policy-ssa','proposal-compose','emit-proposal']:
    command=json.loads(gzip.decompress((arrival/(phase+'.json.gz')).read_bytes()));assert command['rc']==0
    commands.append(dict(arm=arm,phase=phase,rc=0,host_wall_ns=command['wall_ns'],argv=json.dumps(command['argv']),scope='Nested in guest wait; not added across clocks'))
   a,b,c,d=[int(s[k])for k in ['cold_begin_ns','proposal_wait_begin_ns','proposal_wait_end_ns','cold_end_ns']];assert a<b<c<d
   first=rows(f/'admissions.csv.gz');assert len(first)==12
   if arm!='observed':assert b<c<int(rows(f/'episodes.csv.gz')[0]['begin_ns'])
   records.append(dict(arm=arm,profile_pid=s['selected_pid'],evaluation_pid=s['selected_pid'],proposal_preloaded=False,arrived_bytes=len(body),arrived_equals_compiled=True,profile_and_preparation_ns=b-a,live_compose_and_transfer_wait_ns=c-b,admission_ns=d-c,total_cold_ns=d-a,host_nested_ns=delivery['host_end_ns']-delivery['host_begin_ns'],profile_units=8192,profile_mmap_calls=12288,clock=s['clock'],scope='One guest clock partitions cold phase; host clocks nested and not summed'))
 write(out/'native-profile.csv',profiles);write(out/'live-arrival.csv',records);write(out/'live-compilation.csv',commands)
 attempts=rows(out/'attempts.csv')
 attempts.extend([dict(stage='KVM',arm='observed',rc=0,new_source_compositions=1,image_sha256='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c',clock='CLOCK_MONOTONIC',actual_before='tsc',actual_after='tsc'),dict(stage='KVM',arm='default-control',rc=0,new_source_compositions=0,image_sha256='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c',clock='CLOCK_MONOTONIC',actual_before='tsc',actual_after='tsc')]);write(out/'attempts.csv',attempts)
 return records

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
 requests=rows(f/'requests.csv.gz');entries=[r for r in requests if r['phase']=='observed-entry'];assert len(entries)==6 and all(r['rc']=='0'for r in entries)
 controls=[r for r in requests if r['phase']!='observed-entry']
 if s.get('demand_admission',False):assert len(controls)==3 and all(r['phase']=='observed-native-before-load'and r['version']=='-1'and r['rc']=='0'for r in controls)
 else:assert not controls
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
