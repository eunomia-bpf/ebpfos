#!/usr/bin/env python3
"""Compare 16 and 64 timed invocations after 64 warmups on retained programs."""
import argparse
import csv
import gzip
import json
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
        key=tuple(row[k] for k in ['cohort','group_order','load','trial','order','kind'])
        assert row['warmups']==64 and row['repetitions']==(64 if row['cohort'] else 16)
        assert row['cohort'] in [0,1] and row['distribution']==row['pattern']==0 and row['group_order'] in [0,1]
        assert row['cohort']==(row['trial']+row['cohort_position'])%2
        assert row['group_order']==(row['trial']+row['group_order_position'])%2
        assert row['load']==(row['trial']+(2-row['load_position'] if row['group_order'] else row['load_position']))%3
        assert row['order']==(row['trial']+row['load']+row['order_position'])%2
        if line.startswith('baseline '):
            assert key not in base_by_key;base_by_key[key]=row;baselines.append(row);continue
        assert row['matched']==1
        which=(row['trial']+(7-row['position'] if row['order'] else row['position']))%8
        assert row['entry']==SHAPES[which%4] and row['kind']==['bpf','native'][which//4]
        base=base_by_key[key]
        assert all(row['base_'+k]==base[k] for k in ['cycles','ticks','enabled','running'])
        assert row['load_position']==base['load_position'] and row['order_position']==base['order_position'] and row['group_order_position']==base['group_order_position'] and row['cohort_position']==base['cohort_position']
        group_key=key[:-1];case=(row['kind'],row['entry'])
        assert case not in groups.setdefault(group_key,{})
        row['adjusted_cycles']=(row['cycles']-base['cycles'])/row['repetitions']
        row['adjusted_ticks']=(row['ticks']-base['ticks'])/row['repetitions']
        groups[group_key][case]=row
        samples.append({k:v for k,v in row.items() if not k.startswith('base_')})
    assert len(samples)==report['record']['timing_samples']==5952 and len(baselines)==1488 and len(timer)==1
    assert len(groups)==744 and all(len(v)==8 for v in groups.values())
    timings=[];paired=[];gap=[];order_cycles=[];order_change=[];load_cycles=[];load_change=[]
    # The fixed recurrence/target/walk setup lives in timing-execution.csv.
    common=dict(records=255,trials=31,warmup_invocations=64)
    group_cycles=[];group_change=[]
    for cohort in [0,1]:
        for group_order in [0,1]:
            rounds={(load,o):[groups[(cohort,group_order,load,t,o)] for t in range(31)] for load in range(3) for o in [0,1]}
            def contrast(r,kind,q):
                return (r[(kind,'last'+str(q))]['cycles']-r[(kind,'first'+str(q))]['cycles'])/r[(kind,'first'+str(q))]['repetitions']
            for load in range(3):
                for o in [0,1]:
                    rr=rounds[(load,o)]
                    for kind in ['bpf','native']:
                        for shape in SHAPES:
                            values=[r[(kind,shape)] for r in rr]
                            timings.append(dict(**common,cohort=cohort,repetitions=64 if cohort else 16,group_order=group_order,load=load,order=o,kind=kind,entry=shape,
                                **{'cycles_'+k:v for k,v in stats([r['adjusted_cycles'] for r in values]).items()},
                                **{'ticks_'+k:v for k,v in stats([r['adjusted_ticks'] for r in values]).items()}))
                            if load:
                                diffs=[b[(kind,shape)]['adjusted_cycles']-a[(kind,shape)]['adjusted_cycles'] for a,b in zip(rounds[(0,o)],rr)]
                                load_cycles.append(dict(**common,cohort=cohort,repetitions=64 if cohort else 16,group_order=group_order,load=load,reference_load=0,order=o,kind=kind,entry=shape,comparison='load_minus_load0',**stats(diffs)))
                        for q in [4,16]:
                            paired.append(dict(**common,cohort=cohort,repetitions=64 if cohort else 16,group_order=group_order,load=load,order=o,kind=kind,quantum=q,comparison='last_minus_first',**stats([contrast(r,kind,q) for r in rr])))
                            if load:
                                diffs=[contrast(b,kind,q)-contrast(a,kind,q) for a,b in zip(rounds[(0,o)],rr)]
                                load_change.append(dict(**common,cohort=cohort,repetitions=64 if cohort else 16,group_order=group_order,load=load,reference_load=0,order=o,kind=kind,quantum=q,comparison='load_last_first_minus_load0_last_first',**stats(diffs)))
                    for shape in SHAPES:
                        gap.append(dict(**common,cohort=cohort,repetitions=64 if cohort else 16,group_order=group_order,load=load,order=o,entry=shape,comparison='bpf_minus_native',**stats([r[('bpf',shape)]['adjusted_cycles']-r[('native',shape)]['adjusted_cycles'] for r in rr])))
                for kind in ['bpf','native']:
                    for shape in SHAPES:
                        diffs=[b[(kind,shape)]['adjusted_cycles']-a[(kind,shape)]['adjusted_cycles'] for a,b in zip(rounds[(load,0)],rounds[(load,1)])]
                        order_cycles.append(dict(**common,cohort=cohort,repetitions=64 if cohort else 16,group_order=group_order,load=load,kind=kind,entry=shape,comparison='reverse_minus_forward',**stats(diffs)))
                    for q in [4,16]:
                        diffs=[contrast(b,kind,q)-contrast(a,kind,q) for a,b in zip(rounds[(load,0)],rounds[(load,1)])]
                        order_change.append(dict(**common,cohort=cohort,repetitions=64 if cohort else 16,group_order=group_order,load=load,kind=kind,quantum=q,comparison='reverse_last_first_minus_forward_last_first',**stats(diffs)))
        for load in range(3):
            for order in [0,1]:
                aa=[groups[(cohort,0,load,t,order)] for t in range(31)]
                bb=[groups[(cohort,1,load,t,order)] for t in range(31)]
                for kind in ['bpf','native']:
                    for shape in SHAPES:
                        diffs=[b[(kind,shape)]['adjusted_cycles']-a[(kind,shape)]['adjusted_cycles'] for a,b in zip(aa,bb)]
                        group_cycles.append(dict(**common,cohort=cohort,repetitions=64 if cohort else 16,load=load,order=order,kind=kind,entry=shape,comparison='group_reversed_minus_forward',**stats(diffs)))
                    for q in [4,16]:
                        diffs=[contrast(b,kind,q)-contrast(a,kind,q) for a,b in zip(aa,bb)]
                        group_change.append(dict(**common,cohort=cohort,repetitions=64 if cohort else 16,load=load,order=order,kind=kind,quantum=q,comparison='group_reversed_last_first_minus_forward_last_first',**stats(diffs)))
    length_cycles=[];length_change=[]
    for group_order in [0,1]:
        for load in range(3):
            for order in [0,1]:
                aa=[groups[(0,group_order,load,t,order)] for t in range(31)]
                bb=[groups[(1,group_order,load,t,order)] for t in range(31)]
                for kind in ['bpf','native']:
                    for shape in SHAPES:
                        diffs=[b[(kind,shape)]['adjusted_cycles']-a[(kind,shape)]['adjusted_cycles'] for a,b in zip(aa,bb)]
                        length_cycles.append(dict(**common,group_order=group_order,load=load,order=order,kind=kind,entry=shape,comparison='batch64_minus_batch16',**stats(diffs)))
                    for q in [4,16]:
                        diffs=[contrast(b,kind,q)-contrast(a,kind,q) for a,b in zip(aa,bb)]
                        length_change.append(dict(**common,group_order=group_order,load=load,order=order,kind=kind,quantum=q,comparison='batch64_last_first_minus_batch16_last_first',**stats(diffs)))
    # Distribution, walk and warmups are constant; repetitions remain per window.
    # Every raw window stays here; no timings or outliers are filtered.
    constants={'distribution','pattern','matched','warmups'}
    samples=[{k:v for k,v in r.items() if k not in constants} for r in samples]
    baselines=[{k:v for k,v in r.items() if k not in constants} for r in baselines]
    execution=[dict(kvm_runs=1,timing_samples=len(samples),bpf_samples=sum(r['kind']=='bpf' for r in samples),native_samples=sum(r['kind']=='native' for r in samples),
        timed_invocations=sum(r['repetitions'] for r in samples),baseline_windows=len(baselines),warmups_per_window=64,batch_lengths="16;64",trials=31,workloads=1,batch_lengths_tested=2,copies=3,window_orders=2,group_orders=2,group_order_precedence='trial_parity',forward_first_trials=16,reversed_first_trials=15,batch_precedence='trial_parity',batch16_first_trials=16,batch64_first_trials=15,recurrence_iterations=112,distribution=0,pattern=0,records=255,matched_windows=len(samples),
        negative_cycles=sum(r['adjusted_cycles']<0 for r in samples),negative_ticks=sum(r['adjusted_ticks']<0 for r in samples),
        multiplexed=sum(r['enabled']!=r['running'] for r in samples),baseline_multiplexed=sum(r['enabled']!=r['running'] for r in baselines))]
    execution[0].update({k:v for k,v in timer[0].items() if k not in execution[0]})
    tables=[('samples.csv',samples),('baselines.csv',baselines),('timings.csv',timings),('paired-cycles.csv',paired),('native-gap.csv',gap),('order-cycles.csv',order_cycles),('paired-order-change.csv',order_change),('load-cycles.csv',load_cycles),('paired-load-change.csv',load_change),('group-order-cycles.csv',group_cycles),('paired-group-order-change.csv',group_change),('length-cycles.csv',length_cycles),('paired-length-change.csv',length_change),('timing-execution.csv',execution)]
    if csv_dir:
        for name,rows in tables:
            with (csv_dir/name).open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        assert sum(p.stat().st_size for p in csv_dir.glob('*.csv'))<=1000000
    print(json.dumps(dict(execution=execution,csv_bytes=sum(p.stat().st_size for p in csv_dir.glob('*.csv'))) if csv_dir else dict(tables=tables)))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--csv-dir',type=Path,required=True);args=parser.parse_args();extract(args.out.resolve(),args.csv_dir)
