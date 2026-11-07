#!/usr/bin/env python3
"""Current-image ordinary-memory lifetimes, costs, refusals and live source-policy benefit."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows,text,write,median,percentile
HERE=Path(__file__).resolve().parent


def role(group,arm,version):
    if arm.startswith('native')or str(version)=='0':return 'native'
    if arm.startswith('identical'):return 'original-first'if str(version)=='1'else'original-second'
    return ('revised'if str(version)=='1'else'original')if group.endswith('repeat-01')else('original'if str(version)=='1'else'revised')


def intersects(lo,hi,r):return int(r['begin_ns'])<hi and int(r['end_ns'])>lo


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    complete=[];checks=[];workers=[];requests=[];request_summary=[];jobs=[];admissions=[];access=[];refusals=[];survivors=[];restored=[];decisions=[];hits=[];totals=[];misses=[];latencies=[];samples=[];cow_summary=[];windows=[]
    images=set();outputs=defaultdict(set)
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        if 'diagnostic' in command.relative_to(a.raw).parts:continue
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm;group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        cmd=json.loads(text(command));images.add(cmd['argv'][cmd['argv'].index('-kernel')+1]);assert '-enable-kvm'in cmd['argv']
        s=json.loads(text(base/'summary.json.gz'));assert int(text(base/'controller.rc.gz'))==s['errors']==0 and s['workers']==4 and bool(s['native'])==arm.startswith('native')and bool(s['counted'])==arm.endswith('-counted')
        assert [text(base/('clock-'+part+'.gz')).strip()for part in ['before','after']]==['tsc','tsc']
        patches=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1'and None not in r for r in patches)
        complete.append(dict(**key,native=s['native'],counted=s['counted'],workers=4,updates=s['updates'],warm_updates=16384,cow_checks=s['cow_checks'],entry_checks=len(patches),errors=0))
        for r in rows(base/'checks.csv.gz'):
            assert r['passed']=='1',(base,r)
            checks.append(dict(**key,**r))
        states=rows(base/'worker-states.csv.gz');assert len(states)==12
        local={};all_blocks=[]
        for worker in range(4):
            rs=[r for r in states if int(r['worker'])==worker];assert [r['phase']for r in rs]==['1','2','3']
            ready,start,done=rs;assert len({r['pid']for r in rs})==len({r['arena']for r in rs})==1
            assert all(r['data_ok']=='1'for r in rs)and ready['cow_checks']=='4'and ready['updates']==start['updates']=='0'
            assert int(ready['end_ns'])<int(start['begin_ns'])==int(done['begin_ns'])<int(done['end_ns'])
            assert start['cpu_begin']==done['cpu_begin']==done['cpu_end']==str(worker)
            assert ready['locked_kb']==('4'if group=='locked'else'0')and done['locked_kb']==done['remaining']=='0'
            assert int(done['updates'])>0 and int(done['updates'])%64==0 and int(done['cow_checks'])==5+int(done['updates'])//1024
            local[worker]=(start,done);workers.extend(dict(**key,**r)for r in rs)
            bs=rows(base/('stream-'+str(worker)+'-blocks.csv.gz'));assert len(bs)*64==int(done['updates'])
            for i,r in enumerate(bs):
                assert int(r['first_update'])==i*64+1 and int(r['last_update'])==(i+1)*64 and r['updates']=='64'
                lo,hi=int(r['begin_ns']),int(r['end_ns']);assert int(start['begin_ns'])<=lo<hi<=int(done['end_ns'])
                assert lo<=int(r['maximum_begin_ns'])<int(r['maximum_end_ns'])<=hi and int(r['maximum_end_ns'])-int(r['maximum_begin_ns'])==int(r['maximum_pair_ns'])
                assert int(r['sample_end_ns'])==hi and lo<=int(r['sample_begin_ns'])<hi and hi-int(r['sample_begin_ns'])==int(r['sample_ns'])
                assert int(r['sample_ns'])<=int(r['maximum_pair_ns'])<=int(r['total_pair_ns'])<=hi-lo
                all_blocks.append(dict(worker=worker,**r))
            copies=rows(base/('stream-'+str(worker)+'-cow.csv.gz'));assert len(copies)==int(done['updates'])//1024
            for i,r in enumerate(copies):assert int(r['after_update'])==(i+1)*1024 and r['data_ok']=='1'and int(r['end_ns'])>int(r['begin_ns'])
            durations=[int(r['end_ns'])-int(r['begin_ns'])for r in copies]
            cow_summary.append(dict(**key,worker=worker,snapshots=len(copies),median_ns=median(durations),p99_ns=percentile(durations,.99),maximum_ns=max(durations)if durations else''))
            probes=rows(base/('stream-'+str(worker)+'-access.csv.gz'));assert len(probes)==6 and all(r['passed']=='1'and r['signal']in ['7','11']for r in probes)
            access.extend(dict(**key,worker=worker,**r)for r in probes)
            worst=max(bs,key=lambda r:int(r['maximum_pair_ns']))
            latencies.append(dict(**key,worker=worker,updates=done['updates'],blocks=len(bs),pair_ns_sum=sum(int(r['total_pair_ns'])for r in bs),stream_begin_ns=start['begin_ns'],stream_end_ns=done['end_ns'],full_stream_maximum_pair_ns=worst['maximum_pair_ns'],worst_begin_ns=worst['maximum_begin_ns'],worst_end_ns=worst['maximum_end_ns']))
        assert sum(int(local[w][1]['updates'])for w in local)==s['updates']and sum(int(local[w][1]['cow_checks'])for w in local)==s['cow_checks']
        changes=rows(base/'requests.csv.gz');trials=[r for r in changes if r['kind']in ['retarget','unchanged']];assert len(trials)==32
        assert [int(r['trial'])for r in trials]==list(range(32))and sum(r['kind']=='retarget'for r in trials)==16
        for r in changes:
            lo,hi=int(r['begin_ns']),int(r['end_ns']);assert hi-lo==int(r['duration_ns'])
            alive=sum(int(start['begin_ns'])<=lo and hi<=int(done['end_ns'])for start,done in local.values())
            if r['kind']in ['retarget','unchanged','stale','restore-native']:assert alive==4,(base,r)
            if r['kind']=='stale':assert r['result']==str(-116)
            elif r['result']!='0':raise AssertionError((base,r))
            bs=[b for b in all_blocks if intersects(lo,hi,b)]
            retained={}
            for b in bs:
                for left,right,value in [('maximum_begin_ns','maximum_end_ns','maximum_pair_ns'),('sample_begin_ns','sample_end_ns','sample_ns')]:
                    if int(b[left])<hi and int(b[right])>lo:retained[b['worker'],b[left],b[right]]=int(b[value])
            requests.append(dict(**key,actual_binding_request=int(not s['native']),policy=role(group,arm,r['to']),**r,live_workers=alive,overlapping_update_blocks=len(bs),worker_cpus_with_overlapping_blocks='|'.join(map(str,sorted({b['worker']for b in bs}))),maximum_retained_intersecting_pair_ns=max(retained.values())if retained else'',retained_intersecting_records=len(retained)))
        for kind in ['retarget','unchanged','restore-native']:
            rs=[r for r in changes if r['kind']==kind];ds=[int(r['duration_ns'])for r in rs]
            request_summary.append(dict(**key,kind=kind,actual_binding_request=int(not s['native']),requests=len(rs),median_ns=median(ds),p99_ns=percentile(ds,.99),maximum_ns=max(ds)))
        admission_windows=rows(base/'refusals.csv.gz')
        restoration=next(r for r in changes if r['kind']=='restore-native')
        for worker in range(4):
            bs=[b for b in all_blocks if b['worker']==worker];bins=defaultdict(list)
            for b in bs:
                lo,hi=int(b['sample_begin_ns']),int(b['sample_end_ns']);kinds={r['kind']for r in changes if intersects(lo,hi,r)}
                if any(intersects(lo,hi,r)for r in admission_windows):kinds.add('faulty-admission')
                category=next(iter(kinds))if len(kinds)==1 else'multiple-events'if kinds else'restored-native'if lo>=int(restoration['end_ns'])else'outside-stream-events'
                bins[category].append(int(b['sample_ns']))
            for category,values in sorted(bins.items()):samples.append(dict(**key,worker=worker,category=category,samples=len(values),median_ns=median(values),p95_ns=percentile(values,.95),p99_ns=percentile(values,.99),maximum_ns=max(values)))
        refused=rows(base/'refusals.csv.gz');assert len(refused)==(0 if s['native']else 2)
        for r in refused:
            trial=int(r['trial']);v=r['active_version'];assert r['admission_rc']=='-13'and r['entry_matched']=='1'and r['reported_state']==v
            fault_log=text(base/('faulty-'+str(trial)+'.verifier.gz'))
            assert "R1 invalid mem access 'scalar'"in fault_log
            processed=re.search(r'processed (\d+) insns \(limit (\d+)\)',fault_log);assert processed
            fault_pc=re.findall(r'^(\d+): ',fault_log.split("R1 invalid mem access 'scalar'",1)[0],re.M)[-1]
            assert processed[1]=='9'and fault_pc=='10'
            lo,hi=int(r['work_begin_ns']),int(r['work_end_ns']);assert int(r['begin_ns'])<int(r['end_ns'])<=lo<hi
            next_publication=min(int(c['begin_ns'])for c in trials if c['kind']=='retarget'and int(c['begin_ns'])>hi)
            assert not [c for c in trials if c['kind']=='retarget'and intersects(lo,hi,c)]
            if s['counted']:
                active=int(r['active_calls_after'])-int(r['active_calls_before']);inactive=int(r['inactive_calls_after'])-int(r['inactive_calls_before'])
                assert active>0 if group!='locked'else active==0
                assert inactive==0
            refusals.append(dict(**key,policy=role(group,arm,v),next_publication_begin_ns=next_publication,processed_instructions=processed[1],instruction_limit=processed[2],fault_instruction=fault_pc,**r))
            for worker in range(4):
                bs=[b for b in all_blocks if b['worker']==worker and lo<=int(b['begin_ns'])and int(b['end_ns'])<=hi]
                survivors.append(dict(**key,trial=trial,worker=worker,active_version=v,work_begin_ns=lo,work_end_ns=hi,next_publication_begin_ns=next_publication,complete_update_blocks=len(bs),completed_updates_lower_bound=64*len(bs)))
        restoration=next(r for r in changes if r['kind']=='restore-native');after=int(restoration['end_ns'])
        for worker,(start,done)in local.items():
            bs=[b for b in all_blocks if b['worker']==worker and int(b['begin_ns'])>=after]
            restored.append(dict(**key,worker=worker,pid=done['pid'],arena=done['arena'],restore_end_ns=after,stream_end_ns=done['end_ns'],completed_updates_lower_bound=64*len(bs),remaining=done['remaining'],data_ok=done['data_ok']))
        for i,r in enumerate(trials):
            lo=int(r['end_ns']);hi=int(trials[i+1]['begin_ns'])if i+1<len(trials)else int(next(c for c in changes if c['kind']in ['stale','restore-native'])['begin_ns'])
            bs=[b for b in all_blocks if lo<=int(b['begin_ns'])and int(b['end_ns'])<=hi];count=64*len(bs);upper=64*sum(intersects(lo,hi,b)for b in all_blocks)
            windows.append(dict(**key,trial=r['trial'],version=r['state'],policy=role(group,arm,r['state']),after_kind=r['kind'],begin_ns=lo,end_ns=hi,duration_ns=hi-lo,contains_admission=int(i in [4,6]and not s['native']),exclude_from_comparison=int(i in [4,6]),complete_blocks=len(bs),completed_updates_lower_bound=count,completed_updates_upper_bound=upper,updates_per_second_lower_bound=count*1e9/(hi-lo),updates_per_second_upper_bound=upper*1e9/(hi-lo)))
        js=rows(base/'workloads.csv.gz');assert len(js)==8
        for r in js:
            assert r['rc']=='0';jobs.append(dict(**key,policy=role(group,arm,r['version']),**r));outputs[r['workload']].add(text(base/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
        if not s['native']:
            for version in ['1','2']:
                name='body-'+version;ex=next(r for r in rows(base/(name+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(name+'.verifier.gz')));assert match
                admissions.append(dict(**key,version=version,policy=role(group,arm,version),jit_bytes=ex['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
        ms=rows(base/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(ms),recursion_misses=sum(int(r['recursion_misses'])for r in ms)))
        if s['counted']:
            hs=rows(base/'hits.csv.gz');ds=rows(base/'decisions.csv.gz');entry=sum(int(r['entries'])for r in hs);exits=sum(int(r['entries'])for r in ds);errors=sum(int(r['entries'])for r in ds if r['key']=='512');assert entry==exits and not errors
            totals.append(dict(**key,entries=entry,exits=exits,decode_errors=errors));hits.extend(dict(**key,**r)for r in hs if int(r['entries']))
            for r in ds:
                if not int(r['entries']):continue
                value=int(r['key']);encoding=value%8;value//=8;case=value%8;value//=8;slot=value%2;phase=value//2;version=0 if s['native']else slot+1
                decisions.append(dict(**key,version=version,policy=role(group,arm,version),phase=phase,case=case,cpu=r['cpu'],high_map_count=encoding//4,multiple_mm_users=encoding%4//2,returned_true=encoding%2,calls=r['entries']))
    assert len(complete)==9 and len(images)==1 and all(len(v)==1 for v in outputs.values())
    repeated=defaultdict(int)
    for r in checks:repeated[tuple(r.items())]+=1
    checks=[dict(identity,observations=n)for identity,n in repeated.items()]
    resident=[]
    for group,arm,policy in sorted({(r['group'],r['arm'],r['policy'])for r in windows}):
        rs=[r for r in windows if(r['group'],r['arm'],r['policy'])==(group,arm,policy)and not r['exclude_from_comparison']];duration=sum(r['duration_ns']for r in rs);count=sum(r['completed_updates_lower_bound']for r in rs);upper=sum(r['completed_updates_upper_bound']for r in rs)
        resident.append(dict(group=group,arm=arm,policy=policy,windows=len(rs),duration_ns=duration,completed_updates_lower_bound=count,completed_updates_upper_bound=upper,updates_per_second_lower_bound=count*1e9/duration,updates_per_second_upper_bound=upper*1e9/duration,median_window_updates_per_second_lower_bound=median([r['updates_per_second_lower_bound']for r in rs])))
    ratios=[]
    for group in sorted({r['group']for r in resident if r['group'].startswith('ordinary')}):
        rs=[r for r in resident if r['group']==group];by_role={r['policy']:r for r in rs}
        ratios.append(dict(group=group,native_updates_per_second_lower_bound=by_role['native']['updates_per_second_lower_bound'],original_updates_per_second_lower_bound=by_role['original']['updates_per_second_lower_bound'],revised_updates_per_second_lower_bound=by_role['revised']['updates_per_second_lower_bound'],revised_over_original_throughput_lower_bounds=by_role['revised']['updates_per_second_lower_bound']/by_role['original']['updates_per_second_lower_bound'],identical_second_over_first_throughput_lower_bounds=by_role['original-second']['updates_per_second_lower_bound']/by_role['original-first']['updates_per_second_lower_bound'],revised_over_original_rate_ratio_lower_bound=by_role['revised']['updates_per_second_lower_bound']/by_role['original']['updates_per_second_upper_bound'],revised_over_original_rate_ratio_upper_bound=by_role['revised']['updates_per_second_upper_bound']/by_role['original']['updates_per_second_lower_bound'],identical_second_over_first_rate_ratio_lower_bound=by_role['original-second']['updates_per_second_lower_bound']/by_role['original-first']['updates_per_second_upper_bound'],identical_second_over_first_rate_ratio_upper_bound=by_role['original-second']['updates_per_second_upper_bound']/by_role['original-first']['updates_per_second_lower_bound']))
    job_ratios=[]
    for group,name in sorted({(r['group'],r['workload'])for r in jobs if r['group'].startswith('ordinary')}):
        rs=[r for r in jobs if r['group']==group and r['workload']==name];baseline=median([int(r['duration_ns'])for r in rs if r['policy']=='native'])
        for policy in ['original','revised','original-first','original-second']:
            values=[int(r['duration_ns'])for r in rs if r['policy']==policy];assert len(values)==1
            job_ratios.append(dict(group=group,workload=name,policy=policy,native_median_ns=baseline,compiled_ns=values[0],compiled_over_native=values[0]/baseline))
    initial_attempts=[];diagnostic_completions=[]
    for command in sorted((a.raw/'diagnostic').rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm
        group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        diagnostic_command=json.loads(text(command));assert '-enable-kvm'in diagnostic_command['argv'];images.add(diagnostic_command['argv'][command['argv'].index('-kernel')+1])
        summary=json.loads(text(base/'summary.json.gz'));rc=int(text(base/'controller.rc.gz'))
        assert rc==1 and summary['errors']==2
        diagnostic_jobs=rows(base/'workloads.csv.gz');assert len(diagnostic_jobs)==8 and all(r['rc']=='0'for r in diagnostic_jobs)
        diagnostic_checks=rows(base/'checks.csv.gz');failed=[r for r in diagnostic_checks if r['passed']!='1'];assert len(failed)==2 and all(r['check']=='faulty-refused'and r['result']=='-2'for r in failed)
        diagnostic_completions.append(dict(**key,controller_rc=rc,controller_errors=summary['errors'],workers=summary['workers'],updates=summary['updates'],warm_updates=16384,cow_checks=summary['cow_checks'],access_probes=24,fixed_jobs=len(diagnostic_jobs),scope='stale faulty test object; healthy application/switch checks pass; not primary benefit evidence'))
        for r in rows(base/'refusals.csv.gz'):
            log=text(base/('faulty-'+r['trial']+'.verifier.gz'));match=re.search(r'kfunc btf_id (\d+) is not registered as a KOperation',log);assert match and 'processed 0 insns'in log and r['admission_rc']=='-2'
            initial_attempts.append(dict(**key,**r,kfunc_btf_id=match[1],processed_instructions=0,stage='before body; stale image-local operation ID',memory_fault_rejection_credit=0))
    relocation=[]
    for version in ['original','revised','faulty']:
        log=text(a.raw/(version+'-image-link.log.gz')).splitlines();invocation=json.loads(log[0]);result=json.loads(log[1]);assert invocation['rc']==0
        relocation.append(dict(version=version,changed_descriptors=result['changed_descriptors'],changed_geps=result['changed_geps'],instructions=result['instructions'],materialized_instructions=result['materialized_instructions'],C_recompiled_in_this_run=0,body_isa='BPFv4',source='EV13 faulty prepared IR'if version=='faulty'else'EV16 complete C translation unit'))
    write(HERE/'safety/catalog-memory-initial-attempts.csv',initial_attempts)
    write(HERE/'safety/catalog-memory-diagnostic-completions.csv',diagnostic_completions)
    write(HERE/'usefulness/catalog-memory-relocation.csv',relocation)
    preparation=[]
    if initial_attempts:preparation.append(dict(stage='initial compiled test',result='stale faulty-object operation ID',guests_completed=1,scope='two before-body ENOENT refusals; no memory-fault rejection credit; one compiled arm repeated after generic relocation; native retained'))
    preparation.append(dict(stage='complete extraction',result='pass',guests_completed=9,scope='all KVM outputs read after completion'))
    tables=[('coverage','preparation',preparation),('coverage','hits',hits),('coverage','decisions',decisions),('coverage','totals',totals),('coverage','misses',misses),('overhead','workloads',jobs),('overhead','job-ratios',job_ratios),('switching','requests',requests),('switching','request-summary',request_summary),('switching','sample-latency',samples),('switching','worker-latency',latencies),('switching','cow-summary',cow_summary),('safety','completions',complete),('safety','checks',checks),('safety','admissions',admissions),('safety','access',access),('safety','refusals',refusals),('safety','refusal-work',survivors),('safety','restored-work',restored),('usefulness','workers',workers),('usefulness','resident-windows',windows),('usefulness','resident-summary',resident),('usefulness','benefit',ratios)]
    for cat,suffix,data in tables:write(HERE/cat/('catalog-memory-'+suffix+'.csv'),data)
    print(json.dumps(dict(guests=len(complete),diagnostic_guests=len(diagnostic_completions),diagnostic_updates=sum(int(r['updates'])for r in diagnostic_completions),initial_before_body_refusals=len(initial_attempts),jobs=len(jobs),workers=36,updates=sum(int(r['updates'])for r in complete),warm_updates=36*4096,cow_checks=sum(int(r['cow_checks'])for r in complete),access_faults=len(access),entry_checks=sum(r['entry_checks']for r in complete),actual_trial_requests=sum(r['actual_binding_request']for r in requests if r['kind']in ['retarget','unchanged']),trial_requests_in_all_worker_lifetimes=sum(r['live_workers']==4 for r in requests if r['kind']in ['retarget','unchanged']),retained_pair_samples=sum(r['samples']for r in samples),active_refusals=len(refusals),complete_updates_in_post_refusal_windows_lower_bound=sum(r['completed_updates_lower_bound']for r in survivors),same_allocation_native_updates_lower_bound=sum(r['completed_updates_lower_bound']for r in restored),actual_restoration_updates_lower_bound=sum(r['completed_updates_lower_bound']for r in restored if not r['arm'].startswith('native')),counter_totals=totals,benefit=ratios,request_summary=request_summary),indent=2))


if __name__=='__main__':main()
