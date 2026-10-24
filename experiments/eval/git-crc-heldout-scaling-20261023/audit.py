#!/usr/bin/env python3
"""Recompute prices from individual child counters and check scaling arithmetic."""
import argparse
import collections
import csv
import gzip
import json
import math
from fractions import Fraction as Q
from pathlib import Path

HERE=Path(__file__).resolve().parent

def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))

def table(path):
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'rt')as stream:return list(csv.DictReader(stream))

def stats(values,prefix):
    values=sorted(values)
    n=len(values)
    return {prefix+'_median':(values[(n-1)//2]+values[n//2])/2,
            prefix+'_p05':values[(n+19)//20-1],
            prefix+'_p95':values[(19*n+19)//20-1]}

def audit(raw,report):
    plan=record(raw/'plan.json.gz');origin=Path(plan['source_run']);inputs=raw/'inputs'
    snapshots=0
    for name in plan['snapshots']:
        assert gzip.decompress((inputs/name).read_bytes())==gzip.decompress((origin/name).read_bytes())
        snapshots+=1
    assert record(inputs/'state.json.gz')['complete']
    facts=record(inputs/'pack-fixtures.json.gz')['heldout']
    arms=['original','selected','native-original','native-candidate']
    pairs={'original':'native-original','selected':'native-candidate'}
    workers_set=[1,2,4,8,16]
    data={};checked_outputs=counter_sums=provider_requests=zero_counters=0
    for copy in[1,2]:
        receipt=record(inputs/f'heldout-{copy}-command.json.gz')
        assert '-enable-kvm'in receipt['argv']
        grouped=collections.defaultdict(list)
        for row in table(inputs/f'heldout-{copy}/jobs.csv.gz'):
            key=tuple(row[k]for k in['stage','workers','arm','block','replay','ordinal'])
            grouped[key].append(row)
            assert row['pack']=='heldout'and row['hash']==facts['expected_hash']and row['index_match']=='1'
            assert int(row['index_bytes'])==facts['index_bytes']
            assert int(row['compiled'])==int(row['arm']in['original','selected'])
            assert int(row['version'])==(3 if row['arm']=='selected'else 1)
            checked_outputs+=1;provider_requests+=int(row['commands'])*int(row['compiled'])
            zero_counters+=int(row['task_clock_ns'])==0
        for batch in table(inputs/f'heldout-{copy}/batches.csv.gz'):
            key=tuple(batch[k]for k in['stage','workers','arm','block','replay','ordinal'])
            children=grouped[key];workers=int(batch['workers'])
            assert len(children)==workers==int(batch['jobs'])
            total_cpu=sum(int(child['task_clock_ns'])for child in children)
            assert total_cpu==int(batch['task_clock_ns']);counter_sums+=1
            if batch['stage']=='timed':
                identity=copy,batch['arm'],workers
                data.setdefault(identity,[]).append((int(batch['block']),int(batch['replay']),
                                                    total_cpu,int(batch['batch_ns'])))
    for copy in[1,2]:
        for arm in arms:
            for workers in workers_set:
                values=data[copy,arm,workers];values.sort()
                assert {(b,r)for b,r,_,_ in values}=={(b,r)for b in range(24)for r in range(4)}and len(values)==96
    def values(copy,arm,workers,clock='task-clock'):
        return [r[2 if clock=='task-clock'else 3]for r in data[copy,arm,workers]]
    numeric=paired=0;counts=collections.Counter();seen=set()
    def equal(row,expected):
        nonlocal numeric
        for key,value in expected.items():
            assert math.isclose(float(row[key]),float(value),rel_tol=1e-12,abs_tol=1e-9),(row['kind'],row['copy'],key,row[key],value)
            numeric+=1
    output=table(report)
    for row in output:
        kind=row['kind']
        if kind=='count':continue
        assert kind in['price','matched_cost','matched_scaling','benefit_decomposition']
        counts[kind]+=1
        identity=tuple(row[k]for k in['kind','copy','workers','arm','native','clock','lower_callers','upper_callers'])
        assert identity not in seen;seen.add(identity)
        copy=int(row['copy']);assert copy in[1,2]
        clock=row['clock'];assert clock in['task-clock','wall']
        if kind!='matched_scaling':workers=int(row['workers']);assert workers in workers_set
        if kind=='price':
            assert row['arm']in arms
            v=values(copy,row['arm'],workers,clock)
            equal(row,dict(batches=96,jobs=96*workers,total_ns=sum(v),mean_ns_per_job=Q(sum(v),96*workers)))
        elif kind=='matched_cost':
            assert clock=='task-clock'and pairs[row['arm']]==row['native']
            c=values(copy,row['arm'],workers);n=values(copy,row['native'],workers)
            difference=[Q(a-b,workers)for a,b in zip(c,n)]
            equal(row,dict(paired_windows=96,ratio_of_sums=Q(sum(c),sum(n)),
                excess_mean_ns_per_job=Q(sum(c)-sum(n),96*workers),
                nonpositive_pairs=sum(x<=0 for x in difference),
                **stats([Q(a,b)for a,b in zip(c,n)],'ratio'),
                **stats(difference,'excess_ns_per_job')))
        elif kind=='benefit_decomposition':
            assert clock=='task-clock'
            co,cs,no,ns=[values(copy,arm,workers)for arm in arms]
            a,b,c,d=map(sum,[co,cs,no,ns]);jobs=96*workers
            original_excess=Q(a-c,jobs);candidate_excess=Q(b-d,jobs)
            compiled_gain=Q(a-b,jobs);native_gain=Q(c-d,jobs)
            assert compiled_gain-native_gain==original_excess-candidate_excess
            cg=[Q(x-y,workers)for x,y in zip(co,cs)]
            ng=[Q(x-y,workers)for x,y in zip(no,ns)]
            er=[Q(x-z-y+t,workers)for x,y,z,t in zip(co,cs,no,ns)]
            assert all(x-y==z for x,y,z in zip(cg,ng,er))
            equal(row,dict(paired_windows=96,
                original_compiled_ns_per_job=Q(a,jobs),candidate_compiled_ns_per_job=Q(b,jobs),
                original_native_ns_per_job=Q(c,jobs),candidate_native_ns_per_job=Q(d,jobs),
                compiled_gain_ns_per_job=compiled_gain,native_gain_ns_per_job=native_gain,
                excess_reduction_ns_per_job=original_excess-candidate_excess,
                compiled_gain_percent=100*Q(a-b,a),native_gain_percent=100*Q(c-d,c),
                mean_identity_residual_ns=0,**stats(cg,'compiled_gain_ns'),
                **stats(ng,'native_gain_ns'),**stats(er,'excess_reduction_ns')))
        else:
            assert pairs[row['arm']]==row['native']
            low,high=int(row['lower_callers']),int(row['upper_callers'])
            assert[low,high]in[[1,8],[8,16],[1,16]]
            a=values(copy,row['arm'],low,clock);b=values(copy,row['arm'],high,clock)
            c=values(copy,row['native'],low,clock);d=values(copy,row['native'],high,clock)
            # Express each endpoint as cost/job before computing growth. This
            # keeps the different job populations explicit for both clocks.
            ca,cb,na,nb=[Q(sum(v),w*96)for v,w in[(a,low),(b,high),(c,low),(d,high)]]
            cg=cb/ca if clock=='task-clock'else ca/cb
            ng=nb/na if clock=='task-clock'else na/nb
            growth=(cb/nb)/(ca/na)
            windows=[(Q(y,high)/Q(t,high))/(Q(x,low)/Q(z,low))for x,y,z,t in zip(a,b,c,d)]
            paired+=len(windows)
            equal(row,dict(compiled_growth=cg,native_growth=ng,overhead_growth=growth,
                           paired_windows=96,**stats(windows,'overhead_growth')))
    assert counts==dict(price=80,matched_cost=20,benefit_decomposition=10,matched_scaling=24)
    published={row['metric']:int(row['value'])for row in output if row['kind']=='count'}
    expected=dict(price_cells=80,matched_cost_cells=20,decomposition_cells=10,
        scaling_cells=24,paired_scaling_windows=paired,source_KVM_guests=2,
        source_checked_Git_outputs=checked_outputs,source_compiled_provider_requests=provider_requests,
        new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
    assert published==expected
    assert(checked_outputs,counter_sums,provider_requests)==(23936,3848,50959744)
    proof=dict(**expected,source_child_counter_sums=counter_sums,source_zero_child_counters=zero_counters,
               source_snapshots_byte_equal=snapshots,independent_numeric_fields=numeric)
    (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()))
    print(json.dumps(proof))
    return proof

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw',type=Path)
    parser.add_argument('--report',type=Path,default=HERE/'results.csv')
    args=parser.parse_args()
    audit(args.raw.absolute(),args.report)
