#!/usr/bin/env python3
"""Report memory-policy scope for separate-process and shared-mm workers."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows,text,write,median
HERE=Path(__file__).resolve().parent


def policy(group,version):
    if str(version)=='0':return 'native'
    return ('revised'if str(version)=='1'else'original')if group=='ordinary/repeat-01'else('original'if str(version)=='1'else'revised')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    complete=[];checks=[];cases=[];workers=[];access=[];admissions=[];jobs=[];requests=[];loads=[];overlap=[];decisions=[];hits=[];totals=[];misses=[];attachments=[]
    images=set();outputs=defaultdict(set)
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm;group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        cmd=json.loads(text(command));images.add(cmd['image_sha256']);assert '-enable-kvm'in cmd['argv']
        s=json.loads(text(base/'summary.json.gz'));assert int(text(base/'controller.rc.gz'))==s['errors']==0 and s['functions']==1 and bool(s['native'])==arm.startswith('native')
        assert [text(base/('clock-'+part+'.gz')).strip()for part in ['before','after']]==['tsc','tsc']
        patches=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in patches)
        complete.append(dict(**key,functions=1,installed=int(not s['native']),errors=0,entry_checks=len(patches)))
        for r in rows(base/'checks.csv.gz'):
            assert r['passed']=='1',(base,r)
            if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
        loads.extend(dict(**key,**r)for r in rows(base/'loads.csv.gz'));sw=rows(base/'switch.csv.gz');requests.extend(dict(**key,**r)for r in sw)
        fixed={};work=rows(base/'workloads.csv.gz');assert len(work)==10
        for r in work:
            assert r['rc']=='0';r=dict(r);source=r['workload'];r['workload']='guarded-concurrency'if source=='memory-mappings'else source
            jobs.append(dict(**key,policy=policy(group,r['version']),**r));outputs[r['workload']].add(text(base/('work-'+r['sequence']+'-'+source+'.log.gz')))
            if source=='memory-mappings':fixed['extra-'+r['sequence']]=r
        local_workers=[]
        for path in sorted(base.glob('*-concurrency-cases.csv.gz')):
            stem=path.name.removesuffix('-concurrency-cases.csv.gz')
            if stem.startswith('concurrent-extra-'):phase='concurrent';version='';role='changing'
            elif stem=='recovery-extra':phase='recovery';version='0';role='native'
            else:phase='fixed';version=fixed[stem]['version'];role=policy(group,version)
            cs=rows(path);ws=rows(base/(stem+'-concurrency.csv.gz'));assert len(cs)==8 and len(ws)==20
            for r in cs:
                c=int(r['case']);n=1 if c%2==0 else 4;thread=(c%4)//2;mode='default-locked'if c<4 else'explicit-unlock';model='threads'if thread else'processes'
                assert r['mode']==mode and r['model']==model and int(r['workers'])==n
                assert int(r['updates'])==16384*n and int(r['allocations_freed'])==n and int(r['access_faults'])==3*n and int(r['cow_children'])==2*(1 if thread else n)and int(r['cow_buffer_checks'])==2*n
                assert int(r['end_ns'])-int(r['begin_ns'])==int(r['duration_ns'])>0 and int(r['loop_end_ns'])>int(r['loop_begin_ns'])
                selected=[w for w in ws if w['case']==r['case']];assert sorted(int(w['worker'])for w in selected)==list(range(n))
                cases.append(dict(**key,phase=phase,block=stem,version=version,policy=role,**r))
            for r in ws:
                c=int(r['case']);n=1 if c%2==0 else 4;thread=(c%4)//2
                assert r['worker']==r['cpu_begin']==r['cpu_end']and r['updates']=='16384'and r['data_ok']=='1'and r['final_locked_kb']==r['user_pages_remaining']=='0'
                assert int(r['locked_kb'])==(0 if c>=4 else (n if thread else 1)*4)
                assert int(r['end_ns'])-int(r['begin_ns'])==int(r['duration_ns'])>0
                row=dict(**key,phase=phase,block=stem,version=version,policy=role,**r);workers.append(row);local_workers.append(row)
            tests=[r for p in base.glob(stem+'-access-*.csv.gz')for r in rows(p)];assert len(tests)==60
            assert all(r['passed']=='1'and r['signal']in ['7','11']for r in tests)
            access.extend(dict(**key,phase=phase,block=stem,**r)for r in tests)
        assert sum(r['phase']=='fixed'for r in local_workers)==40 and sum(r['phase']=='recovery'for r in local_workers)==(0 if s['native']else 20)
        for r in sw:
            if not r['step'].startswith('loaded-switch-'):continue
            lo,hi=int(r['begin_ns']),int(r['end_ns']);w=[x for x in local_workers if x['phase']=='concurrent']
            overlap.append(dict(**key,step=r['step'],from_version=r['from'],to_version=r['to'],begin_ns=lo,end_ns=hi,overlapping_worker_loops=sum(int(x['begin_ns'])<hi and int(x['end_ns'])>lo for x in w)))
        if not s['native']:
            assert "invalid mem access 'scalar'"in text(base/'faulty-replacement.verifier.gz')
            for v,label in [('1','first'),('2','second')]:
                name='is_mergeable_anon_vma-'+label;ex=next(r for r in rows(base/(name+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(name+'.verifier.gz')));assert match
                assert int(ex['jit_bytes'])==(720 if policy(group,v)=='revised'else 508)
                admissions.append(dict(**key,version=v,policy=policy(group,v),jit_bytes=ex['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
        at=rows(base/'count-attachments.csv.gz');assert all(r['rc']=='0'for r in at);attachments.extend(dict(**key,**r)for r in at)
        ms=rows(base/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(ms),recursion_misses=sum(int(r['recursion_misses'])for r in ms)))
        if arm.endswith('-counted'):
            hs=rows(base/'hits.csv.gz');ds=rows(base/'decisions.csv.gz');entry=sum(int(r['entries'])for r in hs);exits=sum(int(r['entries'])for r in ds);error=sum(int(r['entries'])for r in ds if r['key']=='512');assert entry==exits and not error
            totals.append(dict(**key,entries=entry,exits=exits,decode_errors=error));hits.extend(dict(**key,**r)for r in hs if int(r['entries']))
            for r in ds:
                count=int(r['entries'])
                if not count:continue
                value=int(r['key']);encoding=value%8;value//=8;c=value%8;value//=8;slot=value%2;phase=value//2;v=0 if s['native']else slot+1
                decisions.append(dict(**key,version=v,policy=policy(group,v),phase=phase,case=c,cpu=r['cpu'],high_map_count=encoding//4,multiple_mm_users=(encoding%4)//2,returned_true=encoding%2,calls=count))
    assert len(complete)==6 and len(images)==1 and all(len(v)==1 for v in outputs.values())
    ratios=[]
    for group,c in sorted({(r['group'],r['case'])for r in cases if r['group'].startswith('ordinary')and r['phase']=='fixed'}):
        rs=[r for r in cases if r['group']==group and r['case']==c and r['phase']=='fixed'];cost={p:[float(r['aggregate_ns_per_update'])for r in rs if r['policy']==p]for p in ['native','original','revised']}
        assert [len(cost[p])for p in ['native','original','revised']]==[2,1,1]
        ratios.append(dict(group=group,case=c,mode=rs[0]['mode'],model=rs[0]['model'],workers=rs[0]['workers'],native_samples=2,original_samples=1,revised_samples=1,native_ns_per_update=median(cost['native']),original_ns_per_update=cost['original'][0],revised_ns_per_update=cost['revised'][0],revised_over_original=cost['revised'][0]/cost['original'][0]))
    coverage=[]
    for c in range(8):
        item=dict(case=c,mode='default-locked'if c<4 else'explicit-unlock',model='threads'if c%4>=2 else'processes',workers=1 if c%2==0 else 4)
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
        for role in ['original','revised']:
            ds=[int(r['duration_ns'])for r in rs if r['policy']==role];job_ratios.append(dict(group=group,workload=name,policy=role,native_samples=len(native),compiled_samples=len(ds),native_median_ns=median(native),compiled_ns=median(ds),compiled_over_native=median(ds)/median(native)))
    tables=[('usefulness','cases',cases),('usefulness','workers',workers),('usefulness','ratios',ratios),('coverage','cases',coverage),('coverage','decisions',decisions),('coverage','hits',hits),('coverage','totals',totals),('coverage','attachments',attachments),('coverage','misses',misses),('overhead','workloads',jobs),('overhead','job-ratios',job_ratios),('switching','requests',requests),('switching','loads',loads),('switching','overlap',overlap),('safety','completions',complete),('safety','checks',checks),('safety','admissions',admissions),('safety','access',access)]
    for cat,suffix,data in tables:write(HERE/cat/('concurrency-'+suffix+'.csv'),data)
    print(json.dumps(dict(image_sha256=next(iter(images)),guests=len(complete),jobs=len(jobs),case_loops=len(cases),workers=len(workers),updates=sum(int(r['updates'])for r in cases),cow_children=sum(int(r['cow_children'])for r in cases),cow_buffer_checks=sum(int(r['cow_buffer_checks'])for r in cases),access_faults=len(access),allocations_freed=sum(int(r['allocations_freed'])for r in cases),entry_checks=sum(r['entry_checks']for r in complete),recovery_updates=sum(int(r['updates'])for r in cases if r['phase']=='recovery'),coverage=coverage,ratios=ratios,overlapping_requests=sum(r['overlapping_worker_loops']>0 for r in overlap),loaded_requests=len(overlap),counter_totals=totals,observer_misses=misses),indent=2))


if __name__=='__main__':main()
