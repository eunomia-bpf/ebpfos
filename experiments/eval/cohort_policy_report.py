#!/usr/bin/env python3
"""Report the full-C memory proposal inside the existing 339-entry cohort."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re
from budget_report import rows,text,write,median
HERE=Path(__file__).resolve().parent


def policy(group,arm,version):
    if arm.startswith('native'):return 'native'
    if arm.startswith('identical'):return 'original-first'if str(version)=='1'else'original-second'
    return ('revised'if str(version)=='1'else'original')if group=='ordinary/repeat-01'else('original'if str(version)=='1'else'revised')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    complete=[];checks=[];cases=[];workers=[];access=[];admissions=[];jobs=[];requests=[];loads=[];overlap=[];decisions=[];hits=[];totals=[];misses=[];attachments=[];refusals=[];order=[];heartbeats=[]
    images=set();outputs=defaultdict(set);cohort_admissions=[];refusal_diagnostics=[];entry_summary=defaultdict(int)
    def refusal(key,base,stem,kind):
        log=text(base/(stem+'.verifier.gz'));diagnostic="R1 invalid mem access 'scalar'"
        assert diagnostic in log
        processed=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert processed
        pc=re.findall(r'^(\d+): ',log.split(diagnostic,1)[0],re.M)[-1]
        refusal_diagnostics.append(dict(**key,kind=kind,source=stem,processed_instructions=processed[1],instruction_limit=processed[2],fault_instruction=pc,diagnostic=diagnostic))
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm;group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        cmd=json.loads(text(command));images.add(cmd['image_sha256']);assert '-enable-kvm'in cmd['argv']
        s=json.loads(text(base/'summary.json.gz'));assert int(text(base/'controller.rc.gz'))==s['errors']==0 and s['functions']==339 and bool(s['native'])==arm.startswith('native')
        assert [text(base/('clock-'+part+'.gz')).strip()for part in ['before','after']]==['tsc','tsc']
        patches=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in patches)
        for r in patches:entry_summary[r['function'],r['module'],r['version']]+=1
        complete.append(dict(**key,functions=339,installed=339 if not s['native'] else 0,errors=0,entry_checks=len(patches)))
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
            tests=[r for f in base.glob(stem+'-exec-access-*.csv.gz')for r in rows(f)];assert len(tests)==60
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
            assert "invalid mem access 'scalar'"in text(base/'faulty-replacement.verifier.gz')
            refusal(key,base,'faulty-replacement','cold real replacement')
            refusal(key,base,'invalid','bare scalar probe')
            for loaded in rows(base/'loads.csv.gz'):
                assert loaded['rc']=='0'
                function=loaded['function'];suffix='first'if loaded['version']=='1'else'second';stem=function+'-'+suffix
                match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(stem+'.verifier.gz')));assert match
                export=next(r for r in rows(base/(stem+'.exports.csv.gz'))if r['function']==function)
                cohort_admissions.append(dict(**key,function=function,version=loaded['version'],load_rc=loaded['rc'],jit_bytes=export['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2],program_log_level=1))

            for v,label in [('1','first'),('2','second')]:
                name='is_mergeable_anon_vma-'+label;ex=next(r for r in rows(base/(name+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(name+'.verifier.gz')));assert match
                admissions.append(dict(**key,version=v,policy=policy(group,arm,v),jit_bytes=ex['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
            refused=rows(base/'live-refusal.csv.gz');assert len(refused)==6
            for r in refused:
                v=r['active_version'];attempt=r['attempt'];assert r['admission_rc']=='-13'and r['before_work_rc']==r['after_work_rc']=='0'and r['reported_state']==v and r['entry_matched']=='1'
                assert "invalid mem access 'scalar'"in text(base/('live-faulty-'+v+'-'+attempt+'.verifier.gz'))
                refusal(key,base,'live-faulty-'+v+'-'+attempt,'active real replacement')
                if arm.endswith('-counted'):assert r['counter_rc']=='0'and int(r['after_window_calls'])>0
                refusals.append(dict(**key,policy=policy(group,arm,v),**r))
                ws=[x for x in local_cases if x['block']=='live-after-'+v+'-'+attempt];assert len(ws)==4
                lo=min(int(x['begin_ns'])for x in ws);hi=max(int(x['end_ns'])for x in ws)
                assert not [x for x in sw if x['operation']in ['1','4']and x['result']=='0'and int(x['begin_ns'])<hi and int(x['end_ns'])>=lo]
                next_begin=min(int(x['begin_ns'])for x in sw if x['operation']in ['1','4']and x['result']=='0'and int(x['begin_ns'])>hi)
                order.append(dict(**key,active_version=v,attempt=attempt,work_begin_ns=lo,work_end_ns=hi,next_publication_begin_ns=next_begin,intervening_publications=0))
        at=rows(base/'count-attachments.csv.gz');assert all(r['rc']=='0'for r in at);attachments.extend(dict(**key,**r)for r in at)
        ms=rows(base/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(ms),recursion_misses=sum(int(r['recursion_misses'])for r in ms)))
        if arm.endswith('-counted'):
            hs=rows(base/'hits.csv.gz');ds=rows(base/'decisions.csv.gz');entry=sum(int(r['entries'])for r in hs);exits=sum(int(r['entries'])for r in ds);error=sum(int(r['entries'])for r in ds if r['key']=='512');assert entry==exits and not error
            totals.append(dict(**key,entries=entry,exits=exits,decode_errors=error));hits.extend(dict(**key,**r)for r in hs if int(r['entries']))
            for r in ds:
                count=int(r['entries'])
                if not count:continue
                value=int(r['key']);encoding=value%8;value//=8;c=value%8;value//=8;slot=value%2;phase=value//2;v=0 if s['native']else slot+1
                decisions.append(dict(**key,version=v,policy=policy(group,arm,v),phase=phase,case=c,cpu=r['cpu'],high_map_count=encoding//4,multiple_mm_users=(encoding%4)//2,returned_true=encoding%2,calls=count))
    assert len(complete)==8 and len(images)==1 and all(len(v)==1 for v in outputs.values())
    ratios=[]
    for group,c in sorted({(r['group'],r['case'])for r in cases if r['group'].startswith('ordinary')and r['phase']=='fixed'}):
        rs=[r for r in cases if r['group']==group and r['case']==c and r['phase']=='fixed'];cost={role:[float(r['aggregate_ns_per_update'])for r in rs if r['policy']==role]for role in ['native','original','revised','original-first','original-second']}
        assert [len(cost[role])for role in cost]==[2,1,1,1,1]
        ratios.append(dict(group=group,case=c,mode=rs[0]['mode'],workers=rs[0]['workers'],native_ns_per_update=median(cost['native']),original_ns_per_update=cost['original'][0],revised_ns_per_update=cost['revised'][0],revised_over_original=cost['revised'][0]/cost['original'][0],identical_first_ns_per_update=cost['original-first'][0],identical_second_ns_per_update=cost['original-second'][0],identical_second_over_first=cost['original-second'][0]/cost['original-first'][0]))
    coverage=[]
    for c in range(4):
        item=dict(case=c,mode='default-locked'if c<2 else'explicit-unlock',workers=1 if c%2==0 else 4)
        for role in ['native','original','revised']:
            rs=[r for r in decisions if r['case']==c and r['phase']==2 and r['policy']==role]
            item[role+'_calls']=sum(r['calls']for r in rs);item[role+'_false_returns']=sum(r['calls']for r in rs if not r['returned_true']);item[role+'_multi_user_calls']=sum(r['calls']for r in rs if r['multiple_mm_users']);item[role+'_high_map_calls']=sum(r['calls']for r in rs if r['high_map_count']);item[role+'_cpus']='|'.join(map(str,sorted({int(r['cpu'])for r in rs})))
        coverage.append(item)
    repeated=defaultdict(int)
    for r in checks:repeated[tuple(r.items())]+=1
    checks=[dict(identity,observations=n)for identity,n in repeated.items()]
    job_ratios=[]
    for group,name in sorted({(r['group'],r['workload'])for r in jobs if r['group'].startswith('ordinary')}):
        rs=[r for r in jobs if r['group']==group and r['workload']==name];native=[int(r['duration_ns'])for r in rs if r['policy']=='native']
        for role in ['original','revised','original-first','original-second']:
            ds=[int(r['duration_ns'])for r in rs if r['policy']==role];job_ratios.append(dict(group=group,workload=name,policy=role,native_samples=len(native),compiled_samples=len(ds),native_median_ns=median(native),compiled_ns=median(ds),compiled_over_native=median(ds)/median(native)))
    tables=[('usefulness','cases',cases),('usefulness','workers',workers),('usefulness','ratios',ratios),('coverage','cases',coverage),('coverage','decisions',decisions),('coverage','hits',hits),('coverage','totals',totals),('coverage','attachments',attachments),('coverage','misses',misses),('overhead','workloads',jobs),('overhead','job-ratios',job_ratios),('switching','requests',requests),('switching','loads',loads),('switching','overlap',overlap),('switching','refusal-work-order',order),('switching','heartbeat',heartbeats),('safety','completions',complete),('safety','checks',checks),('safety','admissions',admissions),('safety','access',access),('safety','refusals',refusals)]
    tables += [('safety','cohort-admissions',cohort_admissions),('safety','refusal-diagnostics',refusal_diagnostics)]
    tables += [('coverage','version-inputs',rows(a.raw/'version-inputs.csv.gz')),('usefulness','relocation',rows(a.raw/'relocation.csv.gz')),('safety','entry-summary',[dict(function=k[0],module=k[1],version=k[2],matched_observations=n)for k,n in sorted(entry_summary.items())])]
    for cat,suffix,data in tables:write(HERE/cat/('cohort-policy-'+suffix+'.csv'),data)
    print(json.dumps(dict(image_sha256=next(iter(images)),guests=len(complete),jobs=len(jobs),installed_functions=339,cohort_admissions=len(cohort_admissions),cold_faulty_refusals=sum(r['kind']=='cold real replacement'for r in refusal_diagnostics),case_loops=len(cases),workers=len(workers),warm_updates=sum(int(r['warm_updates'])for r in cases),measured_updates=sum(int(r['updates'])for r in cases),cow_checks=sum(int(r['cow_checks'])for r in cases),access_faults=len(access),allocations_freed=sum(int(r['allocations_freed'])for r in cases),entry_checks=sum(r['entry_checks']for r in complete),recovery_updates=sum(int(r['updates'])for r in cases if r['phase']=='recovery'),after_refusal_updates=sum(int(r['updates'])for r in cases if r['phase']=='after-refusal'),active_refusals=len(refusals),coverage=coverage,ratios=ratios,overlapping_measured_requests=sum(r['overlapping_measured_loops']>0 for r in overlap),overlapping_warmup_requests=sum(r['overlapping_worker_warmups']>0 for r in overlap),loaded_requests=len(overlap),counter_totals=totals,observer_misses=misses,heartbeat=heartbeats),indent=2))


if __name__=='__main__':main()
