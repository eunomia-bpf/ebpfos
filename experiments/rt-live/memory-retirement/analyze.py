#!/usr/bin/env python3
"""Read the held-writer controller unlink through the common runtime receipts."""
import argparse,csv,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);run=a.raw/'final'
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/crash_analyze.py'),'--raw',str(a.raw),'--out',str(a.out),'--effect-trials','--inverse-failures','--memory-unmap'],check=True)
 requests=[json.loads(r)for r in gzip.decompress((run/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
 replies=[json.loads(r)for r in gzip.decompress((run/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
 assert len(requests)==len(replies)==14
 assert [r['op']for r in replies]==['status']*3+['link','link','spawn','unlink']+['rollback']*3+['status','offer_view','join','status']
 assert [r['errno']for r in replies]==[-95,-22]+[0]*12
 assert all('counts'not in r for r in replies[:3])
 assert replies[5]['ready']and replies[5]['view_channel']and not replies[5]['children_drained']
 assert requests[5]['inherit_views']==[0,1,2]
 assert all(r['applied']and not r['errno']for r in replies[6]['functions'])
 assert replies[7]['bindings']==replies[4]['bindings']and replies[8]['bindings']==replies[3]['bindings']
 for i in [9,10,13]:
  assert replies[i]['active']==replies[i]['bindings']==[]and replies[i]['history_depth']==0
  assert replies[i]['selection_known']and not replies[i]['recovery_pending']
 assert replies[11]['acknowledged']and replies[11]['delivered']and replies[11]['view_index']==3
 assert replies[11]['offered_view']==dict(history=0,bindings=[])
 assert replies[11]['pid']==replies[5]['pid']==replies[12]['pid']and replies[12]['children_drained']
 def counts(reply):
  data=reply['counts'];result={(r['function'],int(r['version'])):int(r['calls'])for r in data}
  assert len(result)==len(data)==4 and all(v>=0 for v in result.values())
  return result
 before=counts(replies[10]);after=counts(replies[13]);assert set(before)==set(after)
 final={}
 for row in table(run/'compiled/session-0/call-counts.csv.gz'):
  key=(row['function'],int(row['version']));final[key]=final.get(key,0)+int(row['calls'])
 assert after==final
 cohort=sum(int(r['calls'])for r in rows(a.out/'live/task-counts.csv'))
 excluded=sum(int(r['calls'])for r in rows(a.out/'live/task-counts-excluded.csv'))
 assert sum(after.values())==cohort+excluded
 prior=read(a.raw/'before-reader-result.json.gz')
 assert prior['rc']==1 and 'assert after==final'in prior['stderr']
 write(a.out/'reader-correction.csv',[dict(scope='host readback only; no new guest',before='all observer counters compared with workload-only PID counters',after='all counters match final per-CPU export;workload and excluded PID totals remain separate',observer_all=sum(after.values()),workload=cohort,excluded=excluded)])
 deltas=[dict(function=name,version=version,before=before[(name,version)],after=after[(name,version)],post_controller_unlink_calls=after[(name,version)]-before[(name,version)])for name,version in sorted(before)]
 assert all(r['post_controller_unlink_calls']>0 for r in deltas)
 write(a.out/'post-unlink-calls.csv',deltas)
 write(a.out/'controller-history.csv',[dict(command=i,op=r['op'],errno=r['errno'],history_depth=r.get('history_depth',''),active=json.dumps(r.get('active',[])),bindings=json.dumps(r.get('bindings',[])))for i,r in enumerate(replies)])
 barriers=[]
 for arm in ['native','compiled']:
  local=table(run/arm/'controller-unlink.csv.gz');assert len(local)==8
  assert len({r['check']for r in local})==8 and all(r['errors']=='0'and r['exercised']==('1'if arm=='compiled'else'0')for r in local)
  barriers.extend(dict(arm=arm,**r)for r in local)
 write(a.out/'controller-barrier.csv',barriers)
 summary=rows(a.out/'summary.csv')[0]
 summary.update(post_controller_unlink_calls=sum(r['post_controller_unlink_calls']for r in deltas),controller_history_after_unlink=0,controller_active_after_unlink=0,controller_barrier_checks=8,new_timing_study=False)
 summary.update(observer_all_calls=sum(after.values()),excluded_nonworkload_calls=excluded)
 write(a.out/'summary.csv',[summary])
 # The mutable reader retains all original obligations; record the stronger
 # cold-controller lifetime check without promoting it to stack quiescence.
 obligations=rows(a.out/'compatibility.csv')
 obligations.append(dict(obligation='controller unlink and history drain',checked='both named exports unlinked;all three controller journals rolled back;held lock/waiter survive;four version/function counters advance afterward',limit='immutable task leases;service still owns resident programs;no physical reclamation or remote retargeting'))
 write(a.out/'compatibility.csv',obligations)
 write(a.out/'builds.csv',[dict(target=name,rc=read(a.raw/('build-'+name+'.json.gz'))['rc'])for name in ['controller','application']])
 artifacts=read(a.raw/'body-artifacts.json.gz');assert {r['version']for r in artifacts}=={'original','eager'}
 assert all('ksys_mmap_pgoff'in r['stdout']and '__ebpfos_native_packet_ksys_mmap_pgoff'not in r['stdout']for r in artifacts)
 write(a.out/'body-artifacts.csv',[{k:v for k,v in r.items()if k not in ['stdout','stderr']}for r in artifacts])
 assert read(a.raw/'run-result.json.gz')['rc']==0
 controls=read(a.raw/'host-controls.json.gz');assert controls['rc']==0 and 'Ran 59 tests'in controls['stderr']and 'skipped=1'in controls['stderr']
 write(a.out/'host-controls.csv',[dict(cases=59,passed=58,skipped=1,rc=0)])
 write(a.out/'headline.csv',[read(a.raw/'headline-before.json.gz')])
 for path in a.out.rglob('*.csv'):assert path.stat().st_size<=1000000
 print(json.dumps(summary))
if __name__=='__main__':main()
