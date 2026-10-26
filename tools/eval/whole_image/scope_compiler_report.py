#!/usr/bin/env python3
"""Count scope compiler deltas over the complete baseline, not selected pairs."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path

from report import normalize_cause_label


def write(path,rows):
    with path.open('w')as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True)
    p.add_argument('--comparison',action='append',default=[],metavar='OPTION=PAIRS.csv')
    p.add_argument('--unchanged',action='append',default=[],help='Explicit unchanged-input option, such as D')
    p.add_argument('--report',type=Path,required=True)
    a=p.parse_args();config=json.loads(a.config.read_text());source=Path(config['source_run'])
    with gzip.open(source/'compilation-only.jsonl.gz','rt')as stream:
        baseline={r['function']:r for line in stream if(r:=json.loads(line))}
    with gzip.open(source/'source-names.gz','rt')as stream:
        originals={line.split('\t',1)[0]for line in stream if'\t'in line}
    cohorts={'originals':originals,'helpers':set(baseline)-originals}
    comparisons={option:{}for option in a.unchanged}
    for specification in a.comparison:
        option,path=specification.split('=',1)
        with Path(path).open()as stream:comparisons[option]={r['function']:r for r in csv.DictReader(stream)}
    rows=[]
    for option,pairs in sorted(comparisons.items()):
        if set(pairs)-baseline.keys():raise ValueError('comparison has names outside the baseline')
        for name,pair in pairs.items():
            if(pair['before_compiled']=='True')!=baseline[name]['compiled']:
                raise ValueError('comparison before outcome differs from baseline: '+name)
        for scope,names in cohorts.items():
            before={name:baseline[name]['compiled']for name in names}
            after={name:pairs[name][option+'_compiled']=='True'if name in pairs else before[name]for name in names}
            gain=sum(after[n]and not before[n]for n in names);loss=sum(before[n]and not after[n]for n in names)
            rows.append(dict(option=option,scope=scope,functions=len(names),before_compiled=sum(before.values()),
                compiled=sum(after.values()),compiler_gains=gain,compiler_losses=loss,net_compiler_gain=gain-loss,
                admission_gain=0 if option in a.unchanged else'',admission_gain_measured=False,
                admission_delta_method='identical verifier inputs'if option in a.unchanged else'pending KVM comparison',
                default_enabled=False))
    a.report.mkdir(parents=True,exist_ok=True);write(a.report/'compiler-whole-image.csv',rows)
    counts={scope:Counter(normalize_cause_label(baseline[n]['compiler_cause'])for n in names
                         if not baseline[n]['compiled'])for scope,names in cohorts.items()}
    total=counts['originals']+counts['helpers']
    write(a.report/'baseline-compiler-classes.csv',[dict(rank=i+1,failure_class=c,functions=n,
        originals=counts['originals'][c],helpers=counts['helpers'][c])for i,(c,n)in enumerate(total.most_common())])
    print(json.dumps(rows),flush=True)


if __name__=='__main__':main()
