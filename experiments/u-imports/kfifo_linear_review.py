#!/usr/bin/env python3
"""Independently check FIFO linear extents and optional tail writes."""
import argparse
import collections
import json
from pathlib import Path
from kfifo_record_review import expected as record_expected


def expected(function,seed,counts):
    row=record_expected(function,seed,counts)
    values=row[4:]
    capacity=8 if seed&1 else 16
    header=function+1
    first=seed%17
    incoming=header+first if header+first<=capacity else 0
    states=((incoming,0,first if incoming else 0,seed%19),
            (values[6],values[7],values[38],(seed//3)%19),
            (values[46],values[47],0,(seed//7)%19))
    guard=0xa5f03c96^seed
    for incoming,outgoing,length,requested in states:
        tail=outgoing&(capacity-1)
        plain=min(requested,incoming-outgoing,capacity-tail)
        record=min(requested,length) if incoming!=outgoing else 0
        record_tail=outgoing+header if incoming!=outgoing else 0xdeadbeef
        row.extend((plain,tail,plain,record,record_tail,record,guard,guard))
        counts['linear_calls']+=2
        counts['record_linear_calls']+=2
        counts['empty_linear_states']+=incoming==outgoing
        counts['empty_record_tail_unchanged']+=incoming==outgoing
        counts['unmasked_record_tail']+=incoming!=outgoing and record_tail>=capacity
        counts['clipped_by_wrap']+=plain<min(requested,incoming-outgoing)
        counts['truncated_linear_record']+=incoming!=outgoing and record<length
    assert len(row)==76
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs',nargs='+',type=Path)
    args=parser.parse_args()
    counts=collections.Counter()
    reference=[expected(function,seed,counts) for function in range(2) for seed in range(512)]
    guests=[]
    for path in args.logs:
        rows=[[int(value) for value in line.split()[1:]] for line in path.read_text().splitlines()
              if line.startswith('CASE ')]
        if rows!=reference:
            failure=next(((i,row,reference[i] if i<len(reference) else None)
                          for i,row in enumerate(rows) if i>=len(reference) or row!=reference[i]),
                         (len(rows),len(reference)))
            raise AssertionError(failure)
        guests.append({'path':str(path),'cases':len(rows),'values_checked':len(rows)*74})
    print(json.dumps({'guests':guests,'coverage':dict(counts)},indent=2))


if __name__=='__main__':
    main()
