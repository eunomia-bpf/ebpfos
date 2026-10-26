#!/usr/bin/env python3
"""Join scope candidates and frozen names without inventing final tiers."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def packed(path):
    return json.load(gzip.open(path,'rt'))


def table(path,rows):
    with path.open('w')as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True);p.add_argument('--report',type=Path,required=True)
    a=p.parse_args();config=json.loads(a.config.read_text());raw=Path(config['raw']);out=a.report
    baseline={}
    with gzip.open(Path(config['source_run'])/'per-function.jsonl.gz','rt')as stream:
        for line in stream:
            row=json.loads(line);baseline[row['function']]={key:row[key]for key in ['id','compiled','compiler_stage']}
    arguments={mode:{row['function']:row for row in map(json.loads,gzip.open(raw/(mode+'-source.jsonl.gz'),'rt'))}for mode in ['A','B']}
    calls=packed(raw/'C-before-preparation/calls.json.gz');C={name:0 for name in calls['defined_functions']}
    for row in calls['calls']:
        if row['status']=='candidate_emitted':C[row['function']]+=1
    D={row['function']:row for number in range(config.get('jobs',8))
       for row in map(json.loads,gzip.open(raw/f'D-{number}.jsonl.gz','rt'))}
    if any(set(data)!=set(baseline)for data in [*arguments.values(),C]):
        raise ValueError('source scope reports must cover all originals')
    if set(D)!={name for name,row in baseline.items()if row['compiled']}:
        raise ValueError('D report must cover every compiled original')
    def candidate(mode,name):
        if mode=='D':return bool(D[name]['D_candidate'])
        if mode=='C':return bool(C[name])
        return bool(arguments[mode][name].get(mode+'_candidates'))
    frozen=packed(Path(config['frozen_names']));rows=[]
    for label,names in frozen.items():
        for mode in ['A','B','C','D']:
            selected=[name for name in names if name in(D if mode=='D'else baseline)]
            rows.append(dict(list=label,names=len(names),option=mode,source_names_present=sum(name in baseline for name in names),
                scanned_names=len(selected),previously_uncompiled=sum(name in baseline and not baseline[name]['compiled']for name in names),
                candidate_functions=sum(candidate(mode,name)for name in selected),new_admission_comparison=False,gains='',losses=''))
    table(out/'step2-frozen.csv',rows)
    cohort=[]
    for name,before in sorted(baseline.items(),key=lambda item:int(item[1]['id'])):
        cohort.append(dict(id=before['id'],function=name,compiled=before['compiled'],
            A_source=candidate('A',name),B_source=candidate('B',name),C_source=candidate('C',name),
            D_compiled=candidate('D',name)if name in D else '',landed_options='',AD_tier='pending matched admission'))
    for offset in range(0,len(cohort),4000):table(out/f'scope-status-{offset//4000:02d}.csv',cohort[offset:offset+4000])
    summary=[]
    for mode in ['A','B','C','D']:
        selected=D if mode=='D'else baseline
        summary.append(dict(option=mode,scanned_originals=len(selected),
            unscanned_originals=len(baseline)-len(selected),
            candidate_functions=sum(candidate(mode,name)for name in selected),
            candidate_compiled_functions=sum(candidate(mode,name)and baseline[name]['compiled']for name in selected),
            candidate_uncompiled_functions=''if mode=='D'else sum(candidate(mode,name)and not baseline[name]['compiled']for name in selected),
            whole_image_admission_gain='',gain_measured=False,default_enabled=False))
    table(out/'step2-candidates.csv',summary)
    table(out/'step2-codegen.csv',[packed(raw/'D-codegen-summary.json.gz')])
    hashes={mode:packed(raw/(mode+'-source-structural-hash.json.gz'))for mode in ['original','A','B']}
    texts={mode:data['stdout']+data['stderr']for mode,data in hashes.items()}
    table(out/'step2-llvm.csv',[dict(option=mode,functions=len(baseline),
        detailed_hashes_equal=texts[mode]==texts['original'],llvm_diff_completed=False,
        scope='LLVM structural diagnostic; no source equivalence proof')for mode in ['A','B']])
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
