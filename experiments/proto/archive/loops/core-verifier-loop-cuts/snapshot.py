#!/usr/bin/env python3
"""Report selection, never compilation: a completed WK cohort or saved CSVs."""
import argparse,csv,gzip,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())

def snapshot(out,wk_run=None):
    if wk_run:
        core={r['function'] for r in csv.DictReader(open(ROOT/'experiments/m2-busybox-set/CORE-162136-verdicts.csv'))}
        selected=[];counts={}
        with gzip.open(wk_run/'per-function.jsonl.gz','rt') as f:
            for line in f:
                r=json.loads(line);m=r.get('verifier_message') or ''
                kind='jumps' if 'jumps is too complex' in m else 'infinite_loop' if 'infinite loop detected' in m else None
                if not kind:continue
                k=(kind,r['own_body_verdict'],r['function'] in core);counts[k]=counts.get(k,0)+1
                if k[2]:selected.append({n:r.get(n) for n in ['id','function','instructions','own_body_verdict','failed_subprogram','verifier_message','verdict_cache_origin']})
        counts=[dict(kind=k[0],own_body_verdict=k[1],core=k[2],count=v) for k,v in counts.items()]
    else:
        # These are historical WK observations, not results from the new guest.
        selected=[]
        for r in csv.DictReader(open(HERE / 'wk-core-failures.csv')):
            r=dict(r);origin=dict(run=r.pop('raw_run') or None,archive=r.pop('raw_archive') or None,load_id=r.pop('raw_load_id') or None)
            for n in ['id','instructions']:r[n]=int(r[n]) if r[n] else None
            r['failed_subprogram']=r['failed_subprogram'] or None;r['verdict_cache_origin']=origin;selected.append(r)
        counts=[dict(kind=r['kind'],own_body_verdict=r['own_body_verdict'],core=r['core']=='True',count=int(r['count'])) for r in csv.DictReader(open(HERE / 'wk-counts.csv'))]
    for n,data in [('wk-core-failures',selected),('wk-counts',counts)]:
        with gzip.open(out/(n+'.json.gz'),'wt') as f:json.dump(data,f,indent=2)
    (out/'work/core-names').write_text('\n'.join(r['function'] for r in selected)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--wk-run',type=Path);a=p.parse_args();snapshot(a.out,a.wk_run)
