#!/usr/bin/env python3
"""Independent bounded test of Blake2s state; not a product implementation."""
MASK32=(1<<32)-1
MASK64=(1<<64)-1
IV=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
    0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
SIGMA=[
    [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15],
    [14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3],
    [11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4],
    [7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8],
    [9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13],
    [2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9],
    [12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11],
    [13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10],
    [6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5],
    [10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0]]

def expected_case(seed):
    state=[((i*0x0102030405060708)&MASK64)^((seed*0x1717171717171717)&MASK64)^0xa5a5a5a5a5a5a5a5 for i in range(16)]
    source=[((i*0x0807060504030201)&MASK64)^((seed*0x0101010101010101)&MASK64)^0x5a5a5a5a5a5a5a5a for i in range(32)]
    fields=[part for word in state for part in (word&MASK32,word>>32)]
    fields[8:12]=[MASK32-seed,(seed*0x1010101)&MASK32,MASK32 if seed&1 else 0,MASK32 if seed&2 else 0]
    inc=[0,1,64,MASK32][(seed>>2)&3]
    data=[part for word in source for part in (word&MASK32,word>>32)]
    def rotate(x,n):return ((x>>n)|(x<<(32-n)))&MASK32
    for block in range(1+(seed&3)):
        t=((fields[9]<<32)|fields[8])+inc
        fields[8:10]=[t&MASK32,(t>>32)&MASK32]
        v=fields[:8]+IV[:]
        for i in range(4):v[12+i]^=fields[8+i]
        m=data[block*16:(block+1)*16]
        def g(a,b,c,d,x,y):
            v[a]=(v[a]+v[b]+x)&MASK32;v[d]=rotate(v[d]^v[a],16)
            v[c]=(v[c]+v[d])&MASK32;v[b]=rotate(v[b]^v[c],12)
            v[a]=(v[a]+v[b]+y)&MASK32;v[d]=rotate(v[d]^v[a],8)
            v[c]=(v[c]+v[d])&MASK32;v[b]=rotate(v[b]^v[c],7)
        for sigma in SIGMA:
            for i,args in enumerate(((0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15),
                                     (0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14))):
                g(*args,m[sigma[2*i]],m[sigma[2*i+1]])
        for i in range(8):fields[i]^=v[i]^v[8+i]
    return [fields[i]|(fields[i+1]<<32) for i in range(0,32,2)]+source
