#!/usr/bin/env python3
"""Read the scoped PELT arrival and original credential-source follow-up."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.link.batch_report import report
from runtime.link.named_cohort import rows,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 first=report(a.raw/'busybox-intake/manifest.json.gz',a.raw/'busybox-prepare/functions.json.gz',a.raw/'run',a.out,a.raw/'baseline.json')
 assert first['new']==first['linked']==1 and first['union']==3701 and first['entry_checks']==5
 function=rows(a.out/'live/functions.csv');assert len(function)==1 and function[0]['function']=='__accumulate_pelt_segments'and function[0]['execution_hits']=='4642'
 old=read(a.raw/'prepare/functions.json.gz');assert len(old)==5 and all(x['status']=='native'for x in old)
 write(a.out/'scheduler-new-offers.csv',[{k:x.get(k,'')for k in ['function','module','status','stage','reason']}for x in old])
 background=[]
 for arm in ['native','compiled']:
  rs=table(a.raw/'run'/arm/'background-checks.csv.gz');assert rs and all(r['correct']=='1'for r in rs);background.extend(dict(arm=arm,**r)for r in rs)
 write(a.out/'background.csv',background);write(a.out/'background-summary.csv',[dict(arm=arm,checks=sum(r['arm']==arm for r in background))for arm in ['native','compiled']])
 final=report(a.raw/'groups-final-manifest.json.gz',a.raw/'groups-final-catalog.json.gz',a.raw/'groups-final-run',a.out/'groups-final',a.raw/'groups-baseline.json')
 assert final['new']==0 and final['linked']==2 and final['entry_checks']==10
 functions=rows(a.out/'groups-final/live/functions.csv');assert {r['function']for r in functions}=={'__accumulate_pelt_segments','groups_search'}
 replies=[json.loads(s)for s in gzip.decompress((a.raw/'groups-final-run/compiled/command-replies.jsonl.gz').read_bytes()).splitlines()]
 outcomes={x['function']:x for x in replies[0]['functions']}
 for name in ['in_group_p','in_egroup_p']:
  assert outcomes[name]['errno']==-95 and outcomes[name]['reason']=='execution_context'and outcomes[name]['stage']=='cold_link'and not outcomes[name]['applied']
 assert [set(r['active'])for r in replies]==[{'groups_search','__accumulate_pelt_segments'},set(),{'groups_search','__accumulate_pelt_segments'},set()]
 sources=[]
 for row in read(a.raw/'groups-retry/verified.json.gz'):
  assert row['ready']and row['verdict']['admitted']and row['verdict']['load_verification']=='admitted'
  sources.append(dict(function=row['function'],source=row['source_c'],selected_unit_sha256=row['source_sha256'],complete_load_admitted=True,prepared=True,runtime_linked=row['function']=='groups_search',runtime_refusal=''if row['function']=='groups_search'else'execution_context',new_linked_name=False))
 assert len(sources)==3;write(a.out/'credential-sources.csv',sources)
 checks=[];boots=[]
 for run in ['run','groups-run','groups-final-run']:
  for arm in ['native','compiled']:
   command=read(a.raw/run/(arm+'-command.json.gz'));assert '-enable-kvm'in command['argv']
   assert gzip.decompress((a.raw/run/arm/'launch.rc.gz').read_bytes()).strip()==b'0'
   boots.append(dict(run=run,arm=arm,KVM=True,scope='completed named workload pair'))
   if run=='run':continue
   rs=table(a.raw/run/arm/'credential-permissions.csv.gz');expected='18'if run=='groups-run'else'20'
   assert rs and all(x['errors']=='0'and x['users']=='2'and x['checks']==expected for x in rs)
   checks.extend(dict(run=run,arm=arm,**x)for x in rs)
 serial=gzip.decompress((a.raw/'groups-retry/verify/kvm/named-source-list.serial.gz').read_bytes()).decode()
 assert '-enable-kvm'in json.loads(serial.splitlines()[0])['argv']and'WK_COMPLETE'in serial
 boots.append(dict(run='groups-retry',arm='source admission',KVM=True,scope='three complete objects admitted;no native-entry execution credit'))
 write(a.out/'credential-checks.csv',checks);write(a.out/'boots.csv',boots)
 # Preserve the invalid duplicate offer and the missing-registry setup as
 # diagnostics;neither can establish a new function binding.
 attempts=[]
 for phase in ['groups-source','groups-retry']:
  rs=read(a.raw/phase/'compiled.json.gz')
  if phase=='groups-source':assert all(not x['ready']and'cannot read native set:'in x['diagnostic']for x in rs)
  attempts.append(dict(attempt=phase,roots=len(rs),compiled=sum(x['ready']for x in rs),classification='missing retained registry path'if phase=='groups-source'else'fresh complete source'))
 write(a.out/'credential-attempts.csv',attempts)
 summary=dict(KVM_boots=len(boots),new_linked_names=1,new_scheduler_names=1,new_BusyBox_path_names=1,first_actual_calls=4642,source_roots=3,complete_source_admissions=3,new_credential_links=0,credential_context_refusals=2,final_active_together=2,final_entry_byte_checks=10,permission_checks_final=sum(int(x['checks'])for x in checks if x['run']=='groups-final-run'),permission_checks_initial=sum(int(x['checks'])for x in checks if x['run']=='groups-run'),per_call_cost='unmeasured',individual_differentials='unmeasured',per_process_policy_gain='not remeasured',full_PoCs_5_6='unaccepted')
 write(a.out/'summary.csv',[summary]);assert all(p.stat().st_size<=1000000 for p in a.out.rglob('*.csv'));print(json.dumps(summary))
if __name__=='__main__':main()
