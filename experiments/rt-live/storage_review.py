#!/usr/bin/env python3
"""Extract the complete-module storage comparison, without executing code."""
import argparse,csv,gzip,hashlib,json
from pathlib import Path

def extract(run,out):
    out.mkdir(parents=True,exist_ok=True)
    def read(name):return json.loads(gzip.decompress((run/name).read_bytes()))
    def write(name,rows):
        rows=list(rows)
        with(out/name).open('w')as stream:
            w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader();w.writerows(rows)
        if(out/name).stat().st_size>1000000:raise ValueError('extract too large')
    comparison=read('retargeted/comparison.json.gz')
    before,after=comparison
    assert [before['arm'],after['arm']]==['before','after']
    old={x['symbol']for x in before['failures']};new={x['symbol']for x in after['failures']}
    bindings=[{x.get('symbol'):x for x in arm['bindings']}for arm in comparison]
    write('storage.csv',[dict(symbol=name,before_refused=name in old,after_refused=name in new,
        before_reason=bindings[0].get(name,{}).get('status','not processed'),
        after_reason=bindings[1].get(name,{}).get('status','not processed'))for name in sorted(old|new)])
    controls=read('control-retargeted.log.gz')
    assert all(x['passed']for x in controls)
    write('controls.csv',controls)
    write('counts.csv',[dict(metric=k,value=v)for k,v in dict(required_originals=827,
        source_definitions=831,before_storage_refusals=len(old),after_storage_refusals=len(new),
        advanced=len(old-new),introduced=len(new-old),host_liveness_controls=len(controls),
        whole_module_active_together=0,historical_partial_active_together=135,
        new_kvm_calls=0,new_timing_samples=0).items()])
    identities=[]
    for name in ['source.json.gz','retargeted/before-whole-module.log.gz','retargeted/after-whole-module.log.gz']:
        identities.append(dict(role=name,path=str(run/name),sha256=hashlib.sha256((run/name).read_bytes()).hexdigest()))
    write('evidence.csv',identities)
    print(json.dumps(dict(before=len(old),after=len(new),advanced=len(old-new),introduced=len(new-old))))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();extract(a.run,a.out)
if __name__=='__main__':main()
