"""Check recorded page-copy outputs against input-array arithmetic; reports only."""
from closure_evidence import cases

MASK=(1<<64)-1


def expected(mode,seed):
    value=seed+512*mode
    source=[((i*0x0807060504030201)&MASK)^((value*0x1717171717171717)&MASK)^0x5a5a5a5a5a5a5a5a
            for i in range(512)]
    return tuple([0,0,*source,*source])


def review(native,bpf):
    left=cases(native);right=cases(bpf)
    inputs={(mode,seed) for mode in range(2) for seed in range(512)}
    if set(left)!=inputs or left!=right:
        raise ValueError('missing or different paired page-copy cases')
    for (mode,seed),words in left.items():
        if words!=expected(mode,seed):
            raise ValueError(f'page state differs from array oracle: {mode}/{seed}')
    return {'paired_cases':len(left),'differences':0,'reported_words_per_case':1026,
            'source_bytes_per_case':4096,'destination_bytes_per_case':4096,
            'scope':'Every reported destination and unchanged source byte for two private 4KiB buffers, DF=0 and selected REP_GOOD alternative. Fault recovery, arbitrary caller contexts, shared state and switching unproven.'}
