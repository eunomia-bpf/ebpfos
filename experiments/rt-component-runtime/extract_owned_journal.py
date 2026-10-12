#!/usr/bin/env python3
"""Check retained migration-journal ownership against separate native KVM."""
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
    for name in ('counterexample','run','regression'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();keys=[];cases=[];storage=[];journals=[];timings=[]
    def read(root,name):return gzip.decompress((root/name).read_bytes()).decode()
    def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
    def add(root,phase,metric,subject,value,unit,raw):
        keys.append(dict(run=root.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(root/raw)))
    for root,phase in ((args.counterexample,'counterexample'),(args.run,'retained_journal'),(args.regression,'layout_regression')):
        for name in ('cases.csv','storage.csv','verdict.csv'):
            assert read(root,'native/'+name+'.gz')==read(root,'compiled/'+name+'.gz'),(root,name)
        verdict=table(root,'compiled/verdict.csv.gz')[0]
        if phase=='counterexample':
            assert verdict==dict(trials='1',cancellations='1',inverse_refusals='0',publication_validation_aborts='0',publications='0',observations='6',source_calls='6',denials='0',unsafe_reopens='1',failures='0')
        elif phase=='retained_journal':
            assert verdict==dict(trials='8',cancellations='16',inverse_refusals='8',publication_validation_aborts='8',publications='8',observations='97',source_calls='112',denials='256',unsafe_reopens='0',failures='0')
        else:
            assert verdict==dict(trials='8',publications='8',observations='97',source_calls='112',copy_and_publication_aborts='16',inverse_refusals='4',denials='256',failures='0')
        for metric,value in verdict.items():add(root,phase,metric,'transaction',value,'count','compiled/verdict.csv.gz')
        rows=table(root,'compiled/cases.csv.gz');whole=table(root,'compiled/storage.csv.gz')
        assert len(rows)==3*int(verdict['observations']) and len(whole)==int(verdict['observations'])
        if phase!='layout_regression':
            cases.extend(dict(cohort=phase,**r) for r in rows);storage.extend(dict(cohort=phase,**r) for r in whole)
        if phase=='retained_journal':
            assert read(root,'native/transactions.csv.gz')==read(root,'compiled/transactions.csv.gz')
            journal_rows=table(root,'compiled/transactions.csv.gz');assert len(journal_rows)==97;journals=journal_rows
            def stage(trial,name):return sorted((r for r in rows if int(r['trial'])==trial and r['stage']==name),key=lambda r:int(r['slot']))
            def journal(trial,name):return next(r for r in journal_rows if int(r['trial'])==trial and r['stage']==name)
            for trial in range(8):
                before=stage(trial,'post_drain_current_objects');prefix='old_' if trial%2==0 else 'new_'
                for name in ('unrelated_preparation_cannot_redirect_cancellation','cancellation_reverses_export_before_writer_release'):
                    after=stage(trial,name);assert len(after)==3
                    for a,z in zip(before,after):
                        assert z['phase']=='2' and z['closed']=='1' and int(z['generation'])%2==0
                        assert all(a[k]==z[k] for k in a if k.startswith(prefix) or k in ('reserved','calls','returned'))
                    j=journal(trial,name)
                    assert j['journal_applied']=='0' and j['journal_state']=='3'
                    assert j['cell0_owner']==j['cell1_owner']==str(trial%2+1)
                j=journal(trial,'unrelated_preparation_cannot_redirect_cancellation')
                assert j['unrelated_applied']=='0' and j['unrelated_state']=='1'
                assert j['prepared_count']=='1' and j['journal_count']=='2'
                assert all(r['phase']=='1' and r['closed']=='1' and int(r['generation'])%2==1 for r in stage(trial,'unrepresentable_inverse_keeps_writer_reserved'))
                assert journal(trial,'unrepresentable_inverse_keeps_writer_reserved')['journal_applied']=='1'
                for r in stage(trial,'fresh_layout_publication_after_cancelled_attempt'):
                    assert r['phase']=='3' and r['completed']=='3' and r['closed']=='0' and r['reserved']=='0'
                    assert all(r['old_'+field]==r['new_'+field] for field in ('t0','v0','t1','v1','t2','v2'))
                assert all(r['first']==r['second']==str(2-trial%2) for r in stage(trial,'new_graph_calls_after_recovery'))
            for mode in ('native','compiled'):
                data=table(root,mode+'/timings.csv.gz');assert len(data)==8;timings.extend(dict(mode=mode,**r) for r in data)
                for metric in ('cancellation_ns','publication_ns'):
                    values=[int(r[metric]) for r in data]
                    for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):add(root,'timing',statistic,mode+':'+metric,value,'ns',mode+'/timings.csv.gz')
        admission=table(root,'compiled/admission.csv.gz')[0];assert admission['error']=='0' and admission['programs']=='2'
        add(root,phase,'admitted_roots','complete_worker_manager',2,'programs','compiled/admission.csv.gz')
        for path in sorted((root/'compiled').glob('*-verifier.log.gz')):
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',read(root,str(path.relative_to(root))));assert match
            for metric,value in zip(('processed_instructions','instruction_limit'),match.groups()):add(root,phase,metric,path.name,value,'instructions',path.relative_to(root))
        context=json.loads(read(root,'context.json.gz'));add(root,phase,'image_sha256','l1',context['image_sha256'],'sha256','context.json.gz')
    for n in range(1,int(args.run.name.rsplit('-',1)[1])):
        root=args.run.parent/(args.run.name.rsplit('-',1)[0]+f'-{n:02d}')
        if (root/'failure.log.gz').exists():add(root,'attempt','failure','runner',read(root,'failure.log.gz').strip().splitlines()[-1],'','failure.log.gz')
        if (root/'compiled/admission.csv.gz').exists():add(root,'attempt','load_result','manager',table(root,'compiled/admission.csv.gz')[0]['error'],'errno','compiled/admission.csv.gz')
    for name,data in (('owned-journal',keys),('owned-journal-cases',cases),('owned-journal-storage',storage),('owned-journal-transactions',journals),('owned-journal-timings',timings)):
        path=args.out/(name+'.csv')
        with path.open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
        assert path.stat().st_size<=1000000
    print(len(keys),'key rows;',len(cases),'object rows;',len(storage),'complete observations')


if __name__=='__main__':main()
