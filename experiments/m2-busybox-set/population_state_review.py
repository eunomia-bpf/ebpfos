#!/usr/bin/env python3
"""Check recorded chunk-bookkeeping cases against bitmap/count algebra; reports only."""
import argparse
import json
from pathlib import Path
from closure_evidence import cases

MASK=(1<<64)-1


def expected(mode,seed):
    start=seed&127;length=129 if seed&256 else (seed>>1)&63
    isolated=bool(seed&128);immutable=bool(seed&32)
    initial=mode*256;count=initial+(-length if mode else length)
    changed=((1<<length)-1)<<start
    bits=((1<<256)-1)^changed if mode else changed
    middle=[(bits>>(64*i))&MASK for i in range(4)]
    middle += [count,count,10000+seed+count,2000+seed+(0 if isolated else count)]
    # Literal offsets are the archived libbpf-C generated BTF declarations:
    # pcpu_chunk size128, populated tail120, and a160-byte fixture allocation.
    storage=bytearray(160)
    for offset,value in [(16,123456+seed),(108,256),(112,initial),(116,initial)]:
        storage[offset:offset+4]=value.to_bytes(4,'little')
    storage[96]=immutable;storage[97]=isolated
    storage[120:]=bytes([255 if mode else 0])*40
    words=[int.from_bytes(storage[i:i+8],'little') for i in range(0,160,8)]
    guard=0xfedcba9876543210^seed
    final=[guard,guard,guard,10000+seed+initial,
           2000+seed+(0 if isolated else initial),start,length,int(isolated),int(immutable),seed,mode,160]
    return tuple([0,0,*middle,*words,*final])


def review(native,bpf):
    left=cases(native);right=cases(bpf)
    inputs={(mode,seed) for mode in range(2) for seed in range(512)}
    if set(left)!=inputs or left!=right:raise ValueError('missing or different paired population cases')
    for (mode,seed),words in left.items():
        if words!=expected(mode,seed):raise ValueError(f'population state differs from bitmap/count oracle: {mode}/{seed}')
    return {'paired_cases':len(left),'differences':0,'reported_words_per_case':42,
            'zero_length_cases':sum((129 if seed&256 else (seed>>1)&63)==0 for _,seed in inputs),
            'word_crossing_cases':sum((seed&127)//64!=((seed&127)+(129 if seed&256 else (seed>>1)&63)-1)//64
                for _,seed in inputs if (129 if seed&256 else (seed>>1)&63)),
            'scope':'Reported intermediate bitmap/counters, all final160 storage bytes, three guard outputs, linked private globals and input words. Original unreserved chunk, two sequential operation orders, isolated/ordinary branches; no page allocation, reserved-chunk equality branch, concurrent accounting, ownership or switching proof.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['native','bpf','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();result=review(a.native.read_text(),a.bpf.read_text())
    a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
