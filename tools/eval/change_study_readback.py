#!/usr/bin/env python3
"""Join retained admission and U effects results without rerunning either."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def join(study, effects):
    with effects.open()as stream:
        pairs={(r['commit'],r['function']):r for r in csv.DictReader(stream)}
    records=[]
    with gzip.open(study/'per-function.jsonl.gz','rt')as stream:
        for line in stream:
            row=json.loads(line);name=row['function']['function']
            direct=row['direct'];verdict=direct.get('verdict',{})
            pair=pairs.get((row['commit'],name))
            admitted=bool(verdict.get('admitted'))
            allowed=pair is not None and pair['allowed']=='1'
            records.append(dict(commit=row['commit'],function=name,
                direct_compiled=int(direct.get('ready',False)),direct_admitted=int(admitted),
                effects_pair_available=int(pair is not None),
                effects_checkable=pair.get('checkable','')if pair else'',
                effects_allowed=int(allowed)if pair else'',
                admitted_and_effects_allowed=int(admitted and allowed),
                direct_stage=direct.get('stage',''),
                own_body_verdict=verdict.get('own_body_verdict',''),
                effects_reason=pair.get('reason','')if pair else'',
                admission_source=str(study/'per-function.jsonl.gz'),effects_source=str(effects)))
    return records


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study',type=Path,required=True)
    parser.add_argument('--effects',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();rows=join(args.study,args.effects)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(function_targets=len(rows),direct_admitted=sum(r['direct_admitted']for r in rows),
        effects_pairs=sum(r['effects_pair_available']for r in rows),
        effects_allowed=sum(int(r['effects_allowed']or 0)for r in rows),
        admitted_and_effects_allowed=sum(r['admitted_and_effects_allowed']for r in rows))))


if __name__=='__main__':main()
