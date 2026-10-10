#!/usr/bin/env python3
"""Retain unfiltered cycles/TSC samples and compute paired dispatch comparisons."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path


def stats(values):
    v=sorted(values)
    assert len(v)==101
    return dict(median=v[50],q25=v[25],q75=v[75],minimum=v[0],maximum=v[-1],positive_pairs=sum(x>0 for x in v))


def extract(out,csv_dir):
    report=json.loads(gzip.decompress((out/'results.json.gz').read_bytes()))
    raw=gzip.decompress((out/'timing.txt.gz').read_bytes()).decode()
    samples,inputs,permutations,admissions=[],[],[],[]
    groups,baselines,oracles={},{},{}
    for line in raw.splitlines():
        if not line.startswith(('sample ','input ','permutation ','load ')): continue
        row=dict(p.split('=',1) for p in line.split()[1:])
        for k in list(row):
            if k not in ['cohort','distribution','kind','style','dispatch','indices']: row[k]=int(row[k])
        if line.startswith('input '): inputs.append(row);continue
        if line.startswith('permutation '):
            indices=bytes.fromhex(row['indices']);assert len(indices)==256 and set(indices)==set(range(256))
            permutations.append(row);continue
        if line.startswith('load '): admissions.append(row);continue
        assert row['sum']==row['expected'] and row['observed']==row['expected_observed'] and row['inputs_unchanged']==1
        key=(row['cohort'],row['trial']);case=(row['distribution'],row['kind'],row['style'],row['dispatch'])
        assert case not in groups.setdefault(key,{})
        groups[key][case]=row
        base=dict(cohort=row['cohort'],trial=row['trial'],kind=row['kind'],cycles=row['cycles_base'],ticks=row['ticks_base'],enabled=row['base_enabled'],running=row['base_running'])
        bk=key+(row['kind'],)
        assert bk not in baselines or baselines[bk]==base
        baselines[bk]=base
        oracle=dict(cohort=row['cohort'],trial=row['trial'],distribution=row['distribution'],sum=row['expected'],observed=row['expected_observed'])
        ok=key+(row['distribution'],)
        assert ok not in oracles or oracles[ok]==oracle
        oracles[ok]=oracle
        compact={k:row[k] for k in ['cohort','distribution','kind','style','dispatch','trial','position','cycles','ticks','enabled','running']}
        compact.update(adjusted_cycles=row['cycles']-row['cycles_base'],adjusted_ticks=row['ticks']-row['ticks_base'],oracle_matched=1)
        samples.append(compact)
    assert len(samples)==report['record']['correct_batches']==4848
    assert len(inputs)==1024 and len(permutations)==202 and len(baselines)==len(oracles)==404
    assert len(admissions)==6 and all(r['rc']==0 for r in admissions)
    timings,pairs,mismatch,gap,sharing=[],[],[],[],[]
    for cohort in ['zero','groups']:
        rounds=[groups[(cohort,t)] for t in range(101)]
        assert all(len(r)==24 for r in rounds)
        for distribution in ['hot0','hot7']:
            for kind in ['bpf','native']:
                for style in ['inline','shared']:
                    for dispatch in ['tree','guard','hint']:
                        values=[r[(distribution,kind,style,dispatch)] for r in rounds]
                        timings.append(dict(cohort=cohort,distribution=distribution,kind=kind,style=style,dispatch=dispatch,samples=101,
                            source_steps_per_batch=0 if cohort=='zero' else 28672,source_group8_calls_per_batch=3584 if cohort=='groups' and style=='shared' else 0,
                            **{'cycles_'+k:v for k,v in stats([(r['cycles']-r['cycles_base'])/256 for r in values]).items()},
                            **{'ticks_'+k:v for k,v in stats([(r['ticks']-r['ticks_base'])/256 for r in values]).items()},
                            negative_cycles=sum(r['cycles']<r['cycles_base'] for r in values),negative_ticks=sum(r['ticks']<r['ticks_base'] for r in values),
                            multiplexed=sum(r['enabled']!=r['running'] for r in values)))
                    for left,right in [('guard','tree'),('hint','guard'),('hint','tree')]:
                        diffs=[(r[(distribution,kind,style,left)]['cycles']-r[(distribution,kind,style,right)]['cycles'])/256 for r in rounds]
                        pairs.append(dict(cohort=cohort,distribution=distribution,kind=kind,style=style,comparison=left+'_minus_'+right,**stats(diffs)))
                for dispatch in ['tree','guard','hint']:
                    diffs=[(r[(distribution,kind,'shared',dispatch)]['cycles']-r[(distribution,kind,'inline',dispatch)]['cycles'])/256 for r in rounds]
                    sharing.append(dict(cohort=cohort,distribution=distribution,kind=kind,dispatch=dispatch,**stats(diffs)))
            for style in ['inline','shared']:
                for dispatch in ['tree','guard','hint']:
                    diffs=[]
                    for r in rounds:
                        b=r[(distribution,'bpf',style,dispatch)];n=r[(distribution,'native',style,dispatch)]
                        diffs.append(((b['cycles']-b['cycles_base'])-(n['cycles']-n['cycles_base']))/256)
                    gap.append(dict(cohort=cohort,distribution=distribution,style=style,dispatch=dispatch,**stats(diffs)))
        for kind in ['bpf','native']:
            for style in ['inline','shared']:
                diffs=[]
                for r in rounds:
                    def delta(d): return r[(d,kind,style,'hint')]['cycles']-r[(d,kind,style,'guard')]['cycles']
                    diffs.append((delta('hot7')-delta('hot0'))/256)
                mismatch.append(dict(cohort=cohort,kind=kind,style=style,comparison='hot7_minus_hot0_hint_cost',**stats(diffs)))
    functions,loads=[],[]
    for load in admissions:
        name=load['style'];meta=report['jit'][name];fn=meta['functions']
        for i,f in enumerate(fn):
            end=fn[i+1]['bpf_offset'] if i+1<len(fn) else meta['translated_slots']
            functions.append(dict(entry=name,name=f['name'],translated_slots=end-f['bpf_offset'],jit_bytes=f['bytes'],address=f['address']))
        loads.append(dict(entry=name,rc=load['rc'],errno=load['errno'],translated_slots=meta['translated_slots'],jit_bytes=meta['jit_bytes'],entry_jit_bytes=fn[0]['bytes'],**report['verification'][name]['statistics'][-1]))
    execution=[dict(kvm_runs=1,stock_admissions=6,correct_batches=4848,bpf_batches=2424,native_batches=2424,records_per_batch=256,warmups=4,warmup='replayed',
        negative_cycles=sum(r['adjusted_cycles']<0 for r in samples),negative_ticks=sum(r['adjusted_ticks']<0 for r in samples),
        multiplexed=sum(r['enabled']!=r['running'] for r in samples),baseline_multiplexed=sum(r['enabled']!=r['running'] for r in baselines.values()),guest=report['guest_identity'][0],timer=report['timer_lines'][0])]
    result=dict(guest=report['guest_identity'],checked_batches=len(samples),timings=timings,pairs=pairs,mismatch=mismatch,execution=execution)
    (out/'audit.json.gz').write_bytes(gzip.compress(json.dumps(result,indent=2).encode()))
    if csv_dir:
        tables=[('samples.csv',samples),('baselines.csv',list(baselines.values())),('oracle.csv',list(oracles.values())),('inputs.csv',inputs),('permutations.csv',permutations),
                ('results.csv',timings),('dispatch.csv',pairs),('mismatch.csv',mismatch),('gap.csv',gap),('sharing.csv',sharing),('admission.csv',loads),('functions.csv',functions),
                ('native-functions.csv',report['native_functions']),('ir.csv',report['ir']),('frontend.csv',report['frontend']),('code.csv',report['code']),('execution.csv',execution)]
        for name,values in tables:
            with (csv_dir/name).open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(values[0]),lineterminator='\n');writer.writeheader();writer.writerows(values)
            assert (csv_dir/name).stat().st_size<=1000000
            print(name,len(values),'rows',(csv_dir/name).stat().st_size,'bytes')
        print('total CSV bytes',sum((csv_dir/n).stat().st_size for n,v in tables))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--csv-dir',type=Path,required=True)
    args=parser.parse_args();extract(args.out,args.csv_dir)
