#!/usr/bin/env python3
"""Check separate-native/eBPF cancellation histories and extract small CSVs."""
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
    parser.add_argument('--counterexample',type=Path,required=True)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--regression',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();out=args.out;rows=[]
    def read(root,name):return gzip.decompress((root/name).read_bytes()).decode()
    def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
    def add(root,phase,metric,subject,value,unit,raw):
        rows.append(dict(run=root.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(root/raw)))
    all_cases=[];all_storage=[];timings=[]
    for root,phase in ((args.counterexample,'counterexample'),(args.run,'repaired'),(args.regression,'regression')):
        for name in ('cases.csv','storage.csv','verdict.csv'):
            assert read(root,'native/'+name+'.gz')==read(root,'compiled/'+name+'.gz'),(root,name)
        verdict=table(root,'compiled/verdict.csv.gz')[0]
        if phase=='counterexample':
            assert verdict==dict(trials='1',cancellations='1',inverse_refusals='0',publications='0',observations='6',source_calls='6',denials='0',unsafe_reopens='1',failures='0')
        elif phase=='repaired':
            assert verdict==dict(trials='8',cancellations='8',inverse_refusals='8',publication_validation_aborts='8',publications='8',observations='81',source_calls='112',denials='192',unsafe_reopens='0',failures='0')
        else:
            assert verdict==dict(trials='8',publications='8',observations='97',source_calls='112',copy_and_publication_aborts='16',inverse_refusals='4',denials='256',failures='0')
        for metric,value in verdict.items():add(root,phase,metric,'compiled_transaction',value,'count','compiled/verdict.csv.gz')
        cases=table(root,'compiled/cases.csv.gz');storage=table(root,'compiled/storage.csv.gz')
        assert len(cases)==3*int(verdict['observations']) and len(storage)==int(verdict['observations'])
        if phase!='regression':
            all_cases.extend(dict(mode=phase,**r) for r in cases);all_storage.extend(dict(mode=phase,**r) for r in storage)
        def stage(trial,name):return sorted((r for r in cases if int(r['trial'])==trial and r['stage']==name),key=lambda r:int(r['slot']))
        if phase=='counterexample':
            failed=stage(0,'unsafe_abort_releases_writer_with_changed_export')
            assert all(r['phase']=='2' and int(r['generation'])%2==0 and r['closed']=='1' for r in failed)
            reopened=stage(0,'unsafe_old_graph_reopened_min_refuses_max_executes')
            assert all(r['closed']=='0' and r['binding']=='1' for r in reopened)
            assert reopened[0]['calls']=='2' and reopened[1]['calls']=='4'
        elif phase=='repaired':
            for trial in range(8):
                current=stage(trial,'post_drain_current_objects')
                refused=stage(trial,'unrepresentable_inverse_keeps_writer_reserved')
                assert all(r['result']=='-116' and r['phase']=='1' and r['closed']=='1' and int(r['generation'])%2==1 for r in refused)
                cancelled=stage(trial,'cancellation_reverses_export_before_writer_release')
                assert all(r['result']=='-125' and r['phase']=='2' and r['closed']=='1' and int(r['generation'])%2==0 for r in cancelled)
                prefix='old_' if trial%2==0 else 'new_'
                for a,z in zip(current,cancelled):
                    assert all(a[k]==z[k] for k in a if k.startswith(prefix) or k in ('reserved','calls','returned'))
                validation=stage(trial,'publication_validation_failure_cancels_candidate')
                assert all(r['result']=='-116' and r['phase']=='2' and r['completed']=='3' and r['closed']=='1' and int(r['generation'])%2==0 for r in validation)
                published=stage(trial,'fresh_layout_publication_after_cancelled_attempt')
                assert all(r['completed']=='3' and r['phase']=='3' and r['closed']=='0' and r['reserved']=='0' for r in published)
                assert all(all(r['old_'+field]==r['new_'+field] for field in ('t0','v0','t1','v1','t2','v2')) for r in published)
                called=stage(trial,'new_graph_calls_after_recovery')
                assert all(r['first']==r['second']==str(2-trial%2) for r in called)
        admission=table(root,'compiled/admission.csv.gz')[0];assert admission['error']=='0' and admission['programs']=='2'
        for metric,value in admission.items():add(root,'admission',metric,phase,value,'','compiled/admission.csv.gz')
        for path in sorted((root/'compiled').glob('*-verifier.log.gz')):
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',read(root,str(path.relative_to(root))));assert match
            for metric,value in zip(('processed_instructions','instruction_limit'),match.groups()):add(root,'verifier',metric,phase+':'+path.name.removesuffix('-verifier.log.gz'),value,'instructions',path.relative_to(root))
        if phase=='repaired':
            for mode in ('native','compiled'):
                data=table(root,mode+'/timings.csv.gz');assert len(data)==8
                timings.extend(dict(mode=mode,**r) for r in data)
                for metric in ('cancellation_ns','publication_ns'):
                    values=[int(r[metric]) for r in data]
                    for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):add(root,'timing',statistic,mode+':'+metric,value,'ns',mode+'/timings.csv.gz')
        context=json.loads(read(root,'context.json.gz'));add(root,'context','image_sha256',phase,context['image_sha256'],'sha256','context.json.gz')
    for name,data in (('cancellation',rows),('cancellation-cases',all_cases),('cancellation-storage',all_storage),('cancellation-timings',timings)):
        with (out/(name+'.csv')).open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
        assert (out/(name+'.csv')).stat().st_size<=1000000
    print(len(rows),'key rows;',len(all_cases),'object rows;',len(all_storage),'complete storage observations')


if __name__=='__main__':main()
