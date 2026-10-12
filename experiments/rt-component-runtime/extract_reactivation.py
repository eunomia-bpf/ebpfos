#!/usr/bin/env python3
"""Check absent-domain inspection and reactivation with retained Linux state."""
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
    parser.add_argument('--rollback',type=Path,required=True)
    parser.add_argument('--handover',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();out=args.out;out.mkdir(exist_ok=True);keys=[];scans=[];times=[]
    def read(run,name):return gzip.decompress((run/name).read_bytes()).decode()
    def table(run,name):return list(csv.DictReader(io.StringIO(read(run,name))))
    def add(run,phase,metric,subject,value,unit,raw):
        keys.append(dict(run=run.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(run/raw)))
    for run,phase in ((args.before,'before'),(args.run,'fixed'),(args.rollback,'rollback'),(args.handover,'handover')):
        names=['cases','storage','verdict']+([] if phase=='handover' else ['transactions'])+(['reactivation'] if phase in ('before','fixed') else [])
        for name in names:assert read(run,'native/'+name+'.csv.gz')==read(run,'compiled/'+name+'.csv.gz'),(run,name)
        verdict=table(run,'compiled/verdict.csv.gz')[0];assert verdict['failures']=='0'
        for metric,value in verdict.items():add(run,phase,metric,'compiled',value,'count','compiled/verdict.csv.gz')
        if phase=='before':
            assert verdict==dict(trials='1',removals='1',reactivations='0',blocked_holders='0',stale_zero_refusals='0',partial_rollbacks='0',unavailable_reactivations='1',observations='5',source_calls='4',denials='8',failures='0')
        elif phase=='fixed':
            assert verdict==dict(trials='8',removals='8',reactivations='8',blocked_holders='8',stale_zero_refusals='8',partial_rollbacks='8',unavailable_reactivations='0',observations='57',source_calls='80',denials='128',failures='0')
        elif phase=='rollback':
            assert verdict==dict(trials='8',cancellations='16',inverse_refusals='8',publication_validation_aborts='8',publications='8',observations='97',source_calls='112',denials='256',unsafe_reopens='0',failures='0')
        else:
            assert verdict==dict(trials='8',runtime_publications='8',source_calls='104',migration_cancellations='12',denials='128',observations='81',failures='0')
        if phase in ('before','fixed'):
            records=table(run,'compiled/reactivation.csv.gz');scans.extend(dict(phase=phase,**r) for r in records)
            cases=table(run,'compiled/cases.csv.gz');assert len(cases)==int(verdict['observations'])*3
            for trial in range(int(verdict['trials'])):
                def stage(name):return sorted((r for r in cases if int(r['trial'])==trial and r['stage']==name),key=lambda r:int(r['slot']))
                removed=stage('entries_removed_owned_source_data_retained');assert len(removed)==3
                assert all(r['binding']=='0' and r['closed']=='1' for r in removed)
                check_names=['prepared_entries_cannot_reactivate_after_removal'] if phase=='before' else ['absent_domain_blocks_different_version_pending_record','changed_zero_scan_cannot_reactivate','partial_reactivation_reversed_to_absent_entries','typed_entries_reactivated_with_fresh_identity']
                for name in check_names:
                    rows=stage(name);assert len(rows)==3
                    for a,z in zip(removed,rows):
                        assert all(a[k]==z[k] for k in a if k.startswith(('old_','new_')) or k in ('reserved','calls','returned'))
                        assert z['binding']==('1' if name=='typed_entries_reactivated_with_fresh_identity' else '0')
                        assert z['closed']==('0' if name=='typed_entries_reactivated_with_fresh_identity' else '1')
                if phase=='before':assert all(r['result']=='-22' for r in stage(check_names[0]))
                else:
                    def detail(name):return next(r for r in records if r['trial']==str(trial) and r['stage']==name)
                    busy=detail(check_names[0]);assert busy['retiring']=='0' and busy['scan_finished']=='1' and busy['scan_remaining']=='0' and busy['scan_blockers']=='1'
                    pending=stage(check_names[0])[2];assert pending['record_version']=='2' and pending['holders']=='4'
                    stale=detail(check_names[1]);assert stale['scan_blockers']=='0' and stale['scan_finished']=='1'
                    assert int(stale['scan_generation'])<int(stage(check_names[1])[0]['generation'])
                    partial=detail(check_names[2]);assert partial['journal_state']=='3' and partial['binding_identity']==partial['cell0_identity']==partial['cell1_identity']=='0'
                    active=detail(check_names[3]);assert int(active['binding_identity'])>0
                    assert active['binding_identity']==active['cell0_identity']==active['cell1_identity']
                    assert all(r['first']==r['second']=='1' for r in stage('current_min_and_max_use_retained_state_after_reactivation'))
            for name in ('cases','storage'):(out/('reactivation-'+phase+'-'+name+'.csv')).write_text(read(run,'compiled/'+name+'.csv.gz'))
        admission=table(run,'compiled/admission.csv.gz')[0];assert admission['error']=='0' and admission['programs']==('4' if phase=='handover' else '2')
        for metric,value in admission.items():add(run,'admission',metric,phase,value,'','compiled/admission.csv.gz')
        for path in sorted((run/'compiled').glob('*-verifier.log.gz')):
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',read(run,str(path.relative_to(run))));assert match
            for metric,value in zip(('processed_instructions','instruction_limit'),match.groups()):add(run,'verifier',metric,phase+':'+path.name,value,'instructions',path.relative_to(run))
        context=json.loads(read(run,'context.json.gz'));add(run,'context','image_sha256',phase,context['image_sha256'],'sha256','context.json.gz')
    failed=args.run.parent/'rt-reactivation-20261012-02'
    if (failed/'failure.log.gz').exists():
        add(failed,'attempt','failure','runner',read(failed,'failure.log.gz').strip().splitlines()[-1],'','failure.log.gz')
        prior=table(failed,'native/verdict.csv.gz')[0];assert prior['failures']=='8' and prior['reactivations']=='8'
        for metric,value in prior.items():add(failed,'attempt',metric,'native_only_diagnostic',value,'count','native/verdict.csv.gz')
        assert not (failed/'compiled/verdict.csv.gz').exists()
        add(failed,'attempt','compiled_guest_executed','diagnostic',0,'boolean','failure.log.gz')
    restore_failure=args.run.parent/'rt-reactivation-20261012-05'
    if (restore_failure/'failure.log.gz').exists():
        failure=read(restore_failure,'failure.log.gz');assert 'missing compiler identity' in failure
        add(restore_failure,'attempt','failure','restore_compiler',failure.strip().splitlines()[-1],'','failure.log.gz')
        assert not (restore_failure/'native/verdict.csv.gz').exists() and not (restore_failure/'compiled/verdict.csv.gz').exists()
        add(restore_failure,'attempt','guests_executed','restoration_failure',0,'count','failure.log.gz')
    for mode in ('native','compiled'):
        rows=table(args.run,mode+'/timings.csv.gz');assert len(rows)==8;times.extend(dict(mode=mode,**r) for r in rows)
        values=[int(r['activation_ns']) for r in rows]
        for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):add(args.run,'timing',statistic,mode+':activation_ns',value,'ns',mode+'/timings.csv.gz')
    def write(name,rows):
        with (out/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    write('reactivation.csv',keys);write('reactivation-scans.csv',scans);write('reactivation-timings.csv',times)
    for path in out.glob('reactivation*.csv'):assert path.stat().st_size<=1000000
    print(len(keys),'key rows; reactivation preserves current data; all-version holders, stale scans and partial publication refuse; regressions match')


if __name__=='__main__':main()
