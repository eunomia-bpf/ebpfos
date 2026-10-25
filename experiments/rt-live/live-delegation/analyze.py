#!/usr/bin/env python3
"""Read post-launch named offers, worker delegation and fixed application prices."""
import argparse,csv,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write
from runtime.link.pipeline import check_plan

def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.decompress(p.read_bytes()).decode().splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['raw','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/cli_analyze.py'),'--raw',str(a.raw),'--out',str(a.out/'price')],check=True)
 lifetimes=[];handoffs=[];boot=[];checks=[]
 for run in ['socket-diagnostic','observed','priced-1','priced-2']:
  d=a.raw/run
  for arm in ['native','compiled']:
   command=read(d/(arm+'-command.json.gz'));assert '-enable-kvm'in command['argv']
   boot.append(dict(run=run,arm=arm,accepted=run!='socket-diagnostic',launch_rc=int(gzip.decompress((d/arm/'launch.rc.gz').read_bytes())),image_sha256=command['image_sha256']))
  if run=='socket-diagnostic':
   assert read(a.raw/(run+'-run-result.json.gz'))['rc']==1
   assert int(gzip.decompress((d/'native/launch.rc.gz').read_bytes()))==4
   continue
  check_plan(read(d/'plan.json.gz'),d);assert read(a.raw/(run+'-run-result.json.gz'))['rc']==0
  sequence=[json.loads(v)for v in gzip.decompress((d/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  assert len(sequence)==14
  assert [v['op']for v in sequence]==['link','link','spawn','link','offer_view','link','offer_view','unlink','commit','retire','offer_view','join','retire','status']
  assert all(not v['errno']for v in sequence)
  root=sequence[2]['pid'];assert sequence[2]['ready']and sequence[2]['view_channel']
  assert [{v['candidate']for v in sequence[i]['bindings']}for i in [0,1,3,5]]==[{0,1},{2,3},{4,5},{6,7}]
  for i,position,index,versions,candidates in [(4,3,3,3,{4,5}),(6,4,4,4,{6,7}),(10,0,5,None,set())]:
   row=sequence[i];assert row['pid']==root and row['acknowledged']and row['delivered']and row['view_index']==index
   view=row['offered_view'];assert view['history']==position
   assert {v['candidate']for v in view['bindings']}==candidates
   assert all(v['version']==versions for v in view['bindings'])
   handoffs.append(dict(run=run,command=i,pid=root,index=index,bindings=json.dumps(view['bindings'])))
  assert sequence[8]['history_depth']==0 and not sequence[8]['bindings']
  retirement=sequence[9];assert {v['candidate']for v in retirement['retired']}==set(range(8))and retirement['detached_observers']==0
  assert sequence[11]['children_drained']and sequence[11]['pid']==root
  assert not sequence[12]['retired']and sequence[12]['detached_observers']==(8 if run=='observed'else 0)
  final=sequence[-1];assert not final['active']and final['history_depth']==0
  assert len(final['programs'])==8 and len({v['program_id']for v in final['programs']})==8
  assert all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
  lifetimes.extend(dict(run=run,polls=final['lifetime_polls'],**v)for v in final['programs'])
  for arm in ['native','compiled']:
   for group in range(2):
    offered=table(d/arm/f'offers-{group}.csv.gz');app=table(d/arm/f'applications-{group}.csv.gz')
    assert len(offered)==2 and {r['pid']for r in offered}=={r['pid']for r in app}
    checks.extend(dict(run=run,arm=arm,group=group,policy=v['policy'],slot=v['index'],pid=v['pid'],selection_trial_exercised=arm=='compiled',trial_returned_to_native=True,retained_file_alias_checks=2,errors=v['errors'])for v in offered)
 calls=rows(a.out/'price/entry-attribution.csv');cli=[r for r in calls if r['kind'].startswith('CLI')]
 assert {v['version']for v in cli}=={'3','4'}and all(int(v['calls'])>0 for v in cli)
 assert {(v['group'],v['version'],v['function'])for v in cli}=={(g,v,f)for g in ['0','1']for v in ['3','4']for f in ['__x64_sys_mmap','__x64_sys_munmap']}
 tests=gzip.decompress((a.raw/'host-controls.log.gz').read_bytes()).decode();assert 'Ran 80 tests'in tests and 'OK (skipped=1)'in tests
 final_tests=gzip.decompress((a.raw/'final-control.log.gz').read_bytes()).decode();assert 'Ran 7 tests'in final_tests and '\nOK\n'in final_tests
 write(a.out/'controls.csv',[dict(distinct_cases=80,passed=79,skipped=1,changed_descriptor_reuse_control_rechecked=7,scope='host real pipes/files/ownership;no host BPF execution')])
 for name,data in [('lifetimes',lifetimes),('offers',handoffs),('boots',boot),('worker-trials',checks)]:write(a.out/(name+'.csv'),data)
 price=rows(a.out/'price/acceptance.csv')[0];write(a.out/'summary.csv',[dict(KVM_boots=8,accepted_boots=6,diagnostic_boots=2,persistent_groups_per_guest=2,fresh_candidate_roots_after_worker_launch=4,retired_candidate_roots_per_compiled_guest=8,
  compiled_calls=price['compiled_calls'],CLI_calls=price['CLI_descendant_calls'],fresh_CLI_versions='3;4',source_policy_versions=2,new_names=0,per_call_cost='unmeasured',all_tested_uniform_medians_beaten=price['all_uniform_medians_beaten'],all_paired_intervals_below_parity=price['all_paired_intervals_below_parity'],independent_mutable_algorithms='unaccepted',full_PoCs_5_6='unaccepted')])
 write(a.out/'headline.csv',[read(a.raw/'headline-before.json.gz')])
 write(a.out/'compatibility.csv',[
  dict(obligation='representation',checked='same image/BTF;original/eager graphs;bothgroups same read-only inode with retained alias',limit='lower VM writer still native;no independently compiled mutable algorithm'),
  dict(obligation='synchronization and lock order',checked='single cold owner andserialized pipes;alias equal during trial and afterrestore;concurrent CLI queries match native',limit='native VM/SQLite synchronization;read-only database'),
  dict(obligation='ownership and lifetimes',checked='independent source transfer pin;CLOEXEC receiving leases;all producer/root leases released before query windows;final8 IDs ENOENT',limit='lost-ack retention/FD reuse host controls;no physical-page reclamation'),
  dict(obligation='callbacks',checked='synchronous typed imports andremovable probes',limit='queued compiled callbacks untested'),
  dict(obligation='in-flight calls',checked='two persistent worker PIDs trial/restore fresh versions at idle boundaries then ordinary CLI descendants execute bothfreshgraphs',limit='no remote retargeting or held compiled kernel frame'),
  dict(obligation='migration',checked='layouts unchanged',limit='migration unexercised'),
  dict(obligation='rollback',checked='four worker trial rollbacks percompiledguest retain aliases;producer journal commits before final release',limit='no new shared-state effect inverse or SQL write rollback')])
 for q in a.out.rglob('*.csv'):assert q.stat().st_size<=1000000
 print(json.dumps(rows(a.out/'summary.csv')[0]))
if __name__=='__main__':main()
