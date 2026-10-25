#!/usr/bin/env python3
"""Read cooperative recovery and the bounded credential-constructor source cut."""
import argparse,gzip,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import rows,write
from analyze import table

def read(path):return json.loads(gzip.decompress(path.read_bytes()))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['raw','constructors','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);run=a.raw/'observed'
    _,metrics=collect(run,a.out/'live')
    recovery=[];jobs=[];checks=[];leaders=[];objects=[];pairs=[];thread_ids=set();leader_ids=set()
    expectations={'healthy-owner-refuses-recovery':-22,'frozen-rollback':-1,'pending-commit-refuses':-130,'pending-begin-refuses':-16,'pending-close-retains-leases':-16,'missing-manager-retains-leases':-2,'wrong-manager-retains-leases':-91,'fresh-manager-restores-prior-view':0,'frozen-close-retains-prior-view':-1,'recover-failed-close':0,'live-objects-before-trial':0,'live-objects-after-recovery':0}
    pending={'frozen-rollback','pending-commit-refuses','pending-begin-refuses','pending-close-retains-leases','missing-manager-retains-leases','wrong-manager-retains-leases','frozen-close-retains-prior-view'}
    for arm in ['native','compiled']:
        local=[];inodes=set()
        for group in range(2):
            rec=table(run,arm,f'recovery-{group}.csv');assert len(rec)==12 and {r['check']for r in rec}==set(expectations)
            for r in rec:
                assert int(r['group'])==group and r['errors']=='0'
                assert int(r['rc'])==int(r['expected'])==(expectations[r['check']]if arm=='compiled'else 0)
                assert int(r['active'])==int(arm=='compiled'and r['check']in pending)and r['published']=='0'
                recovery.append(dict(arm=arm,**r))
            app=table(run,arm,f'applications-{group}.csv');assert len(app)==5
            assert len({r['pid']for r in app})==len({r['tid']for r in app})==1
            assert all(r['pid']==r['pgrp']and r['pid']!=r['tid']and r['errors']=='0'and int(r['queries'])==int(r['units'])==(100 if group else 8)for r in app)
            local.append(app);jobs.extend(dict(arm=arm,**r)for r in app)
            if arm=='compiled':thread_ids.add(int(app[0]['tid']));leader_ids.add(int(app[0]['pid']))
            lead=table(run,arm,f'leaders-{group}.csv');assert len(lead)==5 and all(r['pid']==r['tid']==app[0]['pid']and r['calls']=='8'and r['errors']=='0'for r in lead)
            leaders.extend(dict(arm=arm,**r)for r in lead)
            c=table(run,arm,f'checks-{group}.csv');assert len(c)==16 and all(r['errors']=='0'for r in c);checks.extend(dict(arm=arm,**r)for r in c)
            obj=table(run,arm,f'object-{group}.csv');assert len(obj)==1 and obj[0]['access']=='0';inodes.add((obj[0]['device'],obj[0]['inode']));objects.extend(dict(arm=arm,**r)for r in obj)
        assert len(inodes)==1
        joint=table(run,arm,'pairs.csv');assert len(joint)==5
        for first,second,row in zip(*local,joint):
            assert min(int(first['end_ns']),int(second['end_ns']))-max(int(first['begin_ns']),int(second['begin_ns']))==int(row['overlap_ns'])>0
            pairs.append(dict(arm=arm,price_credit=False,**row))
    counts=rows(a.out/'live/task-counts.csv');worker=[r for r in counts if int(r['pid'])in thread_ids];setup=[r for r in counts if int(r['pid'])not in thread_ids]
    assert not any(int(r['pid'])in leader_ids and int(r['calls'])for r in counts)
    assert sum(int(r['calls'])for r in worker)==462 and sum(int(r['calls'])for r in setup)==18 and metrics['positive_compiled_calls']==480
    outcomes=[];scope=[]
    for arm in ['source','catalog-source','providers-source']:
        source=a.constructors/arm;compiled=read(source/'compiled.json.gz');verified=read(source/'verified.json.gz');prepared={r['function']:r for r in read(source/'prepared.json.gz')}
        for row in verified:
            v=row.get('verdict',{});entry=prepared.get(row['function'],{})
            outcomes.append(dict(arm=arm,function=row['function'],compiled=row['ready'],compiler_stage=row['stage'],admitted=v.get('admitted',False),verifier_attempted=v.get('stock_verifier_attempted',False),verifier_stage=v.get('stage',''),entry_status=entry.get('status',''),diagnostic=v.get('verifier_message',row.get('diagnostic','')).strip()))
        scope.append(dict(arm=arm,selected=len(compiled),compiled=sum(r['ready']for r in compiled),admitted=sum(r.get('verdict',{}).get('admitted',False)for r in verified)))
    inputs=[];plan=read(run/'plan.json.gz')
    for name,path in [('image',plan['image']),*plan['files'].items()]:
        data=Path(path).read_bytes();inputs.append(dict(name=name,path=path,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    summary=dict(workload_kvm_boots=2,source_check_boot_logs=len(list(a.constructors.rglob('*.serial.gz'))),sqlite_requests=sum(int(r['queries'])for r in jobs),ordinary_compatibility_checks=len(checks),recovery_observations=len(recovery),actual_frozen_failures=4,successful_worker_recoveries=4,compiled_worker_calls=462,compiled_setup_calls=18,compiled_leader_calls=0,exact_output_hash_comparisons=4,overlapping_workload_pairs=len(pairs),new_linked_names=0,per_call_cost='unmeasured',independent_stateful_algorithms=False,price_credit=False)
    for name,data in [('recovery',recovery),('applications',jobs),('checks',checks),('leaders',leaders),('objects',objects),('pairs',pairs),('worker-counts',worker),('setup-counts',setup),('constructor-outcomes',outcomes),('constructor-scope',scope),('inputs',inputs),('summary',[summary])]:write(a.out/(name+'.csv'),data)
    print(json.dumps(summary))

if __name__=='__main__':main()
