#!/usr/bin/env python3
"""Read the inherited crypto experiment, including completed WK continuation arms."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,csv,gzip,json,statistics,re
R=Path(__file__).resolve().parents[2]
def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(text(p).splitlines()))
def role(group,arm,version):
 if arm.startswith('native'):return 'native'
 if arm.startswith('identical'):return 'copy-'+str(version)
 return ('revised' if str(version)=='1' else 'original') if group.endswith('repeat-01') else ('original' if str(version)=='1' else 'revised')
def main():
 a=argparse.ArgumentParser();a.add_argument('--raw',type=Path,required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();primary=x.raw/'primary';out=x.out;out.mkdir(parents=True,exist_ok=True)
 completed=[];cases=[];refusals=[];jobs=[];coverage=[];decisions=[];switches=[];releases=[];admissions=[]
 for group in ['ordinary/repeat-00','ordinary/repeat-01','coverage']:
  arms=['native-plain','identical-plain','policy-plain'] if group.startswith('ordinary') else ['native-counted','policy-counted']
  for arm in arms:
   p=primary/group/arm
   if not (p/'summary.json.gz').is_file():continue
   summary=json.loads(text(p/'summary.json.gz'));assert summary['errors']==int(text(p/'controller.rc.gz'))==0 and summary['functions']==339
   cmd=json.loads(text(primary/group/(arm+'-command.json.gz')));assert '-enable-kvm' in cmd['argv'] and cmd['image_sha256']=='9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d'
   assert [text(p/('clock-'+part+'.gz')).strip() for part in ['before','after']]==['tsc','tsc']
   entries=rows(p/'entry-bytes.csv.gz');assert all(r['matched']=='1' for r in entries)
   checks=rows(p/'checks.csv.gz');assert all(r['passed']=='1' for r in checks)
   work=rows(p/'workloads.csv.gz');assert len(work)==10 and all(r['rc']=='0' for r in work)
   key=dict(group=group,arm=arm)
   jobs.extend(dict(**key,policy=role(group,arm,r['version']),**r) for r in work)
   fixed={'extra-'+r['sequence']:r for r in work if r['workload']=='memory-mappings'}
   actual_loads=rows(p/'loads.csv.gz');admissions.extend(dict(**key,**r) for r in actual_loads)
   assert all(r['rc']=='0' for r in actual_loads)
   completed.append(dict(**key,installed=0 if summary['native'] else 339,healthy_loads=len(actual_loads),entry_checks=len(entries),fixed_jobs=10,errors=0))
   for q in sorted(p.glob('*-crypto.csv.gz')):
    stem=q.name.removesuffix('-crypto.csv.gz')
    if stem.startswith('concurrent-extra-'):phase,version='concurrent',''
    elif stem=='recovery-extra':phase,version='recovery','0'
    elif stem.startswith('live-'):phase,version=('before-refusal' if stem.startswith('live-before-') else 'after-refusal'),stem.split('-')[2]
    else:phase,version='fixed',fixed[stem]['version']
    policy='changing' if phase=='concurrent' else 'native' if phase=='recovery' else role(group,arm,version)
    rr=rows(q);assert len(rr)==6 and [int(r['case']) for r in rr]==list(range(6))
    for mode in ['default-locked','explicit-unlock']:
     ss=[r for r in rr if r['mode']==mode];assert [int(r['message_bytes']) for r in ss]==[64,1024,16384]
     assert len({r['state_address'] for r in ss})==1 and [int(r['counter']) for r in ss]==[4608,9216,13824]
    for r in rr:
     assert r['warm_updates']=='512' and r['updates']=='4096' and r['cow_checks']=='2' and r['authentication_refusals']==r['data_ok']=='1'
     assert int(r['end_ns'])-int(r['begin_ns'])==int(r['duration_ns'])>0
     assert int(r['locked_kb'])==(4 if r['mode']=='default-locked' else 0)
     cases.append(dict(**key,phase=phase,block=stem,version=version,policy=policy,**r))
    release=rows(p/(stem+'-cleanup.csv.gz'));assert len(release)==2
    assert all(r['allocations_freed']=='1' and r['remaining_user_page_vmas']==r['final_locked_kb']=='0' and r['data_ok']=='1' for r in release)
    releases.extend(dict(**key,block=stem,phase=phase,**r) for r in release)
    probes=rows(p/(stem+'-access.csv.gz'));assert len(probes)==18 and all(r['passed']=='1' and r['signal'] in ['7','11'] for r in probes)
   changes=rows(p/'switch.csv.gz');switches.extend(dict(**key,**r) for r in changes)
   if not summary['native']:
    rr=rows(p/'live-refusal.csv.gz');assert len(rr)==6
    for r in rr:
     assert r['admission_rc']=='-13' and r['before_work_rc']==r['after_work_rc']=='0' and r['reported_state']==r['active_version'] and r['entry_matched']=='1'
     assert "invalid mem access 'scalar'" in text(p/('live-faulty-'+r['active_version']+'-'+r['attempt']+'.verifier.gz'))
     refusals.append(dict(**key,policy=role(group,arm,r['active_version']),**r))
   if arm.endswith('counted'):
    hits=rows(p/'hits.csv.gz');ds=rows(p/'decisions.csv.gz');total=sum(int(r['entries']) for r in hits)
    assert total==sum(int(r['entries']) for r in ds) and not sum(int(r['entries']) for r in ds if r['key']=='512')
    misses=rows(p/'observer-misses.csv.gz');assert not sum(int(r['recursion_misses']) for r in misses)
    coverage.append(dict(**key,entries=total,returns=total,decode_errors=0,recursion_misses=0))
    for r in ds:
     n=int(r['entries'])
     if not n:continue
     value=int(r['key']);encoding=value%8;value//=8;c=value%8;value//=8;slot=value%2;phase=value//2
     assert c<6 and phase<4
     version=0 if summary['native'] else slot+1
     decisions.append(dict(**key,case=c,phase=phase,version=version,policy=role(group,arm,version),cpu=r['cpu'],high_map_count=encoding//4,multiple_mm_users=(encoding%4)//2,returned_true=encoding%2,calls=n))
 overlap=[];refusal_order=[]
 for item in switches:
  if item['step'].startswith('loaded-switch-'):
   loops=[c for c in cases if c['group']==item['group'] and c['arm']==item['arm'] and c['phase']=='concurrent']
   overlap.append(dict(group=item['group'],arm=item['arm'],step=item['step'],operation=item['operation'],result=item['result'],intersecting_case_loops=sum(int(item['begin_ns'])<=int(c['end_ns']) and int(item['end_ns'])>=int(c['begin_ns']) for c in loops)))
 for refusal in refusals:
  after=[c for c in cases if c['group']==refusal['group'] and c['arm']==refusal['arm'] and c['block']=='live-after-'+refusal['active_version']+'-'+refusal['attempt']]
  assert len(after)==6
  lo=min(int(c['begin_ns']) for c in after);hi=max(int(c['end_ns']) for c in after)
  publications=[item for item in switches if item['group']==refusal['group'] and item['arm']==refusal['arm'] and item['operation'] in ['1','4'] and item['result']=='0']
  assert not [item for item in publications if int(item['begin_ns'])<hi and int(item['end_ns'])>=lo]
  following=min(int(item['begin_ns']) for item in publications if int(item['begin_ns'])>hi)
  refusal_order.append(dict(group=refusal['group'],arm=refusal['arm'],active_version=refusal['active_version'],attempt=refusal['attempt'],work_begin_ns=lo,work_end_ns=hi,next_publication_begin_ns=following,intervening_publications=0))
 benefit=[]
 for group in ['ordinary/repeat-00','ordinary/repeat-01']:
  for c in range(6):
   selected=[r for r in cases if r['group']==group and r['phase']=='fixed' and int(r['case'])==c]
   cost={k:[float(r['ns_per_pair']) for r in selected if r['policy']==k] for k in ['native','original','revised','copy-1','copy-2']}
   if not all(cost.values()):continue
   assert [len(cost[k]) for k in cost]==[2,1,1,1,1]
   benefit.append(dict(group=group,case=c,mode=selected[0]['mode'],message_bytes=selected[0]['message_bytes'],native_ns=statistics.median(cost['native']),original_ns=cost['original'][0],revised_ns=cost['revised'][0],revised_over_original=cost['revised'][0]/cost['original'][0],copy_second_over_first=cost['copy-2'][0]/cost['copy-1'][0]))
 for name,rr in [('completions',completed),('cases',cases),('refusals',refusals),('jobs',jobs),('coverage',coverage),('decisions',decisions),('switches',switches),('releases',releases),('benefit',benefit),('overlap',overlap),('refusal-order',refusal_order)]:
  if not rr:continue
  p=out/(name+'.csv')
  with p.open('w') as f:
   w=csv.DictWriter(f,fieldnames=list(rr[0]),lineterminator='\n');w.writeheader();w.writerows(rr)
  assert p.stat().st_size<=1000000,p
 counts=dict(completed_primary_guests=len(completed),planned_primary_guests=8,diagnostic_guests=1,fixed_jobs=len(jobs),healthy_loads=len(admissions),entry_checks=sum(r['entry_checks'] for r in completed),commands=len(cases)//6,cases=len(cases),measured_crypto_pairs=sum(int(r['updates']) for r in cases),COW_checks=sum(int(r['cow_checks']) for r in cases),access_faults=len(cases)*3,authentication_refusals=len(cases),allocations_freed=len(releases),actual_active_faulty_refusals=len(refusals),counted_guests=len(coverage),loaded_switch_requests=len(overlap),intersecting_switch_requests=sum(r['intersecting_case_loops']>0 for r in overlap),after_refusal_pairs=sum(int(r['updates']) for r in cases if r['phase']=='after-refusal'),native_recovery_pairs=sum(int(r['updates']) for r in cases if r['phase']=='recovery'),readback_KVM_calls=0)
 p=out/'counts.csv'
 with p.open('w') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['metric','value']);w.writerows(counts.items())
 print(json.dumps(counts,sort_keys=True))
if __name__=='__main__':main()
