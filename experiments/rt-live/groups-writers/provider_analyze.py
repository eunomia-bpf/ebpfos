#!/usr/bin/env python3
"""Read the bounded original credential-provider attempt; no execution inference."""
import argparse,gzip,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.named_cohort import write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 root=a.raw/'source';final=read(root/'verified.json.gz');prepared={r['function']:r for r in read(root/'prepared.json.gz')};data=[]
 for row in final:
  verdict=row.get('verdict',{});offer=prepared[row['function']]
  reason=offer.get('reason','').split('\n')[0]
  data.append(dict(function=row['function'],compiled=row.get('ready',False),load_verification=verdict.get('load_verification','not attempted'),instruction=verdict.get('load_verifier_instruction',''),component_imports=';'.join(row.get('component_imports',[])),status=offer['status'],stage=offer['stage'],reason=reason))
 assert len(data)==3 and sum(r['load_verification']=='admitted'for r in data)==1
 assert all(r['status']=='native'for r in data)
 logs=sorted(root.rglob('*.serial.gz'));assert len(logs)==3
 boots=[]
 for path in logs:
  body=gzip.decompress(path.read_bytes());assert b'"-enable-kvm"' in body and b'WK_COMPLETE' in body
  boots.append(dict(path=str(path.relative_to(a.raw)),sha256=hashlib.sha256(body).hexdigest(),purpose='source admission only; no function execution or differential claim'))
 write(a.out/'outcomes.csv',data);write(a.out/'boots.csv',boots)
 write(a.out/'summary.csv',[dict(selected=3,compiled=2,admitted=1,source_check_KVM_boots=len(boots),linked=0,new_linked_names=0,compiled_workload_calls=0,native_differential='not run; no entry emitted',per_call_cost='unmeasured',independent_mutable_algorithms='unaccepted')])
 print(json.dumps(data))
if __name__=='__main__':main()
