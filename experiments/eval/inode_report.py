#!/usr/bin/env python3
"""Extract parallel filesystem identities, lifetimes and named-caller counts."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows,text,write,median,percentile
HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    functions=[r['function']for r in json.loads(text(a.raw/'host-manifest.json.gz'))];assert len(functions)==4
    complete=[];checks=[];jobs=[];cases=[];workers=[];loads=[];requests=[];overlap=[];gaps=[];admissions=[];counts=[];hits=[];attachments=[];misses=[];job_calls=[]
    images=set();outputs=defaultdict(set)
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm;group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        cmd=json.loads(text(command));images.add(cmd['image_sha256']);assert '-enable-kvm'in cmd['argv']
        s=json.loads(text(base/'summary.json.gz'));assert int(text(base/'controller.rc.gz'))==s['errors']==0 and s['functions']==4 and bool(s['native'])==arm.startswith('native')
        assert [text(base/('clock-'+part+'.gz')).strip()for part in ['before','after']]==['tsc','tsc']
        patches=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in patches)
        complete.append(dict(**key,functions=4,installed=0 if s['native']else 4,errors=0,entry_checks=len(patches)))
        for r in rows(base/'checks.csv.gz'):
            assert r['passed']=='1',(base,r)
            if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
        loads.extend(dict(**key,**r)for r in rows(base/'loads.csv.gz'))
        changes=rows(base/'switch.csv.gz');requests.extend(dict(**key,**r)for r in changes)
        fixed={};work=rows(base/'workloads.csv.gz');assert len(work)==10
        for r in work:
            assert r['rc']=='0';r=dict(r);source=r['workload'];r['workload']='inode-lifetimes'if source=='memory-mappings'else source
            jobs.append(dict(**key,**r));outputs[r['workload']].add(text(base/('work-'+r['sequence']+'-'+source+'.log.gz')))
            if source=='memory-mappings':fixed['extra-'+r['sequence']]=r
        local=[];local_workers=[]
        for path in sorted(base.glob('*-inodes.csv.gz')):
            stem=path.name.removesuffix('-inodes.csv.gz')
            if stem.startswith('concurrent-extra-'):phase='concurrent';sequence='';version=''
            elif stem=='recovery-extra':phase='recovery';sequence='';version='0'
            else:phase='fixed';job=fixed[stem];sequence=job['sequence'];version=job['version']
            data=rows(path);assert len(data)==4 and sorted(int(r['case'])for r in data)==list(range(4))
            ws=rows(base/(stem+'-inode-workers.csv.gz'));assert len(ws)==10
            for r in data:
                c=int(r['case']);n=1 if c%2==0 else 4;fs='ramfs'if c<2 else'tmpfs'
                assert r['filesystem']==fs and int(r['workers'])==n and r['files_per_worker']=='2048'
                assert int(r['created'])==int(r['unique_live_inodes'])==2048*n and int(r['held_descriptors'])==n and r['unmounted']==r['removed']=='1'
                assert int(r['end_ns'])-int(r['begin_ns'])==int(r['duration_ns'])>0
                selected=[w for w in ws if w['case']==r['case']];assert sorted(int(w['worker'])for w in selected)==list(range(n))
                assert sum(int(w['data_checks'])for w in selected)==int(r['data_checks'])
                row=dict(**key,phase=phase,block=stem,sequence=sequence,version=version,**r);cases.append(row);local.append(row)
            for w in ws:
                assert w['filesystem']==('ramfs'if int(w['case'])<2 else'tmpfs')and w['error']=='0'and w['files']=='2048'
                assert w['worker']==w['cpu_begin']==w['cpu_end']
                assert int(w['end_ns'])-int(w['begin_ns'])==int(w['duration_ns'])>0
                assert int(w['begin_ns'])<=int(w['held_begin_ns'])<=int(w['end_ns'])<=int(w['held_end_ns'])
                row=dict(**key,phase=phase,block=stem,sequence=sequence,version=version,**w);workers.append(row);local_workers.append(row)
        assert len([r for r in local if r['phase']=='fixed'])==8
        assert len([r for r in local if r['phase']=='recovery'])==(0 if s['native']else 4)
        for w in changes:
            if not w['step'].startswith('loaded-switch-'):continue
            lo,hi=int(w['begin_ns']),int(w['end_ns'])
            cs=[r for r in local if r['phase']=='concurrent'and int(r['begin_ns'])<hi and int(r['end_ns'])>lo]
            ws=[r for r in local_workers if r['phase']=='concurrent']
            overlap.append(dict(**key,step=w['step'],from_version=w['from'],to_version=w['to'],begin_ns=lo,end_ns=hi,overlapping_case_lifetimes=len(cs),overlapping_worker_create_loops=sum(int(r['begin_ns'])<hi and int(r['end_ns'])>lo for r in ws),overlapping_unlinked_open_windows=sum(int(r['held_begin_ns'])<hi and int(r['held_end_ns'])>lo for r in ws),spanning_unlinked_open_windows=sum(int(r['held_begin_ns'])<=lo and int(r['held_end_ns'])>=hi for r in ws)))
        windows=[(int(r['begin_ns']),int(r['end_ns']))for r in changes if r['step'].startswith('loaded-switch-')];values=defaultdict(list)
        for r in rows(base/'heartbeat.csv.gz'):
            end=int(r['actual_ns']);begin=end-int(r['gap_ns']);which='overlaps-switch'if any(begin<hi and end>=lo for lo,hi in windows)else'outside-switch';values[which].append(int(r['gap_ns']))
        for which,vs in values.items():gaps.append(dict(**key,window=which,samples=len(vs),median_ns=median(vs),p99_ns=percentile(vs,.99),maximum_ns=max(vs)))
        if not s['native']:
            assert "invalid mem access 'scalar'"in text(base/'invalid.verifier.gz')and "BPF program load failed: -EACCES"in text(base/'controller.log.gz')
            stale=next(r for r in changes if r['step']=='stale-update');assert stale['result']=='-116'and stale['state']=='2'
            for name in functions:
                for v,suffix in [('1','first'),('2','second')]:
                    stem=name+'-'+suffix;export=next(r for r in rows(base/(stem+'.exports.csv.gz'))if r['function']==name)
                    match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(stem+'.verifier.gz')));assert match
                    admissions.append(dict(**key,function=name,version=v,jit_bytes=export['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
        attached=rows(base/'count-attachments.csv.gz');miss=rows(base/'observer-misses.csv.gz');assert all(r['rc']=='0'for r in attached)
        attachments.extend(dict(**key,**r)for r in attached);misses.append(dict(**key,programs=len(miss),recursion_misses=sum(int(r['recursion_misses'])for r in miss)))
        if arm.endswith('-counted'):
            assert len(attached)==(4 if s['native']else 8)
            hs=rows(base/'hits.csv.gz');ds=rows(base/'decisions.csv.gz');assert sum(int(r['entries'])for r in hs)==sum(int(r['entries'])for r in ds)
            hits.extend(dict(**key,**r)for r in hs if int(r['entries']));job_calls.extend(dict(**key,**r)for r in rows(base/'workload-calls.csv.gz'))
            for r in ds:
                if not int(r['entries']):continue
                value=int(r['key']);c=value%4;value//=4;slot=value%8;phase=value//8
                counts.append(dict(**key,function=functions[slot%4],version=0 if s['native']else slot//4+1,phase=phase,case=c,filesystem='ramfs'if c<2 else'tmpfs',workers=1 if c%2==0 else 4,cpu=r['cpu'],calls=int(r['entries'])))
    assert len(complete)==6 and len(images)==1 and all(len(v)==1 for v in outputs.values())
    ratios=[]
    for group,c in sorted({(r['group'],r['case'])for r in cases if r['group'].startswith('ordinary')and r['phase']=='fixed'}):
        rs=[r for r in cases if r['group']==group and r['case']==c and r['phase']=='fixed'];native=[int(r['duration_ns'])for r in rs if r['version']=='0']
        for v in ['1','2']:
            ns=[int(r['duration_ns'])for r in rs if r['version']==v];ratios.append(dict(group=group,case=c,filesystem=rs[0]['filesystem'],workers=rs[0]['workers'],version=v,native_samples=len(native),compiled_samples=len(ns),native_median_ns=median(native),compiled_ns=median(ns),compiled_over_native=median(ns)/median(native)))
    job_ratios=[]
    for group,name in sorted({(r['group'],r['workload'])for r in jobs if r['group'].startswith('ordinary')}):
        rs=[r for r in jobs if r['group']==group and r['workload']==name];native=[int(r['duration_ns'])for r in rs if r['version']=='0']
        for v in ['1','2']:
            ds=[int(r['duration_ns'])for r in rs if r['version']==v];job_ratios.append(dict(group=group,workload=name,version=v,native_samples=len(native),compiled_samples=len(ds),native_median_ns=median(native),compiled_ns=median(ds),compiled_over_native=median(ds)/median(native)))
    coverage=[]
    for name in functions:
        for c in range(4):
            item=dict(function=name,case=c,filesystem='ramfs'if c<2 else'tmpfs',workers=1 if c%2==0 else 4)
            for v,label in [(0,'native'),(1,'first'),(2,'second')]:
                rs=[r for r in counts if r['function']==name and r['case']==c and r['version']==v and r['phase']==2]
                item[label+'_calls']=sum(r['calls']for r in rs);item[label+'_observed_cpus']='|'.join(map(str,sorted({int(r['cpu'])for r in rs})))
            assert item['native_calls']==item['first_calls']+item['second_calls']and item['first_calls']==item['second_calls']
            coverage.append(item)
    import csv
    census=[r for r in csv.DictReader((HERE/'../wk-module-cut/large-members.csv').open())if r['module']=='fs/*.c']
    assert set(functions)<={r['function']for r in census}
    scope=[dict(module='fs/*.c',historical_census_functions=len(census),selected_existing_functions=4,installed_per_compiled_guest=4,fixed_observed_first=len({r['function']for r in counts if r['phase']==2 and r['version']==1}),fixed_observed_second=len({r['function']for r in counts if r['phase']==2 and r['version']==2}),new_compiler_admissions=0,source_census='experiments/wk-module-cut/large-members.csv')]
    repeated=defaultdict(int)
    for r in checks:repeated[tuple(r.items())]+=1
    checks=[dict(identity,observations=n)for identity,n in repeated.items()]
    tables=[('coverage','cases',coverage),('coverage','cpu-counts',counts),('coverage','hits',hits),('coverage','job-calls',job_calls),('coverage','attachments',attachments),('coverage','misses',misses),('overhead','workloads',jobs),('overhead','case-ratios',ratios),('overhead','job-ratios',job_ratios),('switching','requests',requests),('switching','loads',loads),('switching','overlap',overlap),('switching','heartbeat',gaps),('safety','completions',complete),('safety','checks',checks),('safety','admissions',admissions),('safety','lifetimes',cases),('safety','workers',workers)]
    tables.append(('coverage','module-scope',scope))
    for category,suffix,data in tables:write(HERE/category/('inode-'+suffix+'.csv'),data)
    print(json.dumps(dict(image_sha256=next(iter(images)),completions=complete,jobs=len(jobs),benchmarks=len(cases)//4,cases=len(cases),workers=len(workers),created=sum(int(r['created'])for r in cases),checks=sum(int(r['data_checks'])for r in cases),unmounted=len(cases),entry_checks=sum(r['entry_checks']for r in complete),restored_creations=sum(int(r['created'])for r in cases if r['phase']=='recovery'),coverage=coverage,loaded_requests=len(overlap),requests_over_case_lifetimes=sum(r['overlapping_case_lifetimes']>0 for r in overlap),requests_over_create_loops=sum(r['overlapping_worker_create_loops']>0 for r in overlap),requests_over_unlinked_descriptors=sum(r['overlapping_unlinked_open_windows']>0 for r in overlap),requests_spanned_by_unlinked_descriptors=sum(r['spanning_unlinked_open_windows']>0 for r in overlap),ratios=ratios,job_ratios=job_ratios,observer_misses=misses),indent=2))


if __name__=='__main__':main()
