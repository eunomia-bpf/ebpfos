#!/usr/bin/env python3
"""Compare both group orders within trials, alternating which runs first."""
import argparse
import csv
import gzip
import json
import statistics
from pathlib import Path
SHAPES=['first4','last4','first16','last16']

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
        key=tuple(row[k] for k in ['group_order','load','trial','order','kind'])
        assert row['cohort']==row['distribution']==row['pattern']==0 and row['group_order'] in [0,1]
        assert row['group_order']==(row['trial']+row['group_order_position'])%2
        assert row['load']==(row['trial']+(7-row['load_position'] if row['group_order'] else row['load_position']))%8
        assert row['order']==(row['trial']+row['load']+row['order_position'])%2
        if line.startswith('baseline '):
            assert key not in base_by_key;base_by_key[key]=row;baselines.append(row);continue
        assert row['matched']==1 and row['repetitions']==64
        which=(row['trial']+(7-row['position'] if row['order'] else row['position']))%8
        assert row['entry']==SHAPES[which%4] and row['kind']==['bpf','native'][which//4]
        base=base_by_key[key]
        assert all(row['base_'+k]==base[k] for k in ['cycles','ticks','enabled','running'])
        assert row['load_position']==base['load_position'] and row['order_position']==base['order_position'] and row['group_order_position']==base['group_order_position']
        group_key=key[:-1];case=(row['kind'],row['entry'])
        assert case not in groups.setdefault(group_key,{})
        row['adjusted_cycles']=(row['cycles']-base['cycles'])/64
        row['adjusted_ticks']=(row['ticks']-base['ticks'])/64
        groups[group_key][case]=row
        samples.append({k:v for k,v in row.items() if not k.startswith('base_')})
    assert len(samples)==report['record']['timing_samples']==7936 and len(baselines)==1984 and len(timer)==1
    assert len(groups)==992 and all(len(v)==8 for v in groups.values())
    timings=[];paired=[];gap=[];order_cycles=[];order_change=[];load_cycles=[];load_change=[]
    common=dict(cohort=0,distribution=0,pattern=0,records=255,trials=31,repetitions=64)
    for group_order in [0,1]:
        rounds={(load,o):[groups[(group_order,load,t,o)] for t in range(31)] for load in range(8) for o in [0,1]}
        def contrast(r,kind,q):
            return (r[(kind,'last'+str(q))]['cycles']-r[(kind,'first'+str(q))]['cycles'])/64
        for load in range(8):
            for o in [0,1]:
                rr=rounds[(load,o)]
                for kind in ['bpf','native']:
                    for shape in SHAPES:
                        values=[r[(kind,shape)] for r in rr]
                        timings.append(dict(**common,group_order=group_order,load=load,order=o,kind=kind,entry=shape,
                            **{'cycles_'+k:v for k,v in stats([r['adjusted_cycles'] for r in values]).items()},
                            **{'ticks_'+k:v for k,v in stats([r['adjusted_ticks'] for r in values]).items()}))
                        if load:
                            diffs=[b[(kind,shape)]['adjusted_cycles']-a[(kind,shape)]['adjusted_cycles'] for a,b in zip(rounds[(0,o)],rr)]
                            load_cycles.append(dict(**common,group_order=group_order,load=load,reference_load=0,order=o,kind=kind,entry=shape,comparison='load_minus_load0',**stats(diffs)))
                    for q in [4,16]:
                        paired.append(dict(**common,group_order=group_order,load=load,order=o,kind=kind,quantum=q,comparison='last_minus_first',**stats([contrast(r,kind,q) for r in rr])))
                        if load:
                            diffs=[contrast(b,kind,q)-contrast(a,kind,q) for a,b in zip(rounds[(0,o)],rr)]
                            load_change.append(dict(**common,group_order=group_order,load=load,reference_load=0,order=o,kind=kind,quantum=q,comparison='load_last_first_minus_load0_last_first',**stats(diffs)))
                for shape in SHAPES:
                    gap.append(dict(**common,group_order=group_order,load=load,order=o,entry=shape,comparison='bpf_minus_native',**stats([r[('bpf',shape)]['adjusted_cycles']-r[('native',shape)]['adjusted_cycles'] for r in rr])))
            for kind in ['bpf','native']:
                for shape in SHAPES:
                    diffs=[b[(kind,shape)]['adjusted_cycles']-a[(kind,shape)]['adjusted_cycles'] for a,b in zip(rounds[(load,0)],rounds[(load,1)])]
                    order_cycles.append(dict(**common,group_order=group_order,load=load,kind=kind,entry=shape,comparison='reverse_minus_forward',**stats(diffs)))
                for q in [4,16]:
                    diffs=[contrast(b,kind,q)-contrast(a,kind,q) for a,b in zip(rounds[(load,0)],rounds[(load,1)])]
                    order_change.append(dict(**common,group_order=group_order,load=load,kind=kind,quantum=q,comparison='reverse_last_first_minus_forward_last_first',**stats(diffs)))
    group_cycles=[];group_change=[]
    for load in range(8):
        for order in [0,1]:
            aa=[groups[(0,load,t,order)] for t in range(31)]
            bb=[groups[(1,load,t,order)] for t in range(31)]
            for kind in ['bpf','native']:
                for shape in SHAPES:
                    diffs=[b[(kind,shape)]['adjusted_cycles']-a[(kind,shape)]['adjusted_cycles'] for a,b in zip(aa,bb)]
                    group_cycles.append(dict(**common,load=load,order=order,kind=kind,entry=shape,comparison='group_reversed_minus_forward',**stats(diffs)))
                for q in [4,16]:
                    diffs=[contrast(b,kind,q)-contrast(a,kind,q) for a,b in zip(aa,bb)]
                    group_change.append(dict(**common,load=load,order=order,kind=kind,quantum=q,comparison='group_reversed_last_first_minus_forward_last_first',**stats(diffs)))
    precedence=[]
    for load in range(8):
        for order in [0,1]:
            for kind in ['bpf','native']:
                for q in [4,16]:
                    for first_group_order in [0,1]:
                        tt=[t for t in range(31) if t%2==first_group_order]
                        diffs=[contrast(groups[(1,load,t,order)],kind,q)-contrast(groups[(0,load,t,order)],kind,q) for t in tt]
                        vv=sorted(diffs);n=len(vv)
                        precedence.append(dict(**{**common,'trials':n},load=load,order=order,kind=kind,quantum=q,first_group_order=first_group_order,
                            comparison='group_reversed_last_first_minus_forward_last_first',median=statistics.median(vv),q25=vv[n//4],q75=vv[3*n//4],minimum=vv[0],maximum=vv[-1],positive=sum(v>0 for v in vv)))
    # Workload and repetition count are constant and retained in timing-execution.csv.
    # Every raw window stays here; no timings or outliers are filtered.
    constants={'cohort','distribution','pattern','repetitions','matched'}
    samples=[{k:v for k,v in r.items() if k not in constants} for r in samples]
    baselines=[{k:v for k,v in r.items() if k not in constants} for r in baselines]
    execution=[dict(kvm_runs=1,timing_samples=len(samples),bpf_samples=sum(r['kind']=='bpf' for r in samples),native_samples=sum(r['kind']=='native' for r in samples),
        timed_invocations=len(samples)*64,baseline_windows=len(baselines),warmups_per_window=4,repetitions=64,trials=31,workloads=1,copies=8,window_orders=2,group_orders=2,group_order_precedence='trial_parity',forward_first_trials=16,reversed_first_trials=15,cohort=0,distribution=0,pattern=0,records=255,matched_windows=len(samples),
        negative_cycles=sum(r['adjusted_cycles']<0 for r in samples),negative_ticks=sum(r['adjusted_ticks']<0 for r in samples),
        multiplexed=sum(r['enabled']!=r['running'] for r in samples),baseline_multiplexed=sum(r['enabled']!=r['running'] for r in baselines))]
    execution[0].update({k:v for k,v in timer[0].items() if k not in execution[0]})
    tables=[('samples.csv',samples),('baselines.csv',baselines),('timings.csv',timings),('paired-cycles.csv',paired),('native-gap.csv',gap),('order-cycles.csv',order_cycles),('paired-order-change.csv',order_change),('load-cycles.csv',load_cycles),('paired-load-change.csv',load_change),('group-order-cycles.csv',group_cycles),('paired-group-order-change.csv',group_change),('precedence-cycles.csv',precedence),('timing-execution.csv',execution)]
    if csv_dir:
        for name,rows in tables:
            with (csv_dir/name).open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        assert sum(p.stat().st_size for p in csv_dir.glob('*.csv'))<=1000000
    print(json.dumps(dict(execution=execution,csv_bytes=sum(p.stat().st_size for p in csv_dir.glob('*.csv'))) if csv_dir else dict(tables=tables)))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--csv-dir',type=Path,required=True);args=parser.parse_args();extract(args.out.resolve(),args.csv_dir)
