#!/usr/bin/env python3
"""Read matched hex/binary delivery and fully charged agent episodes."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,tarfile,zipfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('live',ROOT/'experiments/eval/agent-evolution/task-agent-live/report.py');live=importlib.util.module_from_spec(spec);spec.loader.exec_module(live)
rows=live.rows;write=live.write
PRIMARY=['hex-forward','binary-forward','binary-reverse','hex-reverse'];ARMS=PRIMARY+['observed']
IMAGE='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
def extract(raw,out,*,primary_arms=None,binary_only=False):
 primary=PRIMARY if primary_arms is None else list(primary_arms);arms=primary+['observed']
 counts=live.base.extract(raw,out,live_proposal=True,arms=primary);primary_counts=dict(counts)
 profiles=[];arrivals=[];commands=[];sharing=[];readback=[];objects=[]
 with tarfile.open(raw/'prepared-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guests,zipfile.ZipFile(ROOT/'results/rt-mm-component-20261017-01/inputs.zip')as prior:
  assert 'v1.o'not in prepared.getnames()
  assert prepared.extractfile('munmap.o').read()==prior.read('build/multi/v1-f1.o')and prepared.extractfile('munmap-fields.tsv').read()==prior.read('canonical/__x64_sys_munmap/fields.tsv')
  manifest=json.load(prepared.extractfile('versions.json'));assert len(manifest)==6
  for index,v in enumerate(manifest):assert v==[dict(function='__x64_sys_mmap',object='/v'+str(index%2)+'.o',fields='/fields.tsv'),dict(function='__x64_sys_munmap',object='/munmap.o',fields='/munmap-fields.tsv')]
  for arm in arms:
   f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));binary=binary_only or arm.startswith('binary')or arm=='observed';encoding='binary'if binary else'hex'
   assert s['live_proposal']and s['binary_delivery']==binary and s['errors']==0
   assert 'guest/'+arm+'-guest/fs/v1.o'not in guests.getnames()
   for name in ['controller','v0.o','task-manager.o','fields.tsv','munmap.o','munmap-fields.tsv','versions.json','observer.o']:assert prepared.extractfile(name).read()==guests.extractfile('guest/'+arm+'-guest/fs/'+name).read(),(arm,name)
   command=json.loads(gzip.decompress((raw/(arm+'-command.json.gz')).read_bytes()));assert command['image_sha256']==IMAGE
   argv=command['argv'];assert argv[argv.index('-monitor')+1]=='none'and argv[argv.index('-serial')+1]=='stdio'
   profile=rows(f/'profile.csv.gz');assert len(profile)==2 and [r['client']for r in profile]==['L','N']
   for r in profile:
    assert int(r['pid'])==s['selected_pid']and r['units']==r['completed']=='4096'and r['errors']=='0'and r['maps_before']==r['maps_after']
    retry=4096 if r['client']=='L'else 0;assert int(r['retries'])==retry and int(r['mmap_calls'])==int(r['munmap_calls'])==4096+retry
    profiles.append(dict(arm=arm,**r))
   receipt=raw/'arrivals'/arm;event=json.loads(gzip.decompress((receipt/'profile-event.json.gz').read_bytes()));delivery=json.loads(gzip.decompress((receipt/'delivery.json.gz').read_bytes()));transport=rows(f/'transport.csv.gz');assert len(transport)==1
   assert event['profile']['pid']==delivery['profile_pid']==s['selected_pid']and delivery['encoding']==transport[0]['encoding']==encoding
   with tarfile.open(receipt/'derived-inputs.tar.gz')as derived:
    body=derived.extractfile('v1.o').read();assert body==gzip.decompress((f/'arrived-v1.o.gz').read_bytes())and len(body)==int(transport[0]['bytes'])==delivery['bytes'];objects.append(body)
   for phase in ['policy-bpf-build','policy-ssa','proposal-compose','emit-proposal']:
    command=json.loads(gzip.decompress((receipt/(phase+'.json.gz')).read_bytes()));assert command['rc']==0
    commands.append(dict(arm=arm,phase=phase,rc=0,host_wall_ns=command['wall_ns'],argv=json.dumps(command['argv']),scope='Nested in guest wait; never added across clocks'))
   a,b,c,d=[int(s[k])for k in ['cold_begin_ns','proposal_wait_begin_ns','proposal_wait_end_ns','cold_end_ns']];assert a<b<c<d
   arrivals.append(dict(arm=arm,encoding=encoding,profile_pid=s['selected_pid'],evaluation_pid=s['selected_pid'],preloaded_proposal=False,arrived_bytes=len(body),payload_wire_bytes=len(body)*(1 if binary else 2),arrived_equals_compiled=True,profile_and_preparation_ns=b-a,live_compose_and_transfer_wait_ns=c-b,admission_ns=d-c,total_cold_ns=d-a,host_nested_ns=delivery['host_end_ns']-delivery['host_begin_ns'],clock=s['clock'],scope='One guest clock partitions cold phase; wait includes polling, composition and transport'))
   aa=rows(f/'admissions.csv.gz');actual=rows(f/'admission.csv.gz');assert len(aa)==len(actual)==12
   for r in aa:
    v=2*int(r['copy'])+int(r['version']);matches=[x for x in actual if int(x['version'])==v and x['function']==r['function']];assert len(matches)==1 and all(r[k]==matches[0][k]for k in ['load_rc','compiled_id','native_id','target'])
   sh=rows(f/'sharing.csv.gz');assert len(sh)==1;r=sh[0]
   assert int(r['selected_pid'])==int(r['selected_pgid'])==s['selected_pid']and int(r['control_pid'])==int(r['control_pgid'])==int(r['private_marker'])==s['control_pid']and s['selected_pid']!=s['control_pid']and r['clone_vm']=='1'and r['worker_uses_libc']=='0'
   sharing.append(dict(arm=arm,**r))
   if arm in primary:
    samples=rows(f/'samples.csv.gz');episodes=rows(f/'episodes.csv.gz');public=next(r for r in rows(out/'episode-totals.csv')if r['arm']==arm)
    charged=sum(int(r['wall_ns'])for r in episodes if r['phase']=='agent')+d-a+int(s['retirement_end_ns'])-int(s['retirement_begin_ns']);assert charged==int(public['charged_agent_ns'])
    readback.append(dict(arm=arm,completed_units=sum(int(r['completed'])for r in samples),mmap_calls=sum(int(r['mmap_calls'])for r in samples),munmap_calls=sum(int(r['munmap_calls'])for r in samples),charged_agent_ns=charged,independent_sum_matches=True))
 assert all(body==objects[0]for body in objects),'Transport arms must deliver the same generated proposal'
 assert sum(r['completed_units']for r in readback)==counts['allocation_units']and sum(r['mmap_calls']for r in readback)==counts['mmap_calls']and all(r['mmap_calls']==r['munmap_calls']for r in readback)
 diagnostic=live.observed_control(raw,out)
 counts.update(primary_kvm_boots=primary_counts['kvm_boots'],primary_checks=primary_counts['checks'],diagnostic_kvm_boots=1,diagnostic_checks=diagnostic['checks'],observed_compiled_mmap_calls=diagnostic['mmap_calls'],observed_compiled_munmap_calls=diagnostic['munmap_calls'],live_source_compositions=len(arms),native_profile_units=8192*len(arms),native_profile_mmap_calls=12288*len(arms))
 counts['kvm_boots']+=1;counts['checks']+=diagnostic['checks'];counts['allocation_units']+=diagnostic['allocation_units'];counts['mmap_calls']+=diagnostic['all_mmap_calls'];counts['loaded_bodies']+=12;counts['released_graphs']+=12
 counts['total_completed_allocation_units']=counts['allocation_units']+counts['native_profile_units'];counts['total_mmap_calls_with_profile']=counts['mmap_calls']+counts['native_profile_mmap_calls']
 for name,data in [('native-profile',profiles),('live-arrival',arrivals),('live-compilation',commands),('sharing',sharing),('raw-readback',readback),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),data)
 raw_code=json.loads(gzip.decompress((raw/'raw-control-disassembly.json.gz').read_bytes()));assert not raw_code['calls']and not raw_code['tls'];write(out/'raw-control-code.csv',[dict(functions=len(raw_code['symbols']),direct_calls=0,tls_operands=0,scope=raw_code['scope'])])
 comparison=rows(out/'episode-comparisons.csv');totals=rows(out/'episode-totals.csv');components=rows(out/'cost-components.csv')
 for r in comparison:r['scope']='Guest profile+live composition/transfer+admission and episode/retirement charged; installed tools/startup/common setup excluded; no causal/lifetime profit'
 for r in components:
  if r['component']=='cold-load':r['component']='profile-live-proposal-admission'
 write(out/'episode-comparisons.csv',comparison);write(out/'cost-components.csv',components)
 phases=rows(out/'phase-scope.csv')
 for r in phases:
  if r['phase']=='cold-graph-load':r['phase']='profile-live-proposal-admission';r['note']='One guest clock; native profile, host composition/transfer wait and real admission once to first copy'
  if r['phase']=='component-source-composition':r['clock']='guest CLOCK_MONOTONIC';r['charged_to_agent']='True';r['note']='Included in guest wait; host command clocks not added'
 write(out/'phase-scope.csv',phases)
 questions=[('coverage','Same two source exports re-admit and are witnessed; zero new names','observed-entry.csv;admissions.csv;exports.csv','No new coverage epoch or all-eBPF closure'),('overhead','One controller and fresh identical proposal compare hex byte I/O with buffered binary delivery','live-arrival.csv;live-compilation.csv;episode-totals.csv','Four sequential primary boots; transport bundle, not isolated compiler or per-call price'),('switching','Chosen task keeps/refuses, spans input change and restores while shared-mm control stays native','sharing.csv;requests.csv;models.csv','Sequential tasks; API duration is not a machine-wide pause'),('safety','Received bytes equal fresh body in every arm; ordinary verifier, functional checks and release retained','checks.csv;releases.csv;observed-releases.csv','Framing is not verification; finite inputs/native memory owner retained'),('usefulness','Every signed charged episode, refusal and rollback remains','episode-comparisons.csv;episode-totals.csv','Fixed template heuristic; installed tools/startup/common setup excluded')]
 write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in questions])
 attempt=rows(out/'attempts.csv');attempt.append(dict(stage='KVM',arm='observed',rc=0,new_source_compositions=1,image_sha256=IMAGE,clock='CLOCK_MONOTONIC',actual_before='tsc',actual_after='tsc'));write(out/'attempts.csv',attempt)
 table='\n'.join(f"| {r['arm']} | {int(r['initial_keeps'])}/3 | {int(r['post_deployment_rollbacks'])} | {int(r['positive_signed_episodes'])}/3 | {int(r['sum_signed_saving_vs_faster_native_ns'])/1e9:+.3f} |"for r in totals)
 arrival_table='\n'.join(f"| {r['arm']} | {r['profile_and_preparation_ns']/1e6:.3f} | {r['live_compose_and_transfer_wait_ns']/1e6:.3f} | {r['admission_ns']/1e6:.3f} | {r['total_cold_ns']/1e6:.3f} | {r['host_nested_ns']/1e6:.3f} |"for r in arrivals)
 (out/'analysis.md').write_text(f'''# Proposal delivery and charged agent usefulness

Raw: `{raw.relative_to(ROOT)}/`. Five real KVM boots use one static controller, the same 4ef3acb80f74 kernel, 4 CPUs/2 GiB and unchanged verifier limits. Four primary boots compare **hex byte I/O** with **buffered binary I/O**, in hex-forward, binary-forward, binary-reverse, hex-reverse order. A fifth short binary boot observes actual compiled entries. Both transports explicitly use `-monitor none -serial stdio`, raw guest termios and the same existing 0.5-second host serial poll. Only the artifact's encoding/receive path differs within the controller. All five freshly compiled proposal objects are byte-identical and absent from initial guest filesystems. Original mmap, unchanged munmap, authority files, six two-export views and three copy placements per boot remain matched. [Actual arrivals](live-arrival.csv), [fresh commands](live-compilation.csv), [native profile](native-profile.csv), [attempts](attempts.csv).

After the same task actually profiles 4096 raw-hint and 4096 aligned native allocations, observed retries select the fixed existing scalar template. The host composes original Linux-derived IR in place and sends the derived object to that still-running kernel/PID. The generic artifact sender/receiver only frames bytes; the real existing loader/verifier must subsequently admit both component exports with real bodies and checked native callees. It adds no ordinary-call code, custom verifier/JIT or budget. Binary removes the hex expansion and per-byte consumer I/O together; this experiment does not isolate each of those effects. The earlier [hex-only live experiment](../task-agent-live/analysis.md), including both negative boot sums, remains an independent result.

| Boot | Profile/preparation ms | Guest wait ms | Admission ms | Total cold ms | Nested host ms |
|---|---:|---:|---:|---:|---:|
{arrival_table}

Adjacent **guest CLOCK_MONOTONIC** intervals sum exactly to cold wall. The wait includes serial polling, host compilation, delivery and guest receiving/output; nested host clocks are diagnostic and never added across clocks. This is a QEMU control-plane delivery comparison, not a compiler-only or production artifact-delivery price. Actual cold is charged once to the first consumed copy; final graph retirement once to the last. Installed tool/harness builds, startup and common backing/CLONE_VM setup remain excluded. [Cost partition](cost-components.csv), [phase scope](phase-scope.csv).

| Boot | Initial keeps | Later rollbacks | Positive charged episodes | Signed sum vs faster native s |
|---|---:|---:|---:|---:|
{table}

Every native-before, agent and native-after episode completes the same L/N/N/L useful work: 1,048,576 raw-hint units, two 65,536-unit aligned jobs and a 64-unit raw probe. All actual qualification, useful work, monitoring, requests, checking/reporting and native restoration between each agent's bounds are charged. A keep still needs all three 4096-unit trials to beat both original neighbors by more than 5%, use fewer actual mmap calls and project enough remaining saving to repay qualification plus the first cold charge. Early refusal stops measurement only after a failed conjunct. A retained view spans the real input change; monitoring then decides restore. [All models](models.csv), [matched useful jobs](native-work-matches.csv), [each signed episode and both native neighbors](episode-comparisons.csv), [independent raw sum](raw-readback.csv). Reversed copies and enclosing hex boots retain placement/history/shared-host variation; these are observations, not randomized causal savings, a production delivery speedup, or future/lifetime profit.

The selected process and held native control share actual CLONE_VM state with separate stacks, descriptor tables, PIDs and groups. A child write to the parent's private marker demonstrates sharing; its raw syscall worker never uses libc/TLS and closes inherited producer descriptors. Tasks execute sequentially. Data, exact addresses, restored VMA counts, actual calls/retries, complete work and native-control behavior remain checked. [Sharing](sharing.csv), [compiled child diagnostic](raw-control-code.csv). All {counts['checks']:,} checks pass and all {counts['released_graphs']} actual graph instances release. The primary plus short diagnostic jobs complete {counts['allocation_units']:,} units, with {counts['native_profile_units']:,} additional charged native profiling units reported separately. [Counts](counts.csv), [functional samples](samples.csv), [release observations](releases.csv).

The separate binary probe boot witnesses {diagnostic['mmap_calls']} compiled mmap and {diagnostic['munmap_calls']} compiled munmap entries across all twelve slots on the selected PID, zero native-control hits; its instrumented timings enter no benefit table. [Witnesses](observed-entry.csv), [diagnostic checks](observed-checks.csv), [diagnostic releases](observed-releases.csv). The memory case remains one existing bounded no-hook component with two exports; the total algorithm demonstration count remains two. No new distinct whole-image links or closure-complete claim. Native Linux retains permissions, locking and lifetime authority; finite checks do not establish arbitrary shared-state correctness or policy security equivalence.

[Five research questions](research-questions.csv) preserve separate scopes. [Matched ordinary mmap/munmap costs](../task-component-cost/analysis.md) remain whole-call measurements against native; isolated binding cost is unmeasured. [Switching progress tails](../task-switch-matrix/analysis.md) remain unresolved. [Synchronous selection duration](publication-cost.csv) is neither ordinary-call price nor a machine-wide pause bound. No new kernel, KOperation or budget; inherited 2048 subprograms versus upstream 256 and million instructions remain unchanged. Raw contains compressed source/prepared/initial-guest/derived-arrival archives, exact commands, serial, verifier metadata and all tables. No canonical IR/BTF/image copied. Replay `run.py --prepare`, each `--state STATE --arm ARM`, then `report.py --raw RAW --out OUT`.
''')
 attempts_file=raw/'reader-attempts.json.gz'
 if attempts_file.exists():
  write(out/'reader-attempts.csv',json.loads(gzip.decompress(attempts_file.read_bytes())))
  with(out/'analysis.md').open('a')as f:f.write('\nThe first offline byte-control attempt used a temporary raw path outside the repository and stopped in an intermediate analysis path formatter before reaching its intended assertion. A temporary subtree under the owned build repairs the control harness;genuine raw and all KVM outcomes are unchanged. [Attempts](reader-attempts.csv) retain both host attempts.\n')
 control=raw/'reader-controls.json.gz'
 if control.exists():
  records=json.loads(gzip.decompress(control.read_bytes()));assert all(r['rejected']for r in records);write(out/'reader-controls.csv',records)
  with(out/'analysis.md').open('a')as f:f.write('\nOffline controls falsify arrived bytes or remove the first cold charge; both refuse extraction. [Controls](reader-controls.csv) add no KVM result.\n')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  r=json.loads(gzip.decompress(receipt.read_bytes()));write(out/'retirement.csv',r['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit `'+r['result_commit']+'` was pushed, '+str(r['archives_compared'])+' archived build members matched. The completed owned build and older call-cost full raw were removed after pushed analysis/CSV readback. [Retirements](retirement.csv) record allocated file bytes, not net physical reclamation. Latest live-proposal/transport full raws, six frozen inputs and the active census remain.\n')
 return counts

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()
