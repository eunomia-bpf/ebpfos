#!/usr/bin/env python3
"""Check migration command ownership across domain reuse in separate KVM guests."""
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
    parser.add_argument('--before',type=Path,required=True)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--layout-regression',type=Path,required=True)
    parser.add_argument('--handover-regression',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();out=args.out;out.mkdir(exist_ok=True);keys=[];commands=[];times=[]
    def read(run,name):return gzip.decompress((run/name).read_bytes()).decode()
    def table(run,name):return list(csv.DictReader(io.StringIO(read(run,name))))
    def add(run,phase,metric,subject,value,unit,raw):
        keys.append(dict(run=run.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(run/raw)))
    for run,phase in ((args.before,'counterexample'),(args.run,'fixed'),(args.layout_regression,'layout_regression'),(args.handover_regression,'handover_regression')):
        names=['cases','storage','verdict']+(['tokens','transactions'] if phase in ('counterexample','fixed') else ([] if phase=='handover_regression' else ['transactions']))
        for name in names:assert read(run,'native/'+name+'.csv.gz')==read(run,'compiled/'+name+'.csv.gz'),(run,name)
        verdict=table(run,'compiled/verdict.csv.gz')[0];assert verdict['failures']=='0'
        for metric,value in verdict.items():add(run,phase,metric,'compiled',value,'count','compiled/verdict.csv.gz')
        if phase in ('counterexample','fixed'):
            expected=dict(trials='8',cancellations='8',stale_cancellations='8' if phase=='counterexample' else '0',
                          stale_publications='8' if phase=='counterexample' else '0',stale_refusals='8' if phase=='counterexample' else '24',
                          publications='8',observations='73',source_calls='96',denials='64',failures='0')
            assert verdict==expected
            rows=table(run,'compiled/tokens.csv.gz');assert len(rows)==24
            for row in rows:
                assert int(row['saved'])>0 and int(row['saved'])%2==1
                assert int(row['current_before'])>int(row['saved']) and int(row['current_before'])%2==1
                assert row['current_before']==row['current_after']
                refused=phase=='fixed' or row['operation']=='33'
                assert row['mutated']==('0' if refused else '1')
                assert row['result']==('-116' if refused else ('-125' if row['operation']=='31' else '0'))
                commands.append(dict(phase=phase,**row))
            cases=table(run,'compiled/cases.csv.gz');assert len(cases)==219
            def stage(trial,name):return sorted((r for r in cases if int(r['trial'])==trial and r['stage']==name),key=lambda r:int(r['slot']))
            storage={ (r['trial'],r['stage']):r['normalized_storage_hex'] for r in table(run,'compiled/storage.csv.gz') }
            assert len(storage)==73
            for trial in range(8):
                before=stage(trial,'same_candidate_fresh_transaction_copied_one');after=stage(trial,'delayed_cancel_after_reuse')
                assert all(r['phase']=='1' and r['closed']=='1' and int(r['generation'])%2==1 for r in before)
                if phase=='fixed':
                    assert storage[(str(trial),'same_candidate_fresh_transaction_copied_one')]==storage[(str(trial),'delayed_cancel_after_reuse')]
                    assert storage[(str(trial),'fresh_transaction_copies_complete_before_publication')]==storage[(str(trial),'delayed_advance_refused')]==storage[(str(trial),'delayed_publication_after_reuse')]
                else:
                    assert all(r['phase']=='2' and r['closed']=='1' and int(r['generation'])%2==0 for r in after)
                    assert all(r['phase']=='3' and r['closed']=='0' for r in stage(trial,'delayed_publication_after_reuse'))
                prefix='old_' if trial%2==0 else 'new_'
                for a,z in zip(before,after):assert all(a[k]==z[k] for k in a if k.startswith(prefix) or k in ('reserved','calls','returned'))
                for row in stage(trial,'current_owner_publication_complete'):
                    assert row['phase']=='3' and row['closed']=='0' and row['completed']=='3'
                    assert all(row['old_'+f]==row['new_'+f] for f in ('t0','v0','t1','v1','t2','v2')) and row['reserved']=='0'
                assert all(r['first']==r['second']==str(2-trial%2) for r in stage(trial,'source_calls_after_owner_publication'))
            for name in ('cases','storage'):(out/('tokens-'+phase+'-'+name+'.csv')).write_text(read(run,'compiled/'+name+'.csv.gz'))
        elif phase=='layout_regression':
            assert verdict==dict(trials='8',cancellations='16',inverse_refusals='8',publication_validation_aborts='8',publications='8',observations='97',source_calls='112',denials='256',unsafe_reopens='0',failures='0')
            layout=json.loads(read(run,'append.json.gz'));assert layout['old_size']==24 and layout['new_size']==56
            assert layout['memory_accesses']==51 and len(layout['allocations'])==2
        else:
            assert verdict==dict(trials='8',runtime_publications='8',observations='81',source_calls='104',migration_cancellations='12',denials='128',failures='0')
        admission=table(run,'compiled/admission.csv.gz')[0];assert admission['error']=='0'
        assert admission['programs']==('4' if phase=='handover_regression' else '2')
        for metric,value in admission.items():add(run,'admission',metric,phase,value,'','compiled/admission.csv.gz')
        for path in sorted((run/'compiled').glob('*-verifier.log.gz')):
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',read(run,str(path.relative_to(run))));assert match
            for metric,value in zip(('processed_instructions','instruction_limit'),match.groups()):add(run,'verifier',metric,phase+':'+path.name,value,'instructions',path.relative_to(run))
        context=json.loads(read(run,'context.json.gz'));add(run,'context','image_sha256',phase,context['image_sha256'],'sha256','context.json.gz')
    for mode in ('native','compiled'):
        rows=table(args.run,mode+'/timings.csv.gz');assert len(rows)==8
        times.extend(dict(mode=mode,**r) for r in rows)
        for metric in ('stale_abort_ns','stale_publish_ns','publication_ns'):
            nums=[int(r[metric]) for r in rows]
            for statistic,value in zip(('min','median','max'),(min(nums),statistics.median(nums),max(nums))):add(args.run,'timing',statistic,mode+':'+metric,value,'ns',mode+'/timings.csv.gz')
    def write(name,rows):
        with (out/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    write('tokens.csv',keys);write('tokens-commands.csv',commands);write('tokens-timings.csv',times)
    for path in out.glob('tokens*.csv'):assert path.stat().st_size<=1000000
    print(len(keys),'key rows; stale cancellation/publication reproduced then refused without changing storage; both regressions match')


if __name__=='__main__':main()
