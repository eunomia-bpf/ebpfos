#!/usr/bin/env python3
"""Extract actual original comparator calls from native credential publication."""
import argparse,gzip,hashlib,json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.named_cohort import collect,rows,write

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);run=a.raw/'link-run'
    with tempfile.TemporaryDirectory()as temporary:
        catalog=Path(temporary)/'catalog.json';catalog.write_bytes(gzip.decompress((a.raw/'providers-source/prepared.json.gz').read_bytes()))
        functions,metrics=collect(run,catalog,a.out/'live')
    assert len(functions)==1 and functions[0]['function']=='gid_cmp'and int(functions[0]['execution_hits'])==136300
    expected=(b'updates,32,retained-credential-checks,32,sorted-gids,8224,checksum,2113568\n'+('0 '+' '.join(str(2*i+1)for i in range(257))+'\n').encode())
    checks=[]
    for row in rows(a.out/'live/named-workload.csv'):
        path=run/row['arm']/('workload-'+row['phase']+'.log.gz');body=gzip.decompress(path.read_bytes());assert body==expected
        checks.append(dict(arm=row['arm'],phase=row['phase'],credential_updates=32,retained_child_checks=32,sorted_gid_checks=8224,errors=0,sha256=hashlib.sha256(body).hexdigest()))
    assert len(checks)==6
    baseline=json.loads(gzip.decompress((a.raw/'headline-input.json.gz').read_bytes()))
    assert baseline['function']=='gid_cmp'and not baseline['observed_compiled_entry']and baseline['already_linked']
    summary=dict(workload_kvm_boots=2,linked_here=1,actual_compiled_calls=136300,credential_updates=sum(r['credential_updates']for r in checks),retained_child_checks=sum(r['retained_child_checks']for r in checks),sorted_gid_checks=sum(r['sorted_gid_checks']for r in checks),native_workload_windows=1,compiled_workload_windows=5,entry_byte_checks=metrics['entry_byte_checks'],new_linked_names=0,new_witnessed_names=1,independent_compiled_stateful_algorithms=False,per_call_cost='unmeasured')
    write(a.out/'workload-checks.csv',checks);write(a.out/'headline.csv',[baseline]);write(a.out/'summary.csv',[summary]);print(json.dumps(summary))

if __name__=='__main__':main()
