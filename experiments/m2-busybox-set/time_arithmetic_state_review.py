#!/usr/bin/env python3
"""Review saved time-arithmetic KVM output with integer mathematics; report only."""
import argparse
import json
from pathlib import Path
from closure_evidence import cases

MASK=(1<<64)-1
MAX=(1<<63)-1
BILLION=10**9


def expected(mode,seed):
    a=seed*1000003;b=(511-seed)*2000003
    an=((seed>>3)&15)*61728394;bn=(seed>>7)*333333333
    if mode==0:
        overrides={1:(MAX,0,0,0),2:(MAX,1,an,bn),
                   3:(MAX-1,0,BILLION-1,BILLION-1),
                   4:(MAX-1,1,BILLION-1,BILLION-1),
                   5:((1<<62)-1,(1<<62)-1,an,bn),
                   6:((1<<62)-1,(1<<62)+1,an,bn),7:(0,0,an,bn)}
        a,b,an,bn=overrides.get(seed&7,(a,b,an,bn))
        lhs=(a+an//BILLION,an%BILLION);rhs=(b+bn//BILLION,bn%BILLION)
        seconds=lhs[0]+rhs[0]+(lhs[1]+rhs[1])//BILLION
        total=(MAX,0) if seconds>MAX else (seconds,(lhs[1]+rhs[1])%BILLION)
    else:
        a=(seed-256)*20000003*BILLION
        a={0:0,1:-1,2:1,3:-BILLION,4:-BILLION-1,5:-BILLION+1,
           6:BILLION+1,7:MAX,8:-MAX-1}.get(seed&15,a)
        b=-a-1
        lhs=divmod(a,BILLION);rhs=divmod(b,BILLION)
        total=divmod(seed*(BILLION+1),BILLION)
    guard=0xfedcba9876543210^seed
    storage=[guard,*lhs,*rhs,*total,guard]
    return tuple(x&MASK for x in [0,0,*storage,a,b,an,bn,*total,seed,mode])


def review(native,bpf):
    left=cases(native);right=cases(bpf)
    inputs={(mode,seed) for mode in range(2) for seed in range(512)}
    if set(left)!=inputs or left!=right:
        raise ValueError('missing or different paired time cases')
    for (mode,seed),words in left.items():
        if words!=expected(mode,seed):
            raise ValueError(f'time arithmetic/state differs from integer oracle: {mode}/{seed}')
    return {'paired_cases':len(left),'differences':0,'independent_integer_oracle':True,
            'reported_words_per_case':18,'cases_per_input_mode':512,
            'scope':'Every reported result/flag/storage/input word. Positive normalized saturating addition and signed nanosecond conversion, including S64_MIN/MAX. Guards are reported scalar outputs, not independent volatile memory snapshots. Bounded private caller evidence; no general shared-field range, concurrency or switching proof.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['native','bpf','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();result=review(a.native.read_text(),a.bpf.read_text())
    a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
