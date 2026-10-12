#!/usr/bin/env python3
"""Extract admitted live layout migration, complete storage and failure history."""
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
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument('--stem',default='layout')
    args=parser.parse_args();run=args.run;out=args.out
    def read(root,name):return gzip.decompress((root/name).read_bytes()).decode()
    for name in ('cases.csv','storage.csv','verdict.csv'):
        assert read(run,'native/'+name+'.gz')==read(run,'compiled/'+name+'.gz'),name
    cases=list(csv.DictReader(io.StringIO(read(run,'compiled/cases.csv.gz'))));assert len(cases)==291
    storage=list(csv.DictReader(io.StringIO(read(run,'compiled/storage.csv.gz'))));assert len(storage)==97
    verdict=next(csv.DictReader(io.StringIO(read(run,'compiled/verdict.csv.gz'))))
    assert verdict==dict(trials='8',publications='8',observations='97',source_calls='112',copy_and_publication_aborts='16',
                         inverse_refusals='4',denials='256',failures='0')
    # Check the retained-field abstraction independently from controller verdicts.
    for trial in range(8):
        rows=[r for r in cases if int(r['trial'])==trial]
        def stage(name):return sorted((r for r in rows if r['stage']==name),key=lambda r:int(r['slot']))
        for row in stage('new_code_and_layout_epoch_published'):
            assert row['completed']=='3' and row['reserved']=='0'
            assert all(row['old_'+field]==row['new_'+field] for field in ('t0','v0','t1','v1','t2','v2'))
        before=stage('all_old_layout_users_returned');after=stage('second_object_copy_refused_and_aborted')
        prefix='old_' if trial%2==0 else 'new_'
        for a,z in zip(before,after):
            assert z['result']=='-22' and z['phase']=='2' and z['completed']=='1' and z['closed']=='1'
            assert all(a[k]==z[k] for k in a if k.startswith(prefix) or k in ('reserved','calls','returned'))
        partial=stage('partial_export_publication_reversed_after_all_copies')
        assert all(r['result']=='-116' and r['phase']=='2' and r['completed']=='3' and r['closed']=='1' for r in partial)
        assert all(r['result']=='-11' and r['completed']=='0' and int(r['generation'])%2==1
                   for r in stage('incomplete_migration_cannot_publish'))
        current=stage('all_three_objects_called_in_new_layout')
        assert all(r['first']==r['second']==str(2-trial%2) for r in current)
        if trial%2:
            refused=stage('nondefault_new_field_refuses_inverse')
            assert all(r['result']=='-34' and r['phase']=='2' and r['closed']=='1' for r in refused)
            assert refused[1]['reserved']=='7'
    rows=[]
    def add(root,phase,metric,subject,value,unit,raw):
        rows.append(dict(run=root.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(root/raw)))
    for metric,value in verdict.items():add(run,'differential',metric,'joint_layout_publication',value,'count','compiled/verdict.csv.gz')
    for name in ('cases','storage'):add(run,'differential','differences',name,0,'count','compiled/'+name+'.csv.gz')
    add(run,'differential','per_object_observations','both_storage_planes',len(cases),'count','compiled/cases.csv.gz')
    for name in ('append','migration'):
        for metric,value in json.loads(read(run,name+'.json.gz')).items():add(run,'compiler_'+name,metric,'minmax',value,'',name+'.json.gz')
    refusal=read(run,'stale-caller-refusal.log.gz');assert 'incompatible prototype or type version: v2_minmax_running_min' in refusal
    assert json.loads(refusal.splitlines()[0])['rc']==1
    add(run,'typed_link','stale_caller_refused','old_record_imports_new_export',1,'boolean','stale-caller-refusal.log.gz')
    admission=next(csv.DictReader(io.StringIO(read(run,'compiled/admission.csv.gz'))));assert admission['error']=='0' and admission['programs']=='2'
    for metric,value in admission.items():add(run,'admission',metric,'complete_actual_contexts',value,'','compiled/admission.csv.gz')
    for path in sorted((run/'compiled').glob('*-verifier.log.gz')):
        text=gzip.decompress(path.read_bytes()).decode();match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert match
        for metric,value in zip(('processed_instructions','instruction_limit'),match.groups()):
            add(run,'verifier',metric,path.name.removesuffix('-verifier.log.gz'),value,'instructions',path.relative_to(run))
    for export in csv.DictReader(io.StringIO(read(run,'compiled/export.csv.gz'))):
        for metric,value in export.items():
            if metric not in ('version','member'):add(run,'loaded_code',metric,'v'+export['version']+':'+export['member'],value,'count','compiled/export.csv.gz')
    timings=[]
    for mode in ('native','compiled'):
        data=list(csv.DictReader(io.StringIO(read(run,mode+'/timings.csv.gz'))));assert len(data)==8
        timings.extend(dict(mode=mode,**r) for r in data)
        for metric in ('close_ns','release_join_ns','publication_ns','request_to_publication_ns'):
            values=[int(r[metric]) for r in data]
            for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):
                add(run,'test_timing',statistic,mode+':'+metric,value,'ns',mode+'/timings.csv.gz')
    prefix,last=run.name.rsplit('-',1)
    for number in range(1,int(last)):
        prior=run.parent/(prefix+f'-{number:02d}')
        if not prior.exists():continue
        if (prior/'failure.log.gz').exists():add(prior,'attempt','failure','runner',read(prior,'failure.log.gz').strip().splitlines()[-1],'','failure.log.gz')
        if (prior/'stale-caller-refusal.log.gz').exists():
            text=read(prior,'stale-caller-refusal.log.gz');add(prior,'attempt','linker_refusal','stale_layout_caller',text.strip().splitlines()[-1],'','stale-caller-refusal.log.gz')
        for mode in ('native','compiled'):
            if (prior/mode/'verdict.csv.gz').exists():
                for metric,value in next(csv.DictReader(io.StringIO(read(prior,mode+'/verdict.csv.gz')))).items():
                    add(prior,'attempt',metric,mode,value,'count',mode+'/verdict.csv.gz')
    context=json.loads(read(run,'context.json.gz'));add(run,'context','image_sha256','l1',context['image_sha256'],'sha256','context.json.gz')
    out.mkdir(exist_ok=True)
    with (out/(args.stem+'.csv')).open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=('run','phase','metric','subject','value','unit','raw'),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    with (out/(args.stem+'-timings.csv')).open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=('mode','trial','close_ns','release_join_ns','publication_ns','request_to_publication_ns'),lineterminator='\n');writer.writeheader();writer.writerows(timings)
    for name in ('cases','storage'):(out/(args.stem+'-'+name+'.csv')).write_text(read(run,'compiled/'+name+'.csv.gz'))
    for path in out.glob(args.stem+'*.csv'):assert path.stat().st_size<=1000000
    print('97 complete storage observations, 291 per-object rows,',len(rows),'key rows')


if __name__=='__main__':main()
