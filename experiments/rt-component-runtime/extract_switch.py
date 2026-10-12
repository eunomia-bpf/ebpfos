#!/usr/bin/env python3
"""Extract real resident-graph publication, complete state and boundary timing evidence."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import statistics


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--effects',action='store_true',help='extract export-registration journal workload')
    parser.add_argument('--regression',type=Path,help='existing resident-publication workload rerun')
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();run=args.run;out=args.out
    def read(root,name):return gzip.decompress((root/name).read_bytes()).decode()
    native=read(run,'native/cases.csv.gz');compiled=read(run,'compiled/cases.csv.gz');assert native==compiled
    cases=list(csv.DictReader(io.StringIO(compiled)));assert len(cases)==(552 if args.effects else 384)
    verdict=next(csv.DictReader(io.StringIO(read(run,'compiled/verdict.csv.gz'))))
    assert verdict==next(csv.DictReader(io.StringIO(read(run,'native/verdict.csv.gz'))))
    assert verdict==dict(trials='8',publications='8',snapshots='552' if args.effects else '384',source_calls='80',denied_entries='265' if args.effects else '136',
                         busy_refusals='16',stale_refusals='8',benchmark_source_calls='2097152',failures='0')
    rows=[]
    def add(root,phase,metric,subject,value,unit,raw):
        rows.append(dict(run=root.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(root/raw)))
    for metric,value in verdict.items():add(run,'differential',metric,'resident_graph_publication',value,'count','compiled/verdict.csv.gz')
    add(run,'differential','differences','complete_records_and_linux_state',0,'count','compiled/cases.csv.gz')
    journal_rows=[];rollback_timings=[]
    if args.effects:
        for name in ('effect-verdict.csv.gz','journals.csv.gz'):
            assert read(run,'native/'+name)==read(run,'compiled/'+name),name
        effects=next(csv.DictReader(io.StringIO(read(run,'compiled/effect-verdict.csv.gz'))))
        assert effects==dict(initial_registrations='2',rebound_registrations='16',rollbacks='16',partial_rollbacks='8',
                             superseded_removals='8',current_removals='1',failures='0')
        for metric,value in effects.items():add(run,'export_effects',metric,'compiled_journal',value,'count','compiled/effect-verdict.csv.gz')
        journal_text=read(run,'compiled/journals.csv.gz')
        journal_rows=list(csv.DictReader(io.StringIO(journal_text)));assert len(journal_rows)==2992
        add(run,'differential','differences','complete_registration_journals',0,'count','compiled/journals.csv.gz')
        add(run,'export_effects','journal_observations','all_eight_reserved_records',len(journal_rows),'count','compiled/journals.csv.gz')
        for stage,first_state in (('stale_first_inverse_aborted','0'),('stale_second_inverse_aborted','3')):
            selected=[r for r in journal_rows if r['stage']==stage and r['record']=='0' and r['version']==str(2-int(r['trial'])%2)]
            assert len(selected)==8
            assert all(r['state']=='3' and r['applied']=='0' and r['record_state']==first_state and r['result']=='-116' for r in selected)
        for row in journal_rows:
            if row['stage'] in ('current_exports_removed','removed_entry_stays_closed'):
                assert row['cell_owner']=='0' and row['cell_target']=='0'
        for mode in ('native','compiled'):
            data=list(csv.DictReader(io.StringIO(read(run,mode+'/rollback-timings.csv.gz'))));assert len(data)==16
            rollback_timings.extend(dict(mode=mode,**r) for r in data)
            for position in ('0','1'):
                values=[int(r['elapsed_ns']) for r in data if r['stale_record']==position];assert len(values)==8
                assert all(r['reversed_records']==r['stale_record'] for r in data)
                for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):
                    add(run,'test_rollback_timing',statistic,mode+':stale_record='+position,value,'ns',mode+'/rollback-timings.csv.gz')

    admission=next(csv.DictReader(io.StringIO(read(run,'compiled/admission.csv.gz'))))
    assert admission['error']=='0' and admission['programs']=='3'
    for metric,value in admission.items():add(run,'admission',metric,'complete_closures',value,'','compiled/admission.csv.gz')
    for path in sorted((run/'compiled').glob('*-verifier.log.gz')):
        text=gzip.decompress(path.read_bytes()).decode();match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert match
        for metric,value in zip(('processed_instructions','instruction_budget'),match.groups()):
            add(run,'verifier',metric,path.name.removesuffix('-verifier.log.gz'),value,'instructions',path.relative_to(run))
    exports=list(csv.DictReader(io.StringIO(read(run,'compiled/export.csv.gz'))));assert len(exports)==4
    for export in exports:
        subject='v'+export['version']+':'+export['member']
        for metric,value in export.items():
            if metric not in ('version','member'):add(run,'loaded_code',metric,subject,value,'count','compiled/export.csv.gz')
    text_bytes=[]
    for version in (1,2):
        text=read(run,f'v{version}-disassembly.log.gz')
        instructions=re.findall(r'^\s+\d+:\s+((?:[a-f0-9]{2} ){7}[a-f0-9]{2})',text,re.M)
        data=bytes.fromhex(' '.join(instructions));text_bytes.append(data)
        add(run,'provider_code','instruction_words',f'v{version}',len(instructions),'count',f'v{version}-disassembly.log.gz')
        add(run,'provider_code','instruction_digest',f'v{version}',hashlib.sha256(data).hexdigest(),'sha256',f'v{version}-disassembly.log.gz')
    assert text_bytes[0]!=text_bytes[1]
    add(run,'provider_code','different_emitted_instructions','two_versions',1,'boolean','v2-disassembly.log.gz')
    ir=read(run,'caller.ll.gz')
    def body(name):
        match=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',ir,re.M|re.S)
        assert match,name
        return match.group(1)
    entry=body('rt_switch_benchmark')
    assert len(re.findall(r'call[^\n]*@rt_bench_v[12]\(',entry))==4
    assert not re.search(r'call[^\n]*@v[12]_minmax_running_min\(',entry)
    for version in (1,2):
        loop=body(f'rt_bench_v{version}')
        assert len(re.findall(r'call[^\n]*@v'+str(version)+r'_minmax_running_min\(',loop))==1
        assert not re.search(r'call[^\n]*@ebpfos_(execution|link|drain|effect)',loop)
        add(run,'ordinary_call_structure','runtime_calls_in_loop',f'v{version}',0,'count','caller.ll.gz')
    add(run,'ordinary_call_structure','shared_benchmark_subprogram_calls','raw_and_managed_entry',4,'count','caller.ll.gz')
    timings=[]
    for mode in ('native','compiled'):
        data=list(csv.DictReader(io.StringIO(read(run,mode+'/timings.csv.gz'))));assert len(data)==8
        timings.extend(dict(mode=mode,**row) for row in data)
        for metric in ('close_ns','release_join_scan_ns','publication_ns','request_to_publication_ns'):
            values=[int(row[metric]) for row in data]
            for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):
                add(run,'test_publication_timing',statistic,mode+':'+metric,value,'ns',mode+'/timings.csv.gz')
    ordinary=[];abstract=[]
    for mode in ('native','compiled'):
        data=list(csv.DictReader(io.StringIO(read(run,mode+'/ordinary.csv.gz'))));assert len(data)==16
        states=[{k:v for k,v in row.items() if k!='elapsed_ns'} for row in data];abstract.append(states)
        for row in data:
            assert row['invocations']=='32' and row['source_calls']=='131072' and row['calls']=='4096'
            ordinary.append(dict(mode=mode,**row,ns_per_source_call=int(row['elapsed_ns'])/int(row['source_calls'])))
        for version in ('1','2'):
            for managed in ('0','1'):
                values=[int(row['elapsed_ns'])/int(row['source_calls']) for row in data if row['version']==version and row['managed']==managed]
                assert len(values)==4
                for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):
                    add(run,'amortized_batch_timing',statistic,f'{mode}:v{version}:managed={managed}',value,'ns/source_call',mode+'/ordinary.csv.gz')
    assert abstract[0]==abstract[1]
    add(run,'differential','differences','benchmark_final_state',0,'count','compiled/ordinary.csv.gz')
    prefix,last=run.name.rsplit('-',1)
    for number in range(1,int(last)):
        prior=run.parent/(prefix+f'-{number:02d}')
        if not prior.exists():continue
        for mode in ('native','compiled'):
            if (prior/mode/'verdict.csv.gz').exists():
                values=next(csv.DictReader(io.StringIO(read(prior,mode+'/verdict.csv.gz'))))
                for metric,value in values.items():add(prior,'attempt',metric,mode,value,'count',mode+'/verdict.csv.gz')
        if (prior/'compiled/admission.csv.gz').exists():
            values=next(csv.DictReader(io.StringIO(read(prior,'compiled/admission.csv.gz'))))
            for metric,value in values.items():add(prior,'attempt',metric,'compiled_load',value,'','compiled/admission.csv.gz')
            for path in sorted((prior/'compiled').glob('*-verifier.log.gz')):
                text=gzip.decompress(path.read_bytes()).decode()
                add(prior,'attempt','captured_log_bytes',path.name,len(text),'bytes',path.relative_to(prior))
                match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text)
                if match:add(prior,'attempt','processed_instructions',path.name,match.group(1),'instructions',path.relative_to(prior))
        if (prior/'switch.o.gz').exists():
            same=gzip.decompress((prior/'switch.o.gz').read_bytes())==gzip.decompress((run/'switch.o.gz').read_bytes())
            add(prior,'attempt','same_object_as_final','prepared_closure',int(same),'boolean','switch.o.gz')
        if (prior/'failure.log.gz').exists():add(prior,'attempt','failure','runner',read(prior,'failure.log.gz').strip().splitlines()[-1],'','failure.log.gz')
        if not args.effects and (prior/'compiled-diagnostic/control.rc.gz').exists() and (prior/'compiled-diagnostic/rt_switch_worker-verifier.log.gz').exists():
            add(prior,'diagnostic','controller_rc','unchanged_worker',read(prior,'compiled-diagnostic/control.rc.gz').strip(),'','compiled-diagnostic/control.rc.gz')
            path=prior/'compiled-diagnostic/rt_switch_worker-verifier.log.gz'
            text=gzip.decompress(path.read_bytes()).decode()
            add(prior,'diagnostic','captured_log_bytes','unchanged_worker',len(text),'bytes',path.relative_to(prior))
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert match
            add(prior,'diagnostic','processed_instructions','unchanged_worker',match.group(1),'instructions',path.relative_to(prior))
    if args.effects:
        for number in range(1,int(last)):
            prior=run.parent/(prefix+f'-{number:02d}')
            if not prior.exists():continue
            if (prior/'native/effect-verdict.csv.gz').exists():
                for metric,value in next(csv.DictReader(io.StringIO(read(prior,'native/effect-verdict.csv.gz')))).items():
                    add(prior,'attempt_export_effects',metric,'native',value,'count','native/effect-verdict.csv.gz')
            path=prior/'compiled-diagnostic/rt_switch_control-verifier.log.gz'
            if path.exists():
                text=gzip.decompress(path.read_bytes()).decode()
                match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert match
                add(prior,'diagnostic','processed_instructions','same_control_object',match.group(1),'instructions',path.relative_to(prior))
                failure=[line for line in text.splitlines() if 'unbounded memory access' in line or 'invalid mem access' in line][-1]
                add(prior,'diagnostic','failure','same_control_object',failure,'','compiled-diagnostic/rt_switch_control-verifier.log.gz')
    if args.regression:
        root=args.regression
        assert read(root,'native/cases.csv.gz')==read(root,'compiled/cases.csv.gz')
        values=next(csv.DictReader(io.StringIO(read(root,'compiled/verdict.csv.gz'))))
        assert values==next(csv.DictReader(io.StringIO(read(root,'native/verdict.csv.gz'))))
        assert values==dict(trials='8',publications='8',snapshots='384',source_calls='80',denied_entries='136',
                            busy_refusals='16',stale_refusals='8',benchmark_source_calls='2097152',failures='0')
        for metric,value in values.items():add(root,'regression',metric,'resident_publication_without_journal',value,'count','compiled/verdict.csv.gz')
        values=next(csv.DictReader(io.StringIO(read(root,'compiled/admission.csv.gz'))));assert values['error']=='0'
        for metric,value in values.items():add(root,'regression_admission',metric,'complete_closures',value,'','compiled/admission.csv.gz')
    context=json.loads(read(run,'context.json.gz'));add(run,'context','image_sha256','l1',context['image_sha256'],'sha256','context.json.gz')
    out.mkdir(exist_ok=True)
    stem='effects' if args.effects else 'switch'
    for name,fields,data in [(stem+'.csv',('run','phase','metric','subject','value','unit','raw'),rows),
                             (stem+'-timings.csv',('mode','trial','close_ns','release_join_scan_ns','publication_ns','request_to_publication_ns'),timings),
                             (stem+'-ordinary.csv',('mode','trial','version','managed','invocations','source_calls','elapsed_ns','returned','calls','t0','v0','t1','v1','t2','v2','ns_per_source_call'),ordinary)]:
        with (out/name).open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(data)
    (out/(stem+'-cases.csv')).write_text(compiled)
    if args.effects:
        (out/'effects-journals.csv').write_text(journal_text)
        with (out/'effects-rollback-timings.csv').open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=('mode','trial','stale_record','elapsed_ns','reversed_records'),lineterminator='\n')
            writer.writeheader();writer.writerows(rollback_timings)
    names=[stem+suffix for suffix in ('.csv','-cases.csv','-timings.csv','-ordinary.csv')]
    if args.effects:names+=['effects-journals.csv','effects-rollback-timings.csv']
    for name in names:assert (out/name).stat().st_size<=1000000
    print(len(cases),'matching snapshots;',len(journal_rows),'journal rows;',len(rows),'key rows;',len(ordinary),'batch timing samples')


if __name__=='__main__':main()
