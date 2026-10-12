#!/usr/bin/env python3
"""Check registration identity through code reuse, delayed removal and rollback."""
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
    parser.add_argument('--pilot',type=Path,required=True)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--rollback',type=Path,required=True)
    parser.add_argument('--handover',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();out=args.out;out.mkdir(exist_ok=True);keys=[];identities=[];times=[]
    def read(run,name):return gzip.decompress((run/name).read_bytes()).decode()
    def table(run,name):return list(csv.DictReader(io.StringIO(read(run,name))))
    def add(run,phase,metric,subject,value,unit,raw):
        keys.append(dict(run=run.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(run/raw)))
    for run,phase in ((args.before,'counterexample'),(args.pilot,'pilot'),(args.run,'fixed'),(args.rollback,'rollback'),(args.handover,'handover')):
        names=['cases','storage','verdict']+([] if phase=='handover' else ['transactions'])+(['registrations'] if phase in ('counterexample','pilot','fixed') else [])
        for name in names:assert read(run,'native/'+name+'.csv.gz')==read(run,'compiled/'+name+'.csv.gz'),(run,name)
        verdict=table(run,'compiled/verdict.csv.gz')[0];assert verdict['failures']=='0'
        for metric,value in verdict.items():add(run,phase,metric,'compiled',value,'count','compiled/verdict.csv.gz')
        if phase=='counterexample':
            assert verdict==dict(trials='1',publications='2',delayed_removals='1',lost_registrations='2',observations='7',source_calls='10',denials='1',failures='0')
        elif phase=='pilot':
            assert verdict==dict(trials='8',publications='16',delayed_removals='8',lost_registrations='0',observations='49',source_calls='128',denials='0',failures='0')
        elif phase=='fixed':
            assert verdict==dict(trials='8',publications='16',delayed_removals='8',lost_registrations='0',current_removals='1',observations='50',source_calls='128',denials='1',failures='0')
        elif phase=='rollback':
            assert verdict==dict(trials='8',cancellations='16',inverse_refusals='8',publication_validation_aborts='8',publications='8',observations='97',source_calls='112',denials='256',unsafe_reopens='0',failures='0')
            cases=table(run,'compiled/cases.csv.gz')
            for row in cases:
                if row['stage']=='unrepresentable_inverse_keeps_writer_reserved':assert row['phase']=='1' and row['closed']=='1' and int(row['generation'])%2==1
                if row['stage']=='fresh_layout_publication_after_cancelled_attempt':
                    assert row['phase']=='3' and row['closed']=='0'
                    assert all(row['old_'+f]==row['new_'+f] for f in ('t0','v0','t1','v1','t2','v2'))
        else:
            assert verdict==dict(trials='8',runtime_publications='8',source_calls='104',migration_cancellations='12',denials='128',observations='81',failures='0')
        if phase in ('counterexample','pilot','fixed'):
            records=table(run,'compiled/registrations.csv.gz');identities.extend(dict(phase=phase,**r) for r in records)
            cases=table(run,'compiled/cases.csv.gz');assert len(cases)==int(verdict['observations'])*3
            for trial in range(int(verdict['trials'])):
                def stage(name):return sorted((r for r in cases if int(r['trial'])==trial and r['stage']==name),key=lambda r:int(r['slot']))
                before=stage('same_compiled_version_published_with_fresh_registrations');after=stage('delayed_old_registration_removed')
                assert len(before)==len(after)==3
                for a,z in zip(before,after):
                    assert all(a[k]==z[k] for k in a if k.startswith(('old_','new_')) or k in ('reserved','calls','returned'))
                    assert z['binding']==('0' if phase=='counterexample' else '1') and z['closed']=='1'
                identity=next(r for r in records if r['trial']==str(trial) and r['stage']=='delayed_old_registration_removed')
                assert identity['old_state']=='4' and identity['current_state']=='2'
                if phase=='counterexample':
                    assert identity['cell0_owner']==identity['cell1_owner']=='0'
                    assert all(identity[k]=='0' for k in ('old_identity','current_identity','binding_identity','cell0_identity','cell1_identity'))
                else:
                    assert 0<int(identity['old_identity'])<int(identity['current_identity'])
                    assert int(identity['old_identity'])%2==int(identity['current_identity'])%2==1
                    assert all(identity[k]==identity['current_identity'] for k in ('binding_identity','cell0_identity','cell1_identity'))
                    assert identity['cell0_owner']==identity['cell1_owner']=='1'
                    assert all(r['first']==r['second']=='1' for r in stage('fresh_min_and_max_still_execute'))
            if phase=='fixed':
                final=next(r for r in records if r['stage']=='current_registration_removed_and_admission_stays_closed')
                assert all(final[k]=='0' for k in ('binding_identity','cell0_identity','cell1_identity','cell0_owner','cell1_owner'))
                assert final['current_state']=='4'
            if phase in ('counterexample','fixed'):
                for name in ('cases','storage'):(out/('registrations-'+phase+'-'+name+'.csv')).write_text(read(run,'compiled/'+name+'.csv.gz'))
        admission=table(run,'compiled/admission.csv.gz')[0];assert admission['error']=='0' and admission['programs']==('4' if phase=='handover' else '2')
        for metric,value in admission.items():add(run,'admission',metric,phase,value,'','compiled/admission.csv.gz')
        for path in sorted((run/'compiled').glob('*-verifier.log.gz')):
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',read(run,str(path.relative_to(run))));assert match
            for metric,value in zip(('processed_instructions','instruction_limit'),match.groups()):add(run,'verifier',metric,phase+':'+path.name,value,'instructions',path.relative_to(run))
        context=json.loads(read(run,'context.json.gz'));add(run,'context','image_sha256',phase,context['image_sha256'],'sha256','context.json.gz')
    for mode in ('native','compiled'):
        rows=table(args.run,mode+'/timings.csv.gz');assert len(rows)==8;times.extend(dict(mode=mode,**r) for r in rows)
        values=[int(r['delayed_removal_ns']) for r in rows]
        for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):add(args.run,'timing',statistic,mode+':delayed_removal_ns',value,'ns',mode+'/timings.csv.gz')
    def write(name,rows):
        with (out/name).open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    write('registrations.csv',keys);write('registrations-identities.csv',identities);write('registrations-timings.csv',times)
    for path in out.glob('registrations*.csv'):assert path.stat().st_size<=1000000
    print(len(keys),'key rows; delayed old removal preserves both fresh registrations and binding; current removal and regressions match')


if __name__=='__main__':main()
