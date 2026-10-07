#!/usr/bin/env python3
"""Independently check every FIFO return, buffer byte, cursor and guard."""
import argparse
import collections
import json
from pathlib import Path


def expected(function,seed,counts,backing_bytes=64):
    capacity=8 if function else 16
    backing=bytearray((seed*7+i*31)&255 for i in range(backing_bytes))
    source=bytearray((seed*13+i*29)&255 for i in range(16))
    output=bytearray((seed*17+i*19)&255 for i in range(16))
    incoming=outgoing=0
    values=[]
    def word(data):return int.from_bytes(data,'little')
    def put(requested):
        nonlocal incoming
        count=min(capacity-incoming+outgoing,requested)
        offset=incoming%capacity
        counts['nonempty_put']+=bool(count)
        counts['wrapped_put']+=offset+count>capacity
        counts['clamped_put']+=count!=requested
        for i in range(count):backing[(offset+i)%capacity]=source[i]
        incoming+=count
        return count
    def get(requested,peek=False):
        nonlocal outgoing
        count=min(incoming-outgoing,requested)
        offset=outgoing%capacity
        counts['nonempty_peek' if peek else 'nonempty_get']+=bool(count)
        counts['wrapped_get']+=offset+count>capacity
        counts['clamped_get']+=count!=requested
        for i in range(count):output[i]=backing[(offset+i)%capacity]
        if not peek:outgoing+=count
        return count
    def observe():
        values.extend((incoming,outgoing,word(backing[:8]),word(backing[8:16]),
            word(output[:8]),word(output[8:])))
    a=put(seed%17);b=get((seed//3)%17);observe()
    c=put((seed//5)%17);d=get((seed//7)%17,True);observe()
    e=get(16);observe()
    guard=0xfedcba9876543210^seed
    values.extend((0,a,b,c,d,e,capacity-1,1,1,word(source[:8]),word(source[8:]),
        *([guard]*8),seed%17,(seed//3)%17,(seed//5)%17))
    values.extend(word(backing[i:i+8]) for i in range(16,64,8))
    values.extend((incoming,outgoing))
    assert len(values)==48
    return [function,seed,0,0,*values]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backing-bytes',type=int,choices=(16,32,64),default=64)
    parser.add_argument('logs',nargs='+',type=Path)
    args=parser.parse_args()
    totals=collections.Counter()
    reference=[expected(function,seed,totals,args.backing_bytes) for function in range(2) for seed in range(512)]
    reviewed=[]
    for path in args.logs:
        rows=[[int(value) for value in line.split()[1:]] for line in path.read_text().splitlines()
            if line.startswith('CASE ')]
        assert rows==reference, next(((i,row,reference[i]) for i,row in enumerate(rows)
            if i>=len(reference) or row!=reference[i]),(len(rows),len(reference)))
        reviewed.append({'path':str(path),'cases':len(rows),'values_checked':len(rows)*50})
    print(json.dumps({'guests':reviewed,'coverage':dict(totals)},indent=2))


if __name__=='__main__':
    main()
