#!/usr/bin/env python3
"""Extract the frozen result-refusal cut and unused-entry ABI replay."""
import argparse,csv,gzip,json,sys,tempfile
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.link.named_cohort import collect,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();raw=a.raw;out=a.out;out.mkdir(parents=True,exist_ok=True)
 frozen=read(raw/'frozen-class.json.gz')
 shapes=list(csv.DictReader((raw/'native-shapes.tsv').open(),delimiter='\t'))
 assert len(shapes)==len(frozen) and {r['symbol']for r in shapes}=={r['function']for r in frozen}
 write(out/'native-result-class.csv',shapes)
 counts=Counter(r['abi_signature'].split(' (')[0]for r in shapes)
 write(out/'result-shapes.csv',[dict(result=k,functions=v)for k,v in sorted(counts.items())])
 source=read(raw/'source/verified.json.gz');outcomes=[];summary=[];boots=[]
 headline=read(raw/'headline-input.json.gz')
 assert not headline['already_linked']
 for arm,catalog,run in [('before','source','link-run'),('after','after','after-link-run')]:
  prepared=read(raw/catalog/'prepared.json.gz');directory=raw/run
  with tempfile.TemporaryDirectory()as temp:
   path=Path(temp)/'catalog.json';path.write_text(json.dumps(prepared))
   functions,metrics=collect(directory,path,out/arm/'live')
  replies=[json.loads(line)for line in gzip.decompress((directory/'compiled/command-replies.jsonl.gz').read_bytes()).splitlines()]
  first={r['function']:r for r in replies[0]['functions']}
  for row in source:
   offer=next(r for r in prepared if r['function']==row['function']);reply=first[row['function']]
   outcomes.append(dict(arm=arm,function=row['function'],compiled=row['ready'],
    source_admission=row.get('verdict',{}).get('load_verification','not attempted'),
    prepared=offer['status'],link_stage=reply['stage'],errno=reply['errno'],
    reason=offer.get('reason',reply['reason']).split('\n')[0]))
  calls=sum(int(r['execution_hits'])for r in functions)
  timing=read(directory/'guest-throughput.json.gz');assert all(r['ok']for r in timing['arms'])
  summary.append(dict(arm=arm,selected=len(source),compiled=sum(r['ready']for r in source),
   admitted=sum(r.get('verdict',{}).get('load_verification')=='admitted'for r in source),
   linked=len(functions),observed_functions=sum(int(r['execution_hits'])>0 for r in functions),
   observed_calls=calls,new_names=len(functions),
   frozen_previous_union=headline['baseline_linked'],frozen_union=headline['baseline_linked']+len(functions),
   entry_byte_checks=metrics['entry_byte_checks'],restored=metrics['normal_restored'],
   workload_windows=metrics['named_workload_windows'],guest_wall_seconds=timing['wall_seconds'],
   new_links_per_guest_hour=len(functions)*3600/timing['wall_seconds'],
   scope=timing['scope'],per_function_differential='not measured; aggregate workload equality only',
   per_call_cost='unmeasured'))
  for kind in ['native','compiled']:
   command=read(directory/(kind+'-command.json.gz'));assert '-enable-kvm'in command['argv']
   boots.append(dict(arm=arm,kind=kind,image_sha256=command['image_sha256'],
     command=str(Path(run)/(kind+'-command.json.gz')),serial=str(Path(run)/(kind+'-serial.log.gz'))))
 assert [r['linked']for r in summary]==[0,1]and summary[1]['observed_calls']==16
 before=gzip.decompress((raw/'link-run/compiled/candidate1.verifier.gz').read_bytes()).decode()
 assert "arg#0 reference type('UNKNOWN ') size cannot be determined"in before
 assert "Caller passes invalid args"in before
 assert [r['active']for r in [json.loads(x)for x in gzip.decompress((raw/'after-link-run/compiled/command-replies.jsonl.gz').read_bytes()).splitlines()]]==[['umount_check'],[],['umount_check'],[]]
 host=read(raw/'passing-host-controls/summary.json.gz');assert host['return_and_state_match']and not host['kvm']
 write(out/'outcomes.csv',outcomes);write(out/'summary.csv',summary);write(out/'workload-boots.csv',boots)
 write(out/'host-controls.csv',host['controls'])
 write(out/'host-summary.csv',[dict(controls=len(host['controls']),state_pairs=host['host_state_pairs'],return_and_state_match=True,kvm=False)])
 print(json.dumps(summary))

if __name__=='__main__':main()
