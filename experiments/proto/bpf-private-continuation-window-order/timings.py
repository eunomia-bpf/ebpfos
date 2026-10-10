#!/usr/bin/env python3
"""Keep both window orders and their within-trial timing contrasts."""
import argparse
import csv
import gzip
import json
from pathlib import Path
SHAPES=['first1','last1','first4','last4','first16','last16']

def stats(values):
    v=sorted(values);assert len(v)==31
    return dict(median=v[15],q25=v[7],q75=v[23],minimum=v[0],maximum=v[-1],positive=sum(x>0 for x in v))

def extract(out,csv_dir):
    raw=gzip.decompress((out/'checks.txt.gz').read_bytes()).decode()
    report=json.loads(gzip.decompress((out/'results.json.gz').read_bytes()))
    samples=[];baselines=[];timer=[];groups={};base_by_key={}
    for line in raw.splitlines():
        if not line.startswith(('sample ','baseline ','timer ')):continue
        row=dict(p.split('=',1) for p in line.split()[1:])
        if line.startswith('timer '):timer.append(row);continue
        row={k:v if k in ['entry','kind'] else int(v) for k,v in row.items()}
        key=tuple(row[k] for k in ['cohort','distribution','pattern','trial','order','kind'])
        assert row['order']==(row['trial']+row['order_position'])%2
        if line.startswith('baseline '):
            assert key not in base_by_key;base_by_key[key]=row;baselines.append(row);continue
        assert row['matched']==1 and row['repetitions']==64
        which=(row['trial']+(11-row['position'] if row['order'] else row['position']))%12
        assert row['entry']==SHAPES[which%6] and row['kind']==['bpf','native'][which//6]
        base=base_by_key[key]
        assert all(row['base_'+k]==base[k] for k in ['cycles','ticks','enabled','running'])
        assert row['order_position']==base['order_position']
        group_key=key[:-1];case=(row['kind'],row['entry'])
        assert case not in groups.setdefault(group_key,{})
        row['adjusted_cycles']=(row['cycles']-base['cycles'])/64
        row['adjusted_ticks']=(row['ticks']-base['ticks'])/64
        groups[group_key][case]=row
        samples.append({k:v for k,v in row.items() if not k.startswith('base_')})
    assert len(samples)==report['record']['timing_samples']==5952 and len(baselines)==992 and len(timer)==1
    assert len(groups)==496 and all(len(v)==12 for v in groups.values())
    timings=[];paired=[];gap=[];order_cycles=[];order_change=[]
    for c in [0,1]:
        for d in [0,1]:
            for p in [0,3]:
                rounds=[[groups[(c,d,p,t,o)] for t in range(31)] for o in [0,1]]
                common=dict(cohort=c,distribution=d,pattern=p,records=255,trials=31,repetitions=64)
                for o in [0,1]:
                    for kind in ['bpf','native']:
                        for shape in SHAPES:
                            values=[r[(kind,shape)] for r in rounds[o]]
                            timings.append(dict(**common,order=o,kind=kind,entry=shape,
                                **{'cycles_'+k:v for k,v in stats([r['adjusted_cycles'] for r in values]).items()},
                                **{'ticks_'+k:v for k,v in stats([r['adjusted_ticks'] for r in values]).items()}))
                        for q in [1,4,16]:
                            diffs=[r[(kind,'last'+str(q))]['adjusted_cycles']-r[(kind,'first'+str(q))]['adjusted_cycles'] for r in rounds[o]]
                            paired.append(dict(**common,order=o,kind=kind,quantum=q,comparison='last_minus_first',**stats(diffs)))
                    for shape in SHAPES:
                        diffs=[r[('bpf',shape)]['adjusted_cycles']-r[('native',shape)]['adjusted_cycles'] for r in rounds[o]]
                        gap.append(dict(**common,order=o,entry=shape,comparison='bpf_minus_native',**stats(diffs)))
                for kind in ['bpf','native']:
                    for shape in SHAPES:
                        diffs=[b[(kind,shape)]['adjusted_cycles']-a[(kind,shape)]['adjusted_cycles'] for a,b in zip(*rounds)]
                        order_cycles.append(dict(**common,kind=kind,entry=shape,comparison='reverse_minus_forward',**stats(diffs)))
                    for q in [1,4,16]:
                        first=(kind,'first'+str(q));last=(kind,'last'+str(q))
                        # Each order's same-kind baseline cancels before comparing orders.
                        diffs=[(b[last]['cycles']-b[first]['cycles']-a[last]['cycles']+a[first]['cycles'])/64 for a,b in zip(*rounds)]
                        order_change.append(dict(**common,kind=kind,quantum=q,comparison='reverse_last_first_minus_forward_last_first',**stats(diffs)))
    execution=[dict(kvm_runs=1,timing_samples=len(samples),bpf_samples=sum(r['kind']=='bpf' for r in samples),native_samples=sum(r['kind']=='native' for r in samples),
        timed_invocations=len(samples)*64,baseline_windows=len(baselines),warmups_per_window=4,repetitions=64,trials=31,workloads=8,window_orders=2,
        negative_cycles=sum(r['adjusted_cycles']<0 for r in samples),negative_ticks=sum(r['adjusted_ticks']<0 for r in samples),
        multiplexed=sum(r['enabled']!=r['running'] for r in samples),baseline_multiplexed=sum(r['enabled']!=r['running'] for r in baselines))]
    execution[0].update({k:v for k,v in timer[0].items() if k not in execution[0]})
    tables=[('samples.csv',samples),('baselines.csv',baselines),('timings.csv',timings),('paired-cycles.csv',paired),('native-gap.csv',gap),('order-cycles.csv',order_cycles),('paired-order-change.csv',order_change),('timing-execution.csv',execution)]
    if csv_dir:
        for name,rows in tables:
            with (csv_dir/name).open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        assert sum(p.stat().st_size for p in csv_dir.glob('*.csv'))<=1000000
    print(json.dumps(dict(execution=execution,csv_bytes=sum(p.stat().st_size for p in csv_dir.glob('*.csv'))) if csv_dir else dict(tables=tables)))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--csv-dir',type=Path,required=True);args=parser.parse_args();extract(args.out.resolve(),args.csv_dir)
