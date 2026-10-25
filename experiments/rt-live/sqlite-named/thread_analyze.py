#!/usr/bin/env python3
"""Extract the real threaded SQLite run without giving observer times price credit."""
import argparse,gzip,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import rows,write
from analyze import table

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);run=a.raw/'observed'
    _,metrics=collect(run,a.out/'live')
    applications=[];leaders=[];checks=[];objects=[];pairs=[];threads={}
    for arm in ['native','compiled']:
        local=[];processes=set();tasks=set();identities=set()
        for group in range(2):
            jobs=table(run,arm,f'applications-{group}.csv');assert len(jobs)==5
            pid=int(jobs[0]['pid']);tid=int(jobs[0]['tid']);assert pid>0 and tid>0 and pid!=tid
            assert pid not in processes and tid not in tasks;processes.add(pid);tasks.add(tid)
            local.append(jobs)
            if arm=='compiled':threads[tid]=group
            for sequence,row in enumerate(jobs,1):
                assert int(row['sequence'])==sequence and int(row['block'])==0 and row['cell']==['native','unchanged','eager','per-process','reverse'][sequence-1]
                assert int(row['group'])==group and int(row['pid'])==int(row['pgrp'])==pid and int(row['tid'])==tid
                assert int(row['cpu'])==group+1 and row['errors']=='0'
                assert int(row['queries'])==int(row['units'])==(100 if group else 8)
                wanted=[0,1,2,1 if group else 2,2 if group else 1][sequence-1]
                assert int(row['version'])==(wanted if arm=='compiled'else 0)
                applications.append(dict(arm=arm,**row))
            diagnostic=table(run,arm,f'leaders-{group}.csv');assert len(diagnostic)==5
            for sequence,row in enumerate(diagnostic,1):
                assert int(row['sequence'])==sequence and int(row['group'])==group
                assert int(row['pid'])==int(row['tid'])==pid and row['calls']=='8'and row['errors']=='0'
                leaders.append(dict(arm=arm,**row))
            control=table(run,arm,f'checks-{group}.csv');assert len(control)==16 and all(r['errors']=='0'for r in control)
            checks.extend(dict(arm=arm,**r)for r in control)
            obj=table(run,arm,f'object-{group}.csv');assert len(obj)==1 and obj[0]['access']=='0'and obj[0]['bytes']=='67268608'
            identities.add((obj[0]['device'],obj[0]['inode']));objects.extend(dict(arm=arm,**r)for r in obj)
        assert len(identities)==1
        data=table(run,arm,'pairs.csv');assert len(data)==5
        for first,second,pair in zip(*local,data):
            overlap=min(int(first['end_ns']),int(second['end_ns']))-max(int(first['begin_ns']),int(second['begin_ns']))
            assert overlap==int(pair['overlap_ns'])>0 and pair['errors']=='0'
            assert all(int(pair['begin_ns'])<=int(r['begin_ns'])<int(r['end_ns'])<=int(pair['end_ns'])for r in [first,second])
            pairs.append(dict(arm=arm,price_credit=False,**pair))
    observed=rows(a.out/'live/task-counts.csv');worker_counts=[]
    for tid,group in threads.items():
        for version in [1,2]:
            data=[r for r in observed if int(r['pid'])==tid and int(r['version'])==version]
            assert len(data)==1 and int(data[0]['calls'])==(205 if group else 21)
            worker_counts.append(dict(group=group,**data[0]))
    compiled_leaders={int(r['pid'])for r in leaders if r['arm']=='compiled'}
    assert not any(int(r['pid'])in compiled_leaders and int(r['calls'])for r in observed)
    setup=[r for r in observed if int(r['pid'])not in threads]
    assert sum(int(r['calls'])for r in setup)==18
    assert sum(int(r['calls'])for r in worker_counts)==452 and metrics['positive_compiled_calls']==470
    before=rows(a.raw/'before-reader/functions.csv');assert len(before)==1 and before[0]['execution_hits']=='18'
    before_excluded=rows(a.raw/'before-reader/task-counts-excluded.csv')
    assert sum(int(r['calls'])for r in before_excluded if int(r['pid'])in threads)==452
    for name,data in [('applications',applications),('leaders',leaders),('checks',checks),('objects',objects),('pairs',pairs),('worker-counts',worker_counts),('setup-counts',setup),('before-functions',before),('before-excluded',before_excluded)]:write(a.out/(name+'.csv'),data)
    inputs=[];plan=json.loads(gzip.decompress((run/'plan.json.gz').read_bytes()))
    for name,path in [('image',plan['image']),*plan['files'].items()]:
        b=Path(path).read_bytes();inputs.append(dict(name=name,path=path,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
    write(a.out/'inputs.csv',inputs)
    summary=dict(kvm_boots=2,process_groups=2,selected_worker_threads=2,checked_sqlite_requests=sum(int(r['queries'])for r in applications),overlapping_pairs=len(pairs),compatibility_observations=len(checks),leader_native_mmap_calls=sum(int(r['calls'])for r in leaders),compiled_leader_hits=0,worker_compiled_calls=452,setup_compiled_calls=18,old_credited_calls=18,new_credited_calls=470,new_linked_names=0,per_call_cost='unmeasured',price_credit=False,independent_compiled_stateful_algorithms=False)
    write(a.out/'summary.csv',[summary]);print(json.dumps(summary))

if __name__=='__main__':main()
