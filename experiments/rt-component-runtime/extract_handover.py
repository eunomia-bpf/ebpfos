#!/usr/bin/env python3
"""Check migration-runtime handover, retained continuations and separate native KVM."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import re
import statistics


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--regression',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();root=args.run;keys=[]
    def read(run,name):return gzip.decompress((run/name).read_bytes()).decode()
    def table(run,name):return list(csv.DictReader(io.StringIO(read(run,name))))
    def add(run,phase,metric,subject,value,unit,raw):
        keys.append(dict(run=run.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(run/raw)))
    for run,phase in ((root,'runtime_handover'),(args.regression,'layout_regression')):
        for name in ('cases.csv','storage.csv','verdict.csv'):assert read(run,'native/'+name+'.gz')==read(run,'compiled/'+name+'.gz'),(run,name)
        verdict=table(run,'compiled/verdict.csv.gz')[0]
        expected=dict(trials='8',runtime_publications='8',source_calls='104',migration_cancellations='12',denials='128',observations='81',failures='0') if run==root else dict(trials='8',publications='8',observations='97',source_calls='112',copy_and_publication_aborts='16',inverse_refusals='4',denials='256',failures='0')
        assert verdict==expected,(run,verdict)
        for metric,value in verdict.items():add(run,phase,metric,'compiled_policy',value,'count','compiled/verdict.csv.gz')
        admission=table(run,'compiled/admission.csv.gz')[0];assert admission['error']=='0' and admission['programs']==('4' if run==root else '2')
        for metric,value in admission.items():add(run,phase,metric,'admission',value,'','compiled/admission.csv.gz')
        for path in sorted((run/'compiled').glob('*-verifier.log.gz')):
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',read(run,str(path.relative_to(run))));assert match
            for metric,value in zip(('processed_instructions','instruction_limit'),match.groups()):add(run,phase,metric,path.name,value,'instructions',path.relative_to(run))
    cases=table(root,'compiled/cases.csv.gz');storage=table(root,'compiled/storage.csv.gz');assert len(cases)==243 and len(storage)==81
    def stage(trial,name):return sorted((r for r in cases if int(r['trial'])==trial and r['stage']==name),key=lambda r:int(r['slot']))
    for trial in range(8):
        previous=trial%2+1;candidate=3-previous
        prefix=stage(trial,'returned_prefix_retains_runtime_continuation' if trial%2 else 'held_runtime_call_after_first_object')
        assert all(r['first']==str(previous) and r['completed']=='1' and int(r['layout_generation'])%2==1 and r['holders']==('2' if trial%2 else '1') for r in prefix)
        busy=stage(trial,'runtime_publication_refuses_live_holder');assert all(r['runtime']==str(previous) and r['closed']=='1' and r['result']=='-16' for r in busy)
        completed=stage(trial,'old_runtime_finishes_before_replacement')
        assert all(r['runtime']==str(previous) and r['first']==r['second']==str(previous) and r['holders']=='0' and r['phase']=='3' and r['completed']=='3' and r['layout']==str(candidate) for r in completed)
        assert all(all(r['old_'+f]==r['new_'+f] for f in ('t0','v0','t1','v1','t2','v2')) and r['reserved']=='0' for r in completed)
        assert all(r['result']=='-116' and r['runtime']==str(previous) and r['closed']=='1' for r in stage(trial,'stale_zero_cannot_replace_runtime'))
        assert all(r['runtime']==str(candidate) and r['closed']=='0' and r['holders']=='0' for r in stage(trial,'new_runtime_published_after_zero'))
        assert all(r['first']==str(candidate) and r['holders']=='2' and r['completed']=='1' for r in stage(trial,'new_entry_reaches_replacement_runtime'))
        assert all(r['first']==r['second']==str(candidate) and r['holders']=='0' and r['phase']=='2' for r in stage(trial,'replacement_runtime_cancels_its_own_prefix'))
        if trial%2:
            aborted=stage(trial,'old_runtime_cancels_while_admission_closed');assert all(r['runtime']==str(previous) and r['closed']=='1' and r['holders']=='0' and r['phase']=='2' for r in aborted)
            active='old_' if previous==1 else 'new_'
            for a,z in zip(prefix,aborted):assert all(a[k]==z[k] for k in a if k.startswith(active) or k in ('reserved','source_calls'))
            assert all(r['result']=='-116' and r['holders']=='2' and r['completed']=='1' for r in stage(trial,'stale_continuation_cannot_enter_old_runtime'))
    # The generated entry uses the scalar operation ABI. The independent gate
    # has no reads of the owned migration state; its manager has no call into
    # either changing implementation. Inspect the actual lowered IR closure.
    ir=read(root,'caller.ll.gz')
    bodies=dict(re.findall(r'^define [^\n]*@([^\s(]+)\([^\n]*\)[^\n]*\{\n(.*?)^}',ir,re.M|re.S))
    assert 'rt_handover_manager' in bodies and 'rt_handover_worker' in bodies
    def closure(entry):
        pending=[entry];seen=set()
        while pending:
            name=pending.pop()
            if name in seen:continue
            seen.add(name)
            if name in bodies:
                references=re.findall(r'@([^\s(,]+)',bodies[name])
                pending.extend(n for n in references if n in bodies or n.startswith(('rt1_','rt2_')))
        return seen
    manager=closure('rt_handover_manager');worker=closure('rt_handover_worker')
    assert not any(name.startswith(('rt1_','rt2_')) for name in manager)
    for name in manager|worker:
        if name in bodies:assert '@rt_layout_control_data' not in bodies[name] and 'struct.ebpfos_migration_domain' not in bodies[name]
    add(root,'closure','independent_manager_functions','lowered_handover',len(manager),'functions','caller.ll.gz')
    add(root,'closure','changing_implementation_calls','handover_manager',0,'calls','caller.ll.gz')
    contracts=[json.loads(read(root,f'contract-rt{v}.json.gz')) for v in (1,2)]
    assert all(c['symbol']=='ebpfos_migration_begin' for c in contracts)
    assert contracts[0]['canonical_prototype']==contracts[1]['canonical_prototype'] and contracts[0]['type_versions']==contracts[1]['type_versions']
    layouts=json.loads(contracts[0]['type_versions']);assert 'ebpfos_migration_domain' in layouts
    add(root,'typed_link','owned_domain_version','migration_domain',layouts['ebpfos_migration_domain'],'sha256','contract-rt1.json.gz')
    exports=table(root,'compiled/export.csv.gz');actual=[r for r in exports if r['member']=='runtime'];assert len(actual)==2 and actual[0]['function_btf_id']!=actual[1]['function_btf_id']
    for row in exports:
        for metric,value in row.items():
            if metric not in ('member','version'):add(root,'resident_code',metric,row['member']+':'+row['version'],value,'count','compiled/export.csv.gz')
    timings=[]
    for mode in ('native','compiled'):
        rows=table(root,mode+'/timings.csv.gz');assert len(rows)==8;timings.extend(dict(mode=mode,**r) for r in rows)
        for metric in ('publication_ns','close_to_publication_ns'):
            values=[int(r[metric]) for r in rows]
            for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):add(root,'timing',statistic,mode+':'+metric,value,'ns',mode+'/timings.csv.gz')
    prefix,last=root.name.rsplit('-',1)
    for n in range(1,int(last)):
        run=root.parent/(prefix+f'-{n:02d}')
        if (run/'failure.log.gz').exists():add(run,'attempt','failure','runner',read(run,'failure.log.gz').strip().splitlines()[-1],'','failure.log.gz')
        for name in ('typed-elf-link','build-control'):
            if (run/(name+'.log.gz')).exists():
                text=read(run,name+'.log.gz');rc=json.loads(text.splitlines()[0])['rc']
                if rc:add(run,'attempt','failure',name,text.strip().splitlines()[-1],'',name+'.log.gz')
        if (run/'compiled/admission.csv.gz').exists():add(run,'attempt','load_result','admission',table(run,'compiled/admission.csv.gz')[0]['error'],'errno','compiled/admission.csv.gz')
    controls=json.loads(read(args.regression,'global-controls.json.gz'));assert [r['rc'] for r in controls]==[0,1]
    for row in controls:add(args.regression,'global_binding','link_result',row['case'],row['rc'],'status','global-controls.json.gz')
    context=json.loads(read(root,'context.json.gz'));add(root,'context','image_sha256','l1',context['image_sha256'],'sha256','context.json.gz')
    for name,data in (('handover',keys),('handover-cases',cases),('handover-storage',storage),('handover-timings',timings)):
        path=args.out/(name+'.csv')
        with path.open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
        assert path.stat().st_size<=1000000
    print(len(keys),'key rows;',len(cases),'object rows;',len(storage),'complete observations')


if __name__=='__main__':main()
