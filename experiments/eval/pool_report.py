#!/usr/bin/env python3
"""Extract guarded-allocation pool costs, resources and actual predicate returns."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows, text, write, median, percentile
HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    complete=[];checks=[];jobs=[];cases=[];access=[];loads=[];requests=[];overlaps=[];gaps=[];admissions=[]
    hits=[];decisions=[];attachments=[];misses=[];job_calls=[];counter_totals=[]
    images=set();outputs=defaultdict(set);policies={}
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm;group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        cmd=json.loads(text(command));images.add(cmd['image_sha256']);assert '-enable-kvm'in cmd['argv']
        s=json.loads(text(base/'summary.json.gz'));assert int(text(base/'controller.rc.gz'))==s['errors']==0 and s['functions']==1 and bool(s['native'])==arm.startswith('native')
        assert [text(base/('clock-'+part+'.gz')).strip()for part in ['before','after']]==['tsc','tsc']
        patches=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in patches)
        complete.append(dict(**key,functions=1,installed=0 if s['native']else 1,errors=0,entry_checks=len(patches)))
        for r in rows(base/'checks.csv.gz'):
            assert r['passed']=='1',(base,r)
            if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
        loads.extend(dict(**key,**r)for r in rows(base/'loads.csv.gz'))
        changes=rows(base/'switch.csv.gz');requests.extend(dict(**key,**r)for r in changes)
        fixed={};work=rows(base/'workloads.csv.gz');assert len(work)==10
        for r in work:
            assert r['rc']=='0';r=dict(r);source=r['workload'];r['workload']='guarded-pool'if source=='memory-mappings'else source
            jobs.append(dict(**key,**r));outputs[r['workload']].add(text(base/('work-'+r['sequence']+'-'+source+'.log.gz')))
            if source=='memory-mappings':fixed['extra-'+r['sequence']]=r
        local=[]
        for path in sorted(base.glob('*-pool.csv.gz')):
            stem=path.name.removesuffix('-pool.csv.gz')
            if stem.startswith('concurrent-extra-'):phase='concurrent';sequence='';version=''
            elif stem=='recovery-extra':phase='recovery';sequence='';version='0'
            else:phase='fixed';job=fixed[stem];sequence=job['sequence'];version=job['version']
            data=rows(path);assert len(data)==8 and sorted(int(r['case'])for r in data)==list(range(8))
            assert len({r['pid']for r in data})==1
            for r in data:
                c=int(r['case']);n=[1,8,32,64][c%4];mode='default-locked'if c<4 else'explicit-unlock'
                assert r['mode']==mode and int(r['pool_size'])==n and r['updates']=='16384'and r['words_per_update']=='32'
                assert r['cow_checks']=='2'and r['data_ok']=='1'and r['remaining_user_page_vmas']==r['final_locked_kb']=='0'
                assert int(r['locked_kb'])==(n*4 if c<4 else 0)
                assert int(r['end_ns'])-int(r['begin_ns'])==int(r['duration_ns'])>0
                fields=dict(case=c,mode=mode,pool_size=n)
                if c in policies:assert policies[c]==fields
                policies[c]=fields
                row=dict(**key,phase=phase,block=stem,sequence=sequence,version=version,**r);cases.append(row);local.append(row)
            tests=rows(base/(stem+'-access.csv.gz'));assert len(tests)==42
            for r in tests:assert r['passed']=='1'and r['signal']in ['7','11']
            assert {(int(r['case']),int(r['buffer']),int(r['probe']))for r in tests}=={(c,i,probe)for c in range(8)for i in ([0]if c%4==0 else[0,[1,8,32,64][c%4]-1])for probe in range(3)}
            access.extend(dict(**key,phase=phase,block=stem,**r)for r in tests)
        assert len([r for r in local if r['phase']=='fixed'])==16
        assert len([r for r in local if r['phase']=='recovery'])==(0 if s['native']else 8)
        for w in changes:
            if not w['step'].startswith('loaded-switch-'):continue
            overlap=[r for r in local if r['phase']=='concurrent'and int(r['begin_ns'])<int(w['end_ns'])and int(r['end_ns'])>int(w['begin_ns'])]
            overlaps.append(dict(**key,step=w['step'],from_version=w['from'],to_version=w['to'],begin_ns=w['begin_ns'],end_ns=w['end_ns'],overlapping_case_loops=len(overlap)))
        windows=[(int(r['begin_ns']),int(r['end_ns']))for r in changes if r['step'].startswith('loaded-switch-')];groups=defaultdict(list)
        for r in rows(base/'heartbeat.csv.gz'):
            end=int(r['actual_ns']);begin=end-int(r['gap_ns']);overlap=any(begin<hi and end>=lo for lo,hi in windows);groups['overlaps-switch'if overlap else'outside-switch'].append(int(r['gap_ns']))
        for window,values in groups.items():gaps.append(dict(**key,window=window,samples=len(values),median_ns=median(values),p99_ns=percentile(values,.99),maximum_ns=max(values)))
        if not s['native']:
            assert "invalid mem access 'scalar'"in text(base/'invalid.verifier.gz')and "invalid mem access 'scalar'"in text(base/'faulty-replacement.verifier.gz')
            assert "BPF program load failed: -EACCES"in text(base/'controller.log.gz')
            stale=next(r for r in changes if r['step']=='stale-update');assert stale['result']=='-116'and stale['state']=='2'
            for version,suffix in [('1','first'),('2','second')]:
                name='is_mergeable_anon_vma-'+suffix;export=next(r for r in rows(base/(name+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma')
                match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(name+'.verifier.gz')));assert match
                admissions.append(dict(**key,version=version,jit_bytes=export['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
        attached=rows(base/'count-attachments.csv.gz');miss=rows(base/'observer-misses.csv.gz')
        assert all(r['rc']=='0'for r in attached);attachments.extend(dict(**key,**r)for r in attached)
        misses.append(dict(**key,programs=len(miss),recursion_misses=sum(int(r['recursion_misses'])for r in miss)))
        if arm.endswith('-counted'):
            assert len(attached)==(1 if s['native']else 2)
            hs=rows(base/'hits.csv.gz');ds=rows(base/'decisions.csv.gz');total=sum(int(r['entries'])for r in hs)
            assert total==sum(int(r['entries'])for r in ds)
            assert not sum(int(r['entries'])for r in ds if r['key']=='256')
            counter_totals.append(dict(**key,entries=total,decisions=total,decode_errors=0))
            hits.extend(dict(**key,**r)for r in hs if int(r['entries']))
            job_calls.extend(dict(**key,**r)for r in rows(base/'workload-calls.csv.gz'))
            for r in ds:
                count=int(r['entries'])
                if not count:continue
                value=int(r['key']);encoding=value%4;value//=4;c=value%8;value//=8;slot=value%2;phase=value//2
                decisions.append(dict(**key,version=0 if s['native']else slot+1,phase=phase,case=c,mode=policies[c]['mode'],pool_size=policies[c]['pool_size'],map_count_at_least_128=encoding//2,returned_true=encoding%2,cpu=r['cpu'],calls=count))
    assert len(complete)==6 and len(images)==1 and len(policies)==8
    assert all(len(values)==1 for values in outputs.values()),'Native/compiled workload output differs'
    benefit=[];ratios=[]
    for group,c in sorted({(r['group'],int(r['case']))for r in cases if r['group'].startswith('ordinary')and r['phase']=='fixed'}):
        rs=[r for r in cases if r['group']==group and int(r['case'])==c and r['phase']=='fixed'];vs={v:[float(r['ns_per_update'])for r in rs if r['version']==v]for v in ['0','1','2']}
        assert [len(vs[v])for v in ['0','1','2']]==[2,1,1]
        benefit.append(dict(group=group,**policies[c],native_samples=2,original_samples=1,revised_samples=1,native_ns_per_update=median(vs['0']),original_ns_per_update=vs['1'][0],revised_ns_per_update=vs['2'][0],revised_over_original=vs['2'][0]/vs['1'][0]))
        for v in ['1','2']:ratios.append(dict(group=group,**policies[c],version=v,native_samples=2,compiled_samples=1,native_ns_per_update=median(vs['0']),compiled_ns_per_update=vs[v][0],compiled_over_native=vs[v][0]/median(vs['0'])))
    job_ratios=[]
    for group,name in sorted({(r['group'],r['workload'])for r in jobs if r['group'].startswith('ordinary')}):
        rs=[r for r in jobs if r['group']==group and r['workload']==name];native=[int(r['duration_ns'])for r in rs if r['version']=='0']
        for v in ['1','2']:
            ds=[int(r['duration_ns'])for r in rs if r['version']==v];job_ratios.append(dict(group=group,workload=name,version=v,native_samples=len(native),compiled_samples=len(ds),native_median_ns=median(native),compiled_ns=median(ds),compiled_over_native=median(ds)/median(native)))
    coverage=[]
    for c in range(8):
        item=dict(**policies[c])
        for v,label in [(0,'native'),(1,'original'),(2,'revised')]:
            rs=[r for r in decisions if r['case']==c and r['version']==v and r['phase']==2]
            item[label+'_fixed_calls']=sum(r['calls']for r in rs);item[label+'_false_returns']=sum(r['calls']for r in rs if not r['returned_true']);item[label+'_high_map_calls']=sum(r['calls']for r in rs if r['map_count_at_least_128'])
            assert item[label+'_fixed_calls']==(0 if c<4 else (2*16384//policies[c]['pool_size'])*(2 if v==0 else 1))
            assert all(r['returned_true']==(0 if v==2 and c in [4,5]else 1)and r['map_count_at_least_128']==int(c>=6)for r in rs)
        coverage.append(item)
    resources=[{k:r[k]for k in ['group','arm','phase','block','version','case','mode','pool_size','base_vmas','allocated_vmas','warm_vmas','timed_vmas','final_vmas','locked_kb','final_locked_kb','remaining_user_page_vmas']}for r in cases]
    repeated=defaultdict(int)
    for r in checks:repeated[tuple(r.items())]+=1
    checks=[dict(identity,observations=n)for identity,n in repeated.items()]
    tables=[('usefulness','cases',cases),('usefulness','benefit',benefit),('usefulness','resources',resources),('coverage','policies',coverage),('coverage','decisions',decisions),('coverage','hits',hits),('coverage','job-calls',job_calls),('coverage','counter-totals',counter_totals),('coverage','attachments',attachments),('coverage','misses',misses),('overhead','workloads',jobs),('overhead','case-ratios',ratios),('overhead','job-ratios',job_ratios),('switching','requests',requests),('switching','loads',loads),('switching','overlap',overlaps),('switching','heartbeat',gaps),('safety','completions',complete),('safety','checks',checks),('safety','admissions',admissions),('safety','access',access)]
    for category,suffix,data in tables:write(HERE/category/('pool-'+suffix+'.csv'),data)
    print(json.dumps(dict(image_sha256=next(iter(images)),completions=complete,jobs=len(jobs),benchmarks=len(cases)//8,cases=len(cases),updates=sum(int(r['updates'])for r in cases),allocations=sum(int(r['pool_size'])for r in cases),cow_checks=sum(int(r['cow_checks'])for r in cases),access_faults=len(access),entry_checks=sum(r['entry_checks']for r in complete),recovery_updates=sum(int(r['updates'])for r in cases if r['phase']=='recovery'),loaded_requests=len(overlaps),overlapping_requests=sum(r['overlapping_case_loops']>0 for r in overlaps),counter_totals=counter_totals,coverage=coverage,benefit=benefit,job_ratios=job_ratios,observer_misses=misses),indent=2))


if __name__=='__main__':main()
