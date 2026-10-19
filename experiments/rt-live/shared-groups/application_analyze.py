#!/usr/bin/env python3
"""Check actual task versions, shared objects and complete BusyBox job results."""
import argparse
import csv
import gzip
import io
import json
import math
import statistics
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.measurement import table
from runtime.pipeline import check_plan

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def uniform_comparisons(processes,overlap,run,policies):
    """Compare complete equal-volume windows, retaining every uniform control.

    These are chronological workload observations, not a causal policy proof.
    A short control cannot price a longer mixed batch.
    """
    assert policies and len(set(policies))==len(policies)
    windows={}
    for window in overlap:
        if window['run']!=run:continue
        phase=window['phase'];arm=window['arm']
        local=[x for x in processes if x['run']==run and x['arm']==arm and x['phase']==phase]
        assert len(local)==2 and {int(x['group'])for x in local}=={0,1}
        assert (arm,phase)not in windows
        windows[arm,phase]=dict(window,volume=tuple(int(next(x for x in local if int(x['group'])==g)['jobs'])for g in range(2)))
    output=[]
    for policy in ['mixed','opposite']:
        for phase in sorted(p for arm,p in windows if arm=='compiled'and p.endswith('-'+policy)):
            mixed=windows['compiled',phase];native=windows['native',phase]
            assert mixed['volume']==native['volume']
            assert mixed['overlap_ns']>0 and native['overlap_ns']>0
            for uniform in policies:
                controls=sorted(p for arm,p in windows if arm=='compiled'and p.endswith('-'+uniform))
                assert controls,('missing uniform policy',uniform)
                for control in controls:
                    c=windows['compiled',control];n=windows['native',control]
                    assert mixed['volume']==c['volume']==n['volume'],('unequal request volume',phase,control)
                    assert c['overlap_ns']>0 and n['overlap_ns']>0
                    raw=mixed['makespan_ns']/c['makespan_ns']
                    normalized=(mixed['makespan_ns']/native['makespan_ns'])/(c['makespan_ns']/n['makespan_ns'])
                    output.append(dict(run=run,mixed_phase=phase,uniform_policy=uniform,uniform_phase=control,
                        inventory_requests=mixed['volume'][0],authorization_requests=mixed['volume'][1],
                        mixed_ns=mixed['makespan_ns'],uniform_ns=c['makespan_ns'],
                        mixed_native_ns=native['makespan_ns'],uniform_native_ns=n['makespan_ns'],
                        mixed_over_uniform=raw,matched_native_ratio=normalized,
                        scope='whole concurrent equal-volume batches; every chronological control retained; no causal proof'))
    assert output,'no mixed/opposite windows to compare'
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--observed',default='observed-versions');p.add_argument('--cost',default='cost-versions')
    p.add_argument('--concurrent-phase',action='append',help='require overlap only in these workload phases; default: every phase')
    p.add_argument('--uniform-policy',action='append',help='compare mixed/opposite batches with every window of this uniform policy; requires equal request volumes and concurrent clients')
    a=p.parse_args();raw=a.raw.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    jobs=[];processes=[];overlap=[];commands=[];counts=[];objects=[];attachments=[];checks=[];arms=[]
    states={};roots={};owners={};all_counts=Counter();used_counts=Counter();kinds={};expected_versions={}
    for run in [a.observed,a.cost]:
        r=raw/run;plan=read(r/'plan.json.gz');check_plan(plan,r)
        assert ('observer.o'in plan['files'])==(run==a.observed)
        phases=[]
        for session in range(2):
            requests=[json.loads(x)for x in gzip.decompress((r/f'session-{session}-requests.jsonl.gz').read_bytes()).splitlines()]
            replies=[json.loads(x)for x in gzip.decompress((r/'compiled'/f'session-{session}/commands.jsonl.gz').read_bytes()).splitlines()]
            assert len(requests)==len(replies)
            bindings=[]
            for index,(request,reply)in enumerate(zip(requests,replies)):
                commands.append(dict(run=run,session=session,command=index,request=json.dumps(request),reply=json.dumps(reply)))
                if request['op']in ['exec','spawn']:
                    if reply['errno']:continue
                    kinds[run]=('credential-wire request'if request['argv'][-1]=='wire'else
                                'credential-service request'if request['argv'][-1]=='service'else'BusyBox job')
                    phase=request['argv'][2];pid=int(reply['pid']);assert reply['children_drained']==(request['op']=='exec')
                    states[run,session,phase]=bindings;roots[run,session,phase]=pid
                    if session==0:phases.append(phase)
                elif request['op']not in ['join','job_status']:bindings=reply['bindings']
            assert not bindings
            expected_versions[run,session]={int(b['version'])for key,value in states.items()
                if key[0]==run and key[1]==session for b in value}
        for arm in ['native','compiled']:
            for name in ['clock-before','clock-after']:
                assert gzip.decompress((r/arm/(name+'.gz')).read_bytes()).strip()==b'tsc'
            arms.append(dict(run=run,arm=arm,launch_rc=int(gzip.decompress((r/arm/'launch.rc.gz').read_bytes()))))
            for phase in phases:
                current=[]
                for group in range(2):
                    process=rows(r/arm/f'app-{group}-{phase}-process.csv.gz')[0]
                    pid=int(process['pid']);assert pid==int(process['pgrp'])and process['errors']=='0'
                    if arm=='compiled':assert pid==roots[run,group,phase]
                    begin,end=int(process['begin_ns']),int(process['end_ns']);assert end>begin
                    body=gzip.decompress((r/arm/f'g{group}-{phase}.csv.gz').read_bytes()).decode()
                    observations=[x for x in body.splitlines()if x.startswith('check,')]
                    assert len(observations)==int(process['checks'])and all(x.endswith(',1')for x in observations)
                    checks.append(dict(run=run,arm=arm,phase=phase,group=group,checks=len(observations),errors=0))
                    local=rows(r/arm/f'app-{group}-{phase}-jobs.csv.gz')
                    assert len(local)==int(process['jobs'])and [int(x['job'])for x in local]==list(range(len(local)))
                    bindings=states[run,group,phase]if arm=='compiled'else[]
                    version=int(bindings[0]['version'])if bindings else 0
                    for job in local:
                        assert job['correct']==job['allow']==job['deny']=='1'and int(job['child_pgrp'])==pid
                        if 'input_gid'in job:
                            assert int(job['decision'])==(int(job['input_gid'])&1)
                        child=int(job['child_pid']);assert int(job['elapsed_ns'])>0
                        jobs.append(dict(run=run,arm=arm,phase=phase,group=group,version=version,**job))
                        if run==a.observed and arm=='compiled':owners[group,child]=(phase,version,'request child')
                    if run==a.observed and arm=='compiled':owners[group,pid]=(phase,version,'client/server')
                    processes.append(dict(run=run,arm=arm,phase=phase,version=version,elapsed_ns=end-begin,**process))
                    current.append((begin,end))
                shared=min(x[1]for x in current)-max(x[0]for x in current)
                required=a.concurrent_phase is None or phase in a.concurrent_phase
                if required:assert shared>0
                overlap.append(dict(run=run,arm=arm,phase=phase,overlap_ns=shared,concurrency_required=required,
                                    makespan_ns=max(x[1]for x in current)-min(x[0]for x in current)))
    if a.concurrent_phase:assert set(a.concurrent_phase)<=set(phases)
    run=raw/a.observed/'compiled'
    for session in range(2):
        local=rows(run/f'session-{session}/sample-attachments.csv.gz')
        assert {int(x['version'])for x in local}==expected_versions[a.observed,session]
        assert len({int(x['slot'])for x in local})==len(expected_versions[a.observed,session]) and all(x['rc']=='0'for x in local)
        attachments.extend(dict(session=session,**x)for x in local)
        for x in rows(run/f'session-{session}/call-counts-pid.csv.gz'):
            version=int(x['version']);pid=int(x['pid']);calls=int(x['calls']);assert pid==int(x['tgid'])
            all_counts[session,version]+=calls
            if not calls or (session,pid)not in owners:continue
            phase,expected,role=owners[session,pid]
            assert version==expected and version>0,(session,pid,version,expected)
            used_counts[session,version]+=calls
            counts.append(dict(session=session,phase=phase,role=role,**x))
        for x in rows(run/f'session-{session}/object-identities.csv.gz'):
            pid=int(x['pid'])
            if (session,pid)not in owners:continue
            phase,expected,role=owners[session,pid]
            assert int(x['version'])==expected and expected>0 and int(x['address'])!=0
            objects.append(dict(session=session,phase=phase,role=role,**x))
    for session in range(2):
        for version in expected_versions[a.observed,session]:assert used_counts[session,version]>0
    group_objects={x['address']for x in objects if x['tag']=='1'};assert len(group_objects)==1
    for phase in plan.get('mixed_phases',['03-mixed','04-opposite','06-opposite','07-mixed']):
        assert {int(x['session'])for x in objects if x['phase']==phase and x['tag']=='1'}=={0,1}
        assert {int(x['version'])for x in objects if x['phase']==phase and x['tag']=='1'}=={1,2}
    distributions=[]
    for arm in ['native','compiled']:
        for group in range(2):
            for phase in sorted({x['phase']for x in jobs}):
                population=[int(x['elapsed_ns'])for x in jobs if x['run']==a.cost and x['arm']==arm and x['group']==group and x['phase']==phase]
                population.sort();assert population
                distributions.append(dict(arm=arm,group=group,phase=phase,samples=len(population),
                    median_ns=statistics.median(population),p95_ns=population[math.ceil(.95*len(population))-1],
                    p99_ns=population[math.ceil(.99*len(population))-1],max_ns=max(population)))
    contrasts=[]
    by={(x['arm'],x['group'],x['phase']):x for x in distributions}
    uniform_policies=[phase.split('-',1)[1]for phase in phases if phase.startswith(('01-','02-'))]
    for group in range(2):
        for policy in plan.get('comparison_policies',[*uniform_policies,'mixed','opposite']):
            policy_phases=[x for x in sorted({v['phase']for v in distributions})if x.endswith('-'+policy)]
            ratios=[by['compiled',group,x]['median_ns']/by['native',group,x]['median_ns']for x in policy_phases]
            contrasts.append(dict(group=group,policy=policy,windows=len(ratios),
                median_matched_native_ratio=statistics.median(ratios),min_ratio=min(ratios),max_ratio=max(ratios),
                scope='whole '+kinds[a.cost]+'; matched chronological windows, not a causal benefit proof'))
    batches=[];windows={(x['arm'],x['phase']):x for x in overlap if x['run']==a.cost}
    for phase in sorted({x['phase']for x in overlap if x['run']==a.cost}):
        n,c=windows['native',phase]['makespan_ns'],windows['compiled',phase]['makespan_ns']
        batches.append(dict(phase=phase,native_makespan_ns=n,compiled_makespan_ns=c,ratio=c/n,
                            scope='both clients complete;includes request/client setup and drain inside the measured batch'))
    for name,data in [('jobs',jobs),('processes',processes),('overlap',overlap),('commands',commands),
                      ('counts',counts),('objects',objects),('attachments',attachments),('checks',checks),
                      ('arms',arms),('distributions',distributions),('contrasts',contrasts),('batch-contrasts',batches)]:table(out,name,data)
    if a.uniform_policy:table(out,'uniform-comparisons',uniform_comparisons(processes,overlap,a.cost,a.uniform_policy))
    summary=dict(compiled_calls_attributed=sum(used_counts.values()),
        other_calls_excluded=sum(all_counts.values())-sum(used_counts.values()),shared_group_info_objects=1,
        workload_processes=len(processes),checked_jobs=len(jobs),compatibility_checks=sum(x['checks']for x in checks),
        output_comparisons=len(phases)*4,distinct_algorithms=len(plan.get('algorithm_labels',['scalar','pairs'])),
        resident_copies_per_session=len(expected_versions[a.observed,0]),new_linked_names=0,
        benefit='not established by this extraction; retain native shams and complete distributions')
    table(out,'summary',[dict(metric=k,value=v)for k,v in summary.items()]);print(json.dumps(summary))

if __name__=='__main__':main()
