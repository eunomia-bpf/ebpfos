#!/usr/bin/env python3
"""Review recorded key-rotation outputs against the scalar ChaCha20 formula."""
import argparse
import collections
import json
from pathlib import Path


def block(key):
    words=[0x61707865,0x3320646e,0x79622d32,0x6b206574]
    words += [int.from_bytes(key[i:i+4],'little') for i in range(0,32,4)]+[0]*4
    state=words.copy()

    def quarter(a,b,c,d):
        for left,right,rotate in ((a,b,16),(c,d,12),(a,b,8),(c,d,7)):
            state[left]=(state[left]+state[right])&0xffffffff
            target=d if left==a else b
            value=state[target]^state[left]
            state[target]=((value<<rotate)|(value>>(32-rotate)))&0xffffffff

    for _ in range(10):
        for indices in ((0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15),
                        (0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)):
            quarter(*indices)
    output=b''.join(((a+b)&0xffffffff).to_bytes(4,'little') for a,b in zip(words,state))
    words[12]=1
    return output,b''.join(value.to_bytes(4,'little') for value in words)


def review(directory):
    logs={arm:[line.split() for line in (directory/(arm+'-kvm.log')).read_text().splitlines()
               if line.startswith('CASE ')] for arm in ('native','bpf')}
    assert logs['native']==logs['bpf'] and len(logs['bpf'])==1024
    seen=set();lengths=collections.Counter();keys=set()
    for row in logs['bpf']:
        _,function,seed,result,untouched,*observed=row
        function,seed=int(function),int(seed)
        assert result==untouched=='0' and (function,seed) not in seen
        seen.add((function,seed))
        key=bytes((seed*13+i*29)&255 for i in range(32));keys.add(key)
        initial=key
        output=bytes((seed*7+i*31)&255 for i in range(32))
        states=[];outputs=[];next_keys=[]
        for length in (seed%33,32-seed%33):
            lengths[length]+=1
            generated,state=block(key)
            key=generated[:32];next_keys.append(key)
            if function:state=state[:16]+generated[32:32+length]+state[16+length:]
            else:output=generated[32:32+length]+output[length:]
            states.append(state);outputs.append(output)
        tail=bytes((seed*13+i*29)&255 for i in range(32,48))
        expected=states[0]+states[1]+initial+next_keys[0]+next_keys[1]+outputs[0]+outputs[1]+tail
        values=[int.from_bytes(expected[i:i+8],'little') for i in range(0,len(expected),8)]
        guard=0xfedcba9876543210^seed
        assert len(values)==38
        assert list(map(int,observed))==values+[guard,guard],(function,seed)
    assert seen=={(function,seed) for function in range(2) for seed in range(512)}
    return {'paired_cases':1024,'differences':0,'independently_checked_words':40960,
            'aliased_cases':512,'separate_cases':512,'distinct_initial_keys':len(keys),
            'source_calls':2048,'copy_lengths':dict(sorted(lengths.items())),
            'state_counter_after_each_call':1,'all_key_state_output_tail_guard_words_match':True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results',type=Path)
    args=parser.parse_args()
    report=review(args.results)
    (args.results/'state-review.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':main()
