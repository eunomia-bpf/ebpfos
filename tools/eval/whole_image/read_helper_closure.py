"""Report captured helper-body and load observations without a closure verdict."""
from pathlib import Path
import argparse,csv,gzip,json,re
from tools.common import write_csv_stream


def replay(proof):
    return replay_bodies(proof)


def replay_bodies(proof):
    """Expose captured observations without an independent admission claim."""
    bodies=proof.get('bodies',{})
    return dict(function=proof['function'],observed_bodies=len(bodies),
        observed_helpers=max(0,len(bodies)-1),unavailable_bodies=proof.get('unavailable_bodies',[]),
        load_rc=proof.get('load',{}).get('rc'),load_stage=proof.get('load',{}).get('stage'),
        closed_bodies=None,real_helpers=None,independent_proof_performed=False,
        result='saved observations; no independent proof performed',new_compiler_calls=0,new_KVM_calls=0)


def readback(raw,out):
    proofs=json.loads(gzip.decompress((raw/'proofs.json.gz').read_bytes()));rows=[replay(p)for p in proofs]
    claimed={r['function']for path in sorted(out.glob('functions*.csv'))
             for r in csv.DictReader(path.open())if r['closure_complete']=='1'}
    for row in rows:row['claimed']=row['function'] in claimed
    fields=['function','observed_bodies','observed_helpers','unavailable_bodies','load_rc','load_stage',
            'closed_bodies','real_helpers','independent_proof_performed','result','new_compiler_calls','new_KVM_calls','claimed']
    with(out/'independent-readback.csv').open('w',newline='')as f:write_csv_stream(f,rows,fields)
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(readback(a.raw,a.out)),flush=True)
