#!/usr/bin/env python3
"""Extract the bounded multi-session control; no policy-price acceptance."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.named_cohort import write
from runtime.process.task_cohort import collect

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    _,metrics=collect(args.run,args.out/'live')
    assert metrics['positive_compiled_calls']==56
    assert metrics['selected_workload_processes']==2
    def table(arm,name):
        return list(csv.DictReader(gzip.decompress((args.run/arm/(name+'.gz')).read_bytes()).decode().splitlines()))
    processes=[];jobs=[];overlaps=[];engagement=[];diagnostics=[];sessions=[]
    for arm in ['native','compiled']:
        for session in range(2):
            local=[];pfns=set();worker_pids=set()
            counts=table(arm,f'session-{session}/call-counts-pid.csv')if arm=='compiled'else[]
            counted={r['pid']:r for r in counts if int(r['calls'])>0}
            assert len(counted)==len(counts)
            seen=set()
            for group in range(2):
                rows=table(arm,f'cow-{session}/process-{group}.csv')
                data=table(arm,f'cow-{session}/jobs-{group}.csv')
                assert len(rows)==len(data)==8
                assert len({r['pid']for r in rows})==1
                worker_pids.add(rows[0]['pid'])
                for index,r in enumerate(rows):
                    assert int(r['phase'][:2])==index and int(r['group'])==group
                    assert r['jobs']=='1'and r['errors']=='0'and r['pid']==r['pgrp']
                    assert int(r['shared_pfn'])>0;pfns.add(r['shared_pfn'])
                    eager=int(index in [1,6]or(index in [2,5]and group==0)or(index==3 and group==1))
                    assert int(r['eager'])==eager and r['exclusive_before']=='0'
                    assert int(r['exclusive_after'])==(4096 if eager else 0)
                    assert (r['probe_pfn']!=r['shared_pfn'])if eager else(r['probe_pfn']==r['shared_pfn'])
                    job=data[index];assert job['phase']==r['phase']and job['job']=='0'and job['errors']=='0'
                    assert job['digest']==r['digest']and int(job['elapsed_ns'])>0
                    local.append(r);processes.append(dict(arm=arm,session=session,**r))
                    jobs.append(dict(arm=arm,session=session,group=group,**job))
                    if arm=='compiled':
                        version=0 if index==7 else 2 if eager else 1
                        found=counted.get(job['pid'])
                        assert bool(found)==bool(version)
                        if found:
                            assert int(found['version'])==version and found['calls']=='1'
                            seen.add(job['pid'])
                        engagement.append(dict(session=session,group=group,phase=r['phase'],pid=job['pid'],expected_version=version,observed_version=found['version']if found else 0,calls=found['calls']if found else 0))
            assert len(pfns)==1 and len(worker_pids)==2
            for phase in sorted({r['phase']for r in local}):
                parts=[r for r in local if r['phase']==phase]
                begin=[int(r['begin_ns'])for r in parts];end=[int(r['end_ns'])for r in parts]
                assert len(parts)==2 and all(e>b for b,e in zip(begin,end))
                overlaps.append(dict(arm=arm,session=session,phase=phase,overlap_ns=min(end)-max(begin)))
            sessions.append(dict(arm=arm,session=session,begin_ns=min(int(r['begin_ns'])for r in local),end_ns=max(int(r['end_ns'])for r in local),worker_groups=len(worker_pids),completed_timed_jobs=16))
            if arm=='compiled':
                remaining=[r for r in counts if r['pid']not in seen]
                assert len(seen)==14 and len(remaining)==14
                assert all(r['calls']=='1'for r in remaining)
                diagnostics.extend(dict(session=session,**r)for r in remaining)
    cross=[]
    for arm in ['native','compiled']:
        parts=[r for r in sessions if r['arm']==arm]
        cross.append(dict(arm=arm,overlap_ns=min(r['end_ns']for r in parts)-max(r['begin_ns']for r in parts)))
    assert all(r['overlap_ns']>0 for r in cross)
    for name,data in [('processes',processes),('jobs',jobs),('worker-overlap',overlaps),('sessions',sessions),('session-overlap',cross),('job-engagement',engagement),('diagnostic-counts',diagnostics)]:
        write(args.out/(name+'.csv'),data)
    write(args.out/'differentials.csv',json.loads(gzip.decompress((args.run/'differential.json.gz').read_bytes())))
    write(args.out/'summary.csv',[dict(kvm_boots=2,sessions_per_compiled_guest=2,worker_groups_per_guest=4,completed_jobs_both_guests=128,compiled_calls=56,selected_timed_job_calls=28,diagnostic_calls=28,new_linked_names=0,per_call_cost='not measured',usefulness='not remeasured; previous fixed case closed negative')])
    print(json.dumps(metrics))

if __name__=='__main__':main()
