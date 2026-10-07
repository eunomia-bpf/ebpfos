#!/usr/bin/env python3
"""Check the original FIFO record protocol, bytes, cursors and guards."""
import argparse
import collections
import json
from pathlib import Path


def expected(function,seed,counts,backing_bytes=64):
    capacity=8 if seed&1 else 16
    header=function+1
    backing=bytearray((seed*7+i*31)&255 for i in range(backing_bytes))
    source=bytearray((seed*13+i*29)&255 for i in range(16))
    output=bytearray((seed*17+i*19)&255 for i in range(16))
    incoming=outgoing=0
    values=[]
    def word(data):return int.from_bytes(data,'little')
    def length():
        if incoming==outgoing:return 0
        return sum(backing[(outgoing+i)%capacity]<<(8*i) for i in range(header))
    def put(requested):
        nonlocal incoming
        if requested+header>capacity-incoming+outgoing:
            counts['rejected_put']+=1
            return 0
        counts['accepted_put']+=1
        counts['zero_length_record']+=not requested
        counts['wrapped_put']+=(incoming%capacity)+header+requested>capacity
        counts['wrapped_header']+=(incoming%capacity)+header>capacity
        for i in range(header):backing[(incoming+i)%capacity]=(requested>>(8*i))&255
        for i in range(requested):backing[(incoming+header+i)%capacity]=source[i]
        incoming+=header+requested
        return requested
    def get(requested,peek=False):
        nonlocal outgoing
        if incoming==outgoing:
            counts['empty_peek' if peek else 'empty_get']+=1
            return 0
        size=length()
        count=min(size,requested)
        counts['peek' if peek else 'get']+=1
        counts['truncated_peek' if peek else 'truncated_get']+=count<size
        counts['wrapped_copy']+=(outgoing+header)%capacity+count>capacity
        for i in range(count):output[i]=backing[(outgoing+header+i)%capacity]
        if not peek:outgoing+=header+size
        return count
    def observe():
        values.extend((incoming,outgoing,word(backing[:8]),word(backing[8:16]),
            word(output[:8]),word(output[8:])))
    a=put(seed%17);first=length();b=get((seed//3)%17);observe()
    c=put((seed//5)%17);second=length();d=get((seed//7)%17,True);observe()
    skipped=0
    if incoming!=outgoing:
        skipped=header+length()
        outgoing+=skipped
        counts['skip']+=1
    e=get(16);observe()
    guard=0xfedcba9876543210^seed
    values.extend((0,a,b,c,d,e,capacity-1,1,1,word(source[:8]),word(source[8:]),
        *([guard]*8),first,second,skipped))
    values.extend(word(backing[i:i+8]) for i in range(16,64,8))
    values.extend((incoming,outgoing))
    assert len(values)==48
    return [function,seed,0,0,*values]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backing-bytes',type=int,choices=(16,32,64),default=64)
    parser.add_argument('logs',nargs='+',type=Path)
    args=parser.parse_args()
    counts=collections.Counter()
    reference=[expected(function,seed,counts,args.backing_bytes) for function in range(2) for seed in range(512)]
    guests=[]
    for path in args.logs:
        rows=[[int(value) for value in line.split()[1:]] for line in path.read_text().splitlines()
              if line.startswith('CASE ')]
        assert rows==reference, next(((i,row,reference[i]) for i,row in enumerate(rows)
            if i>=len(reference) or row!=reference[i]),(len(rows),len(reference)))
        guests.append({'path':str(path),'cases':len(rows),'values_checked':len(rows)*50})
    print(json.dumps({'guests':guests,'coverage':dict(counts)},indent=2))


if __name__=='__main__':
    main()
