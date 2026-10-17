#!/usr/bin/env python3
"""Measure current-image case-matched call spans, ordinary costs and observation disturbance."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re
from budget_report import rows,text,write,median,percentile
HERE=Path(__file__).resolve().parent


def policy(group,arm,version):
    if arm.startswith('native'):return 'native'
    return ('revised'if str(version)=='1'else'original')if group.endswith('/repeat-01')else('original'if str(version)=='1'else'revised')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    refusal_diagnostics=[];complete=[];checks=[];cases=[];workers=[];access=[];admissions=[];jobs=[];requests=[];loads=[];overlap=[];misses=[];refusals=[];order=[];heartbeats=[];spans=[];exclusions=[]
    images=set();outputs=defaultdict(set)
    def record_refusal(key,base,name,kind,version='',attempt='',admission_rc=''):
        log=text(base/(name+'.verifier.gz'));assert "R1 invalid mem access 'scalar'"in log
        processed=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert processed
        pc=re.findall(r'^(\d+): ',log.split("R1 invalid mem access 'scalar'",1)[0],re.M)[-1]
        refusal_diagnostics.append(dict(**key,kind=kind,version=version,attempt=attempt,admission_rc=admission_rc,processed_instructions=processed[1],instruction_limit=processed[2],fault_instruction=pc,diagnostic="R1 invalid mem access 'scalar'"))
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm;group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        cmd=json.loads(text(command));images.add(cmd['image_sha256']);assert '-enable-kvm'in cmd['argv']
        s=json.loads(text(base/'summary.json.gz'));assert int(text(base/'controller.rc.gz'))==s['errors']==0 and s['functions']==1 and bool(s['native'])==arm.startswith('native')
        assert [text(base/('clock-'+part+'.gz')).strip()for part in ['before','after']]==['tsc','tsc']
        patches=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1'and None not in r for r in patches)
        complete.append(dict(**key,functions=1,installed=int(not s['native']),errors=0,entry_checks=len(patches)))
        for r in rows(base/'checks.csv.gz'):
            assert r['passed']=='1',(base,r)
            if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
        loads.extend(dict(**key,**r)for r in rows(base/'loads.csv.gz'));sw=rows(base/'switch.csv.gz');requests.extend(dict(**key,**r)for r in sw)
        fixed={};work=rows(base/'workloads.csv.gz');assert len(work)==10
        for r in work:
            assert r['rc']=='0';r=dict(r);source=r['workload'];r['workload']='exec-guarded-memory'if source=='memory-mappings'else source
            jobs.append(dict(**key,policy=policy(group,arm,r['version']),**r));outputs[r['workload']].add(text(base/('work-'+r['sequence']+'-'+source+'.log.gz')))
            if source=='memory-mappings':fixed['extra-'+r['sequence']]=r
        local_workers=[];local_cases=[]
        for path in sorted(base.glob('*-exec-cases.csv.gz')):
            stem=path.name.removesuffix('-exec-cases.csv.gz')
            if stem.startswith('concurrent-extra-'):phase='concurrent';version='';role='changing'
            elif stem=='recovery-extra':phase='recovery';version='0';role='native'
            elif stem.startswith('live-'):phase='before-refusal'if stem.startswith('live-before-')else'after-refusal';version=stem.split('-')[2];role=policy(group,arm,version)
            else:phase='fixed';version=fixed[stem]['version'];role=policy(group,arm,version)
            cs=rows(path);ws=[r for w in sorted(base.glob(stem+'-exec-worker-*.csv.gz'))for r in rows(w)];assert len(cs)==4 and len(ws)==10
            for r in cs:
                c=int(r['case']);n=1 if c%2==0 else 4;mode='default-locked'if c<2 else'explicit-unlock'
                assert r['mode']==mode and int(r['workers'])==n
                assert int(r['updates'])==16384*n and int(r['warm_updates'])==4096*n and int(r['allocations_freed'])==n and int(r['access_faults'])==6*n and int(r['cow_checks'])==21*n
                assert int(r['end_ns'])-int(r['begin_ns'])==int(r['duration_ns'])>0 and int(r['loop_end_ns'])>int(r['loop_begin_ns'])
                selected=[w for w in ws if w['case']==r['case']];assert sorted(int(w['worker'])for w in selected)==list(range(n))
                assert len({w['pid']for w in selected})==n and int(r['loop_begin_ns'])==min(int(w['begin_ns'])for w in selected)and int(r['loop_end_ns'])==max(int(w['end_ns'])for w in selected)
                row=dict(**key,phase=phase,block=stem,version=version,policy=role,**r);cases.append(row);local_cases.append(row)
            for r in ws:
                c=int(r['case']);assert r['worker']==r['cpu_begin']==r['cpu_end']and r['updates']=='16384'and r['warm_updates']=='4096'and r['data_ok']=='1'and r['final_locked_kb']==r['user_pages_remaining']=='0'
                assert int(r['locked_kb'])==(0 if c>=2 else 4)and r['cow_checks']=='21'and r['access_faults']=='6'
                assert int(r['pid'])>0 and all(int(r[f])>=0 for f in ['base_vmas','allocated_vmas','warm_vmas','timed_vmas','final_vmas'])
                assert int(r['warm_begin_ns'])<int(r['warm_end_ns'])<int(r['begin_ns'])<int(r['end_ns']) and int(r['end_ns'])-int(r['begin_ns'])==int(r['duration_ns'])
                row=dict(**key,phase=phase,block=stem,version=version,policy=role,**r);workers.append(row);local_workers.append(row)
            tests=[r for f in sorted(base.glob(stem+'-exec-access-*.csv.gz'))for r in rows(f)];assert len(tests)==60
            assert all(r['passed']=='1'and r['signal']in ['7','11']for r in tests)
            access.extend(dict(**key,phase=phase,block=stem,**r)for r in tests)
        assert sum(r['phase']=='fixed'for r in local_workers)==20 and sum(r['phase']=='recovery'for r in local_workers)==(0 if s['native']else 10)
        for r in sw:
            if not r['step'].startswith('loaded-switch-'):continue
            lo,hi=int(r['begin_ns']),int(r['end_ns']);w=[x for x in local_workers if x['phase']=='concurrent']
            overlap.append(dict(**key,step=r['step'],from_version=r['from'],to_version=r['to'],begin_ns=lo,end_ns=hi,overlapping_measured_loops=sum(int(x['begin_ns'])<hi and int(x['end_ns'])>lo for x in w),overlapping_worker_warmups=sum(int(x['warm_begin_ns'])<hi and int(x['warm_end_ns'])>lo for x in w)))
        beats=rows(base/'heartbeat.csv.gz');assert beats and all(int(b['gap_ns'])>0 and int(b['lateness_ns'])>=0 for b in beats)
        windows=[r for r in sw if r['step'].startswith('loaded-switch-')]
        bins=defaultdict(list)
        for beat in beats:
            lo=int(beat['actual_ns'])-int(beat['gap_ns']);hi=int(beat['actual_ns'])
            intersect=[r for r in windows if int(r['begin_ns'])<hi and int(r['end_ns'])>lo]
            category='retarget-overlap'if any(r['from']!='0'for r in intersect)else'initial-overlap'if intersect else'other'
            bins['all'].append(beat)
            if not s['native']:bins[category].append(beat)
        for category,bs in sorted(bins.items()):
            gaps=sorted(int(b['gap_ns'])for b in bs);worst=max(bs,key=lambda b:int(b['gap_ns']))
            heartbeats.append(dict(**key,category=category,samples=len(bs),median_gap_ns=median(gaps),p95_gap_ns=gaps[math.ceil(.95*len(gaps))-1],p99_gap_ns=gaps[math.ceil(.99*len(gaps))-1],maximum_gap_ns=gaps[-1],worst_begin_ns=int(worst['actual_ns'])-int(worst['gap_ns']),worst_end_ns=worst['actual_ns']))
        if not s['native']:
            record_refusal(key,base,'faulty-replacement','cold Linux replacement')
            record_refusal(key,base,'invalid','constant-address syscall probe')
            for v,label in [('1','first'),('2','second')]:
                name='is_mergeable_anon_vma-'+label;ex=next(r for r in rows(base/(name+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(name+'.verifier.gz')));assert match
                admissions.append(dict(**key,version=v,policy=policy(group,arm,v),jit_bytes=ex['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
            refused=rows(base/'live-refusal.csv.gz');assert len(refused)==6
            for r in refused:
                v=r['active_version'];attempt=r['attempt'];assert r['admission_rc']=='-13'and r['before_work_rc']==r['after_work_rc']=='0'and r['reported_state']==v and r['entry_matched']=='1'
                record_refusal(key,base,'live-faulty-'+v+'-'+attempt,'active Linux replacement',v,attempt,r['admission_rc'])
                refusals.append(dict(**key,policy=policy(group,arm,v),**r))
                ws=[x for x in local_cases if x['block']=='live-after-'+v+'-'+attempt];assert len(ws)==4
                lo=min(int(x['begin_ns'])for x in ws);hi=max(int(x['end_ns'])for x in ws)
                assert not [x for x in sw if x['operation']in ['1','4']and x['result']=='0'and int(x['begin_ns'])<hi and int(x['end_ns'])>=lo]
                next_begin=min(int(x['begin_ns'])for x in sw if x['operation']in ['1','4']and x['result']=='0'and int(x['begin_ns'])>hi)
                order.append(dict(**key,active_version=v,attempt=attempt,work_begin_ns=lo,work_end_ns=hi,next_publication_begin_ns=next_begin,intervening_publications=0))
        ms=rows(base/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(ms),recursion_misses=sum(int(r['recursion_misses'])for r in ms)))
        aggregate={}
        for r in rows(base/'spans.csv.gz'):
            if r['sample']in ['0','']:
                ident=r['version'],r['cpu'];aggregate[ident]=r
                exclusions.append(dict(**key,version=r['version'],policy=policy(group,arm,r['version']),cpu=r['cpu'],**{f:r[f]for f in ['entries','total','omitted','unpaired','migrated','switched','entry_lost']}))
        state_file=base/'state-spans.csv.gz';by_version_cpu=defaultdict(int)
        if state_file.exists()and not group.startswith('initial-observed/'):
            buckets=defaultdict(list)
            for r in rows(state_file):buckets[r['version'],r['relation'],r['merge_next'],r['returned_true'],r['cpu']].append(r)
            for (version,case_id,direction,result,cpu),rs in sorted(buckets.items()):
                assert sorted(int(r['sample'])for r in rs)==list(range(len(rs)))
                values=[int(r['ns'])for r in rs];calls=int(rs[0]['total']);excess=int(rs[0]['omitted']);assert len(rs)==min(calls,2048)and excess==max(0,calls-2048)
                assert all(r['total']==str(calls)and r['omitted']==str(excess)for r in rs)
                role=policy(group,arm,version)
                spans.append(dict(**key,version=version,policy=role,case=case_id,input_regime='other-readable-input'if case_id=='4'else'shared-populated,single-mm-user,low-map-count',workers=''if case_id=='4'else 4 if int(case_id)%2 else 1,merge_next=direction,returned_true=result,cpu=cpu,calls=calls,samples=len(values),reservoir_over_capacity=excess,minimum_ns=min(values),median_ns=median(values),p95_ns=percentile(values,.95),p99_ns=percentile(values,.99),sampled_maximum_ns=max(values)))
                by_version_cpu[version,cpu]+=calls
            assert all(int(r['total'])==by_version_cpu[ident]for ident,r in aggregate.items())
        assert bool(aggregate)==arm.endswith('-observed')
    assert len(complete)==8 and len(images)==1 and all(len(v)==1 for v in outputs.values())
    initial_guests=sum(r['group'].startswith('initial-observed/')for r in complete)
    assert len(complete)==8 and initial_guests==0
    ratios=[]
    for group,c in sorted({(r['group'],r['case'])for r in cases if r['phase']=='fixed'}):
        rs=[r for r in cases if r['group']==group and r['case']==c and r['phase']=='fixed'];cost={role:[float(r['aggregate_ns_per_update'])for r in rs if r['policy']==role]for role in ['native','original','revised']}
        assert [len(cost[role])for role in cost]==[2,1,1]
        ratios.append(dict(group=group,case=c,mode=rs[0]['mode'],workers=rs[0]['workers'],native_ns_per_update=median(cost['native']),original_ns_per_update=cost['original'][0],revised_ns_per_update=cost['revised'][0],revised_over_original=cost['revised'][0]/cost['original'][0]))
    comparisons=[]
    for r in spans:
        if r['policy']!='original'or r['case']=='4':continue
        native=next((b for b in spans if b['group']==r['group']and b['policy']=='native'and all(b[f]==r[f]for f in ['case','merge_next','returned_true','cpu'])),None)
        if native:comparisons.append(dict(group=r['group'],case=r['case'],workers=r['workers'],merge_next=r['merge_next'],returned_true=r['returned_true'],cpu=r['cpu'],native_calls=native['calls'],compiled_calls=r['calls'],native_samples=native['samples'],compiled_samples=r['samples'],native_median_ns=native['median_ns'],compiled_median_ns=r['median_ns'],median_difference_ns=r['median_ns']-native['median_ns'],native_p99_ns=native['p99_ns'],compiled_p99_ns=r['p99_ns'],native_sampled_maximum_ns=native['sampled_maximum_ns'],compiled_sampled_maximum_ns=r['sampled_maximum_ns']))
    disturbance=[]
    for r in jobs:
        if not r['group'].startswith('observed/'):continue
        plain=[b for b in jobs if b['group']=='ordinary/'+r['group'].split('/')[1]and b['policy']==r['policy']and b['workload']==r['workload']]
        if r['policy']=='native':
            if r['sequence']!='0':continue
            observed=[b for b in jobs if b['group']==r['group']and b['policy']=='native'and b['workload']==r['workload']]
        else:observed=[r]
        assert plain
        baseline=median([int(b['duration_ns'])for b in plain]);value=median([int(b['duration_ns'])for b in observed])
        disturbance.append(dict(repetition=r['group'].split('/')[1],policy=r['policy'],workload=r['workload'],plain_samples=len(plain),observed_samples=len(observed),plain_ns=baseline,observed_ns=value,observed_over_plain=value/baseline))
    case_disturbance=[]
    for r in ratios:
        if not r['group'].startswith('observed/'):continue
        plain=next(b for b in ratios if b['group']=='ordinary/'+r['group'].split('/')[1]and b['case']==r['case'])
        for role in ['native','original','revised']:
            col=role+'_ns_per_update';case_disturbance.append(dict(repetition=r['group'].split('/')[1],case=r['case'],mode=r['mode'],workers=r['workers'],policy=role,plain_ns_per_update=plain[col],observed_ns_per_update=r[col],observed_over_plain=r[col]/plain[col]))
    repeated=defaultdict(int)
    for r in checks:repeated[tuple(r.items())]+=1
    checks=[dict(identity,observations=n)for identity,n in repeated.items()]
    job_ratios=[]
    for group,name in sorted({(r['group'],r['workload'])for r in jobs}):
        rs=[r for r in jobs if r['group']==group and r['workload']==name];native=[int(r['duration_ns'])for r in rs if r['policy']=='native']
        for role in ['original','revised']:
            ds=[int(r['duration_ns'])for r in rs if r['policy']==role];job_ratios.append(dict(group=group,workload=name,policy=role,native_samples=len(native),compiled_samples=len(ds),native_median_ns=median(native),compiled_ns=median(ds),compiled_over_native=median(ds)/median(native)))
    attempts=[dict(attempt='current-image',guests=4,workload_pass=1,per_call_claim=1,argument='low 8-bit C Boolean',result='low 8-bit C Boolean',reason='already corrected observer reused; no new width repair or initial observer cohort')]
    tables=[('coverage','observer-attempts',attempts),('usefulness','cases',cases),('usefulness','workers',workers),('usefulness','ratios',ratios),('coverage','observer-misses',misses),('coverage','calls',exclusions),('overhead','spans',spans),('overhead','comparisons',comparisons),('overhead','observer-cost',disturbance),('overhead','case-observer-cost',case_disturbance),('overhead','workloads',jobs),('overhead','job-ratios',job_ratios),('switching','requests',requests),('switching','loads',loads),('switching','overlap',overlap),('switching','refusal-work-order',order),('switching','heartbeat',heartbeats),('safety','completions',complete),('safety','checks',checks),('safety','admissions',admissions),('safety','access',access),('safety','refusals',refusals)]
    tables.append(('safety','refusal-diagnostics',refusal_diagnostics))
    for cat,suffix,data in tables:write(HERE/cat/('catalog-call-'+suffix+'.csv'),data)
    primary_cases=[r for r in cases if not r['group'].startswith('initial-observed/')]
    primary_overlap=[r for r in overlap if not r['group'].startswith('initial-observed/')]
    print(json.dumps(dict(image_sha256=next(iter(images)),guests=len(complete),primary_guests=8,initial_observer_guests=initial_guests,jobs=len(jobs),primary_jobs=sum(not r['group'].startswith('initial-observed/')for r in jobs),primary_measured_updates=sum(int(r['updates'])for r in primary_cases),primary_warm_updates=sum(int(r['warm_updates'])for r in primary_cases),primary_loaded_requests=len(primary_overlap),primary_measured_overlaps=sum(r['overlapping_measured_loops']>0 for r in primary_overlap),primary_active_refusals=sum(not r['group'].startswith('initial-observed/')for r in refusals),case_loops=len(cases),workers=len(workers),warm_updates=sum(int(r['warm_updates'])for r in cases),measured_updates=sum(int(r['updates'])for r in cases),cow_checks=sum(int(r['cow_checks'])for r in cases),access_faults=len(access),allocations_freed=sum(int(r['allocations_freed'])for r in cases),entry_checks=sum(r['entry_checks']for r in complete),recovery_updates=sum(int(r['updates'])for r in cases if r['phase']=='recovery'),after_refusal_updates=sum(int(r['updates'])for r in cases if r['phase']=='after-refusal'),active_refusals=len(refusals),ratios=ratios,comparisons=comparisons,overlapping_measured_requests=sum(r['overlapping_measured_loops']>0 for r in overlap),overlapping_warmup_requests=sum(r['overlapping_worker_warmups']>0 for r in overlap),loaded_requests=len(overlap),observer_misses=misses,heartbeat=heartbeats,span_samples=sum(r['samples']for r in spans),paired_spans=sum(r['calls']for r in spans),unexpected_input_calls=sum(r['calls']for r in spans if r['case']=='4'),excluded_context_switches=sum(int(r['switched'])for r in exclusions if not r['group'].startswith('initial-observed/'))),indent=2))


if __name__=='__main__':main()
