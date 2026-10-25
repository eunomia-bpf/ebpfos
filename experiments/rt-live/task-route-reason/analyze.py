#!/usr/bin/env python3
"""Read the task-interface refusal distinction and its unchanged live workload."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/crash_analyze.py'),'--raw',str(a.raw),'--out',str(a.out),'--effect-trials','--inverse-failures','--memory-unmap'],check=True)
 records=rows(a.out/'live/named-commands.csv');replies=[json.loads(r['reply'])for r in records]
 assert [r['errno']for r in replies]==[0,0,0,0,0,-125,-125,0]
 missing=replies[5]['functions'];assert len(missing)==1
 assert missing[0]['reason']=='missing_native_entry'and missing[0]['stage']=='native_entry'and missing[0]['errno']==-2
 refused=replies[6]['functions'];vm=next(r for r in refused if r['function']=='vm_munmap')
 assert vm['reason']=='task_entry_unavailable'and vm['stage']=='cold_link'and vm['errno']==-2
 assert all(not r['applied']for r in refused)
 assert all(r['reason']=='component_incomplete'for r in refused if r['function']!='vm_munmap')
 assert replies[5]['active']==replies[6]['active']==replies[7]['active']==[]
 assert all(r['history_depth']==0 for r in replies[4:])
 write(a.out/'refusal-details.csv',[dict(command=5,**r)for r in missing]+[dict(command=6,**r)for r in refused])
 before=read(a.raw/'before-refusal.json.gz');assert before['reason']=='missing_native_entry'and before['errno']==-2 and before['stage']=='cold_link'
 write(a.out/'class-change.csv',[dict(arm='before',scope='task',**before),dict(arm='after',scope='task',**vm)])
 identity=read(a.raw/'identities.json.gz');write(a.out/'identities.csv',identity)
 source=read(a.raw/'source-identity.json.gz');write(a.out/'source.csv',[source])
 summary=rows(a.out/'summary.csv')[0];assert summary['compiled_calls']=='302'and summary['existing_entry_names']=='2'
 write(a.out/'scope.csv',[dict(KVM_boots=2,real_entries=2,compiled_calls=302,CLI_calls=131,missing_BTF_control_refusals=1,task_route_refusals=1,new_linked_names=0,lost_links=0,covered_through_linked_callers=0,per_call_cost='unmeasured',full_PoCs_5_6='unaccepted')])
 print(json.dumps(dict(real_entries=2,new_names=0,task_route_refusals=1)))
if __name__=='__main__':main()
