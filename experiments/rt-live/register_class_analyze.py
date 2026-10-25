#!/usr/bin/env python3
"""Extract register-class refresh and structured refusal delivery in scoped KVM."""
import argparse,csv,gzip,io,json,sys,tempfile
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.link.named_cohort import collect,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def short_reason(text):
 lines=text.splitlines()
 return next((line for line in lines if 'unresolved indirect call in 'in line),lines[0]if lines else'')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);raw=a.raw
 scope=read(raw/'scope.json.gz');assert len(scope)==43 and all(r['currently_linked']=='0'and r['reason_class']=='emit: native_register_limit'for r in scope)
 names={r['function']for r in scope};source=read(raw/'source/verified.json.gz');assert {r['function']for r in source}==names
 before={r['function']:r for r in read(raw/'prepared-before.json.gz')};after={r['function']:r for r in read(raw/'source/prepared.json.gz')}
 assert names==set(before)==set(after)and all(before[n]['status']==after[n]['status']=='native'for n in names)
 changed=[n for n in names if before[n].get('reason')!=after[n].get('reason')];assert len(changed)==8
 assert all(before[n]['reason']=='emit: 1'for n in changed)
 assert Counter(after[n]['reason']for n in changed)=={'emit: native_register_limit':7,'emit: source_prototype_layout':1}
 control=read(raw/'control/prepared.json.gz');assert len(control)==1 and control[0]['function']=='umount_check'and control[0]['status']=='emitted'
 with tempfile.TemporaryDirectory()as temporary:
  catalog=Path(temporary)/'catalog.json';catalog.write_text(json.dumps([*after.values(),*control]));functions,metrics=collect(raw/'live-run',catalog,a.out/'live')
 assert len(functions)==1 and functions[0]['function']=='umount_check'
 commands=[json.loads(line)for line in gzip.decompress((raw/'live-run/compiled/command-replies.jsonl.gz').read_bytes()).splitlines()]
 assert [r['active']for r in commands]==[['umount_check'],['umount_check'],['umount_check'],[],['umount_check'],[]]
 refused=commands[1];assert refused['errno']==-125 and not refused['recovery_pending']and len(refused['functions'])==43
 replies={r['function']:r for r in refused['functions']};assert set(replies)==names
 assert all(r['errno']==-2 and not r['applied']and r['reason']=='not_verified_current_image'and r['stage']=='catalog'for r in replies.values())
 assert all(replies[n]['preparation_reason']==after[n]['reason']for n in names)
 assert all(replies[n].get('preparation_stage')==after[n].get('stage')for n in names)
 reports={r['function']:r for r in read(raw/'register-reports.json.gz')};outcomes=[]
 for row in source:
  n=row['function'];v=row.get('verdict',{});report=reports.get(n,{})
  stage=('compile'if not row['ready']else v.get('load_verification','not attempted'))
  reason=after[n]['reason']
  outcomes.append(dict(function=n,compiled=row['ready'],driver_admission=v.get('load_verification','not attempted'),entry_status=after[n]['status'],before_reason=short_reason(before[n]['reason']),after_reason=short_reason(reason),register_status=report.get('status','not reached'),native_arguments=report.get('native_arguments','not reached'),erased_native_arguments=report.get('erased_native_arguments',0),live_reason=replies[n]['reason'],live_preparation_reason=short_reason(replies[n]['preparation_reason']),refusal_stage=stage,diagnostic_improved=n in changed,linked=False))
 write(a.out/'outcomes.csv',sorted(outcomes,key=lambda r:r['function']))
 write(a.out/'diagnostic-changes.csv',[r for r in outcomes if r['diagnostic_improved']])
 write(a.out/'refusal-stages.csv',[dict(stage=k,functions=v)for k,v in sorted(Counter(r['refusal_stage']for r in outcomes).items())])
 classes=Counter(r['after_reason']for r in outcomes if r['driver_admission']=='admitted')
 write(a.out/'entry-refusals.csv',[dict(reason=k,functions=v)for k,v in sorted(classes.items())])
 write(a.out/'register-reports.csv',read(raw/'register-reports.json.gz'))
 ledger=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'headline-input.csv.gz').read_bytes()).decode())));assert any(r['function']=='umount_check'for r in ledger)
 write(a.out/'headline.csv',[dict(frozen_linked_names=len(ledger),new_names=0,after_own_delta=len(ledger),active_together=1,existing_control='umount_check',scheduler_gain=0,BusyBox_gain=0)])
 boots=[]
 for phase in ['source','control']:
  serials=list((raw/phase/'verify/kvm').glob('*.serial.gz'));assert len(serials)==1 and b'-enable-kvm'in gzip.decompress(serials[0].read_bytes())
  boots.append(dict(phase=phase,arm='source admission',boots=1,execution_credit=False))
 for arm in ['native','compiled']:
  cmd=read(raw/'live-run'/(arm+'-command.json.gz'));assert '-enable-kvm'in cmd['argv'];boots.append(dict(phase='live-run',arm=arm,boots=1,image_sha256=cmd['image_sha256'],execution_credit=True))
 assert len({r['image_sha256']for r in boots if 'image_sha256'in r})==1
 write(a.out/'boots.csv',boots)
 timing=read(raw/'live-run/guest-throughput.json.gz');assert all(r['ok']for r in timing['arms'])
 summary=dict(selected=43,compiled=sum(r['ready']for r in source),driver_admitted=sum(r.get('verdict',{}).get('load_verification')=='admitted'for r in source),class_entries_prepared=0,class_entries_linked=0,source_admission_gain='not a matched WK comparison',primary_diagnostics_improved=8,live_refusals_with_details=43,existing_active_control=1,control_calls=int(functions[0]['execution_hits']),new_linked_names=0,new_links_per_guest_hour=0,guest_wall_seconds=timing['wall_seconds'],KVM_boots=4,entry_byte_checks=metrics['entry_byte_checks'],workload_windows=metrics['named_workload_windows'],restored=metrics['normal_restored'],per_call_cost='unmeasured')
 assert summary['compiled']==41 and summary['driver_admitted']==9 and summary['control_calls']==32
 write(a.out/'summary.csv',[summary]);print(json.dumps(summary))

if __name__=='__main__':main()
