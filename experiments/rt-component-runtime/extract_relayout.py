#!/usr/bin/env python3
"""Check BTF address relocation against original Linux and extract KVM data."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--recovery',type=Path,required=True)
    parser.add_argument('--regression',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();out=args.out;root=args.run;recovery=args.recovery;regression=args.regression
    subprocess.check_call([sys.executable,str(Path(__file__).with_name('extract_layout.py')),'--run',str(root),'--out',str(out),'--stem','prefix'])
    def read(run,name):return gzip.decompress((run/name).read_bytes()).decode()
    def table(run,name):return list(csv.DictReader(io.StringIO(read(run,name))))
    keys=list(csv.DictReader((out/'prefix.csv').open()))
    def add(run,phase,metric,subject,value,unit,raw):
        keys.append(dict(run=run.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(run/raw)))
    for run in (root,recovery):
        report=json.loads(read(run,'append.json.gz'))
        assert report['old_size']==24 and report['new_size']==32 and report['placement']=='prefix'
        assert report['added_offset']==0 and report['retained_field_displacement']==8 and report['argument_users']==3
        changes=report['address_changes'];assert len(changes)==report['source_memory_instructions_changed']==37
        assert {r['function'] for r in changes}=={'minmax_running_min','minmax_running_max','minmax_subwin_update'}
        assert all(r['argument']==0 and r['field']=='s' and r['new_offset']==r['old_offset']+8 and r['bytes'] in (4,8)
                   and 0<=r['old_offset'] and r['old_offset']+r['bytes']<=24 for r in changes)
        context=json.loads(read(run,'context.json.gz'));assert context['prefix_layout'] is True
        assert context['native_oracle']=='original selected Linux record/algorithm with native-only member copying'
        native=json.loads(read(run,'v2-native-names.log.gz').splitlines()[0]);assert native['argv'][-1]=='oracle_' and Path(native['argv'][1]).name=='source.bc'
        add(run,'oracle','original_linux_algorithm','new_layout_native_calls',1,'boolean','v2-native-names.log.gz')
        for case,message in (('escape','pointer escape requires reference migration'),
                             ('dynamic','dynamic or mixed pointer requires another relayout policy'),
                             ('unclosed','unclosed object call requires another relayout policy')):
            log=read(run,'refusal-'+case+'.log.gz');assert json.loads(log.splitlines()[0])['rc']==1 and message in log
            add(run,'source_relayout','unsupported_user_refused',case,1,'boolean','refusal-'+case+'.log.gz')
    for run,phase in ((recovery,'prefix_recovery'),(regression,'tail_regression')):
        for name in ('cases.csv','storage.csv','verdict.csv'):
            assert read(run,'native/'+name+'.gz')==read(run,'compiled/'+name+'.gz'),(run,name)
        verdict=table(run,'compiled/verdict.csv.gz')[0]
        if run==recovery:
            assert verdict==dict(trials='8',cancellations='8',inverse_refusals='8',publication_validation_aborts='8',publications='8',observations='81',source_calls='112',denials='192',unsafe_reopens='0',failures='0')
            cases=table(run,'compiled/cases.csv.gz');assert len(cases)==243
            def stage(trial,name):return sorted((r for r in cases if int(r['trial'])==trial and r['stage']==name),key=lambda r:int(r['slot']))
            for trial in range(8):
                before=stage(trial,'post_drain_current_objects');after=stage(trial,'cancellation_reverses_export_before_writer_release')
                prefix='old_' if trial%2==0 else 'new_'
                for a,z in zip(before,after):
                    assert z['phase']=='2' and z['closed']=='1' and int(z['generation'])%2==0
                    assert all(a[k]==z[k] for k in a if k.startswith(prefix) or k in ('reserved','calls','returned'))
                assert all(r['phase']=='1' and r['closed']=='1' and int(r['generation'])%2==1 for r in stage(trial,'unrepresentable_inverse_keeps_writer_reserved'))
                published=stage(trial,'fresh_layout_publication_after_cancelled_attempt')
                assert all(r['completed']=='3' and r['phase']=='3' and r['reserved']=='0' for r in published)
                assert all(all(r['old_'+field]==r['new_'+field] for field in ('t0','v0','t1','v1','t2','v2')) for r in published)
                assert all(r['first']==r['second']==str(2-trial%2) for r in stage(trial,'new_graph_calls_after_recovery'))
            for name in ('cases','storage'):(out/('prefix-recovery-'+name+'.csv')).write_text(read(run,'compiled/'+name+'.csv.gz'))
        else:
            assert verdict==dict(trials='8',publications='8',observations='97',source_calls='112',copy_and_publication_aborts='16',inverse_refusals='4',denials='256',failures='0')
            report=json.loads(read(run,'append.json.gz'));assert report['placement']=='tail' and report['source_memory_instructions_changed']==0 and report['address_changes']==[]
        for metric,value in verdict.items():add(run,phase,metric,'compiled_transaction',value,'count','compiled/verdict.csv.gz')
        admission=table(run,'compiled/admission.csv.gz')[0];assert admission['error']=='0' and admission['programs']=='2'
        for metric,value in admission.items():add(run,'admission',metric,phase,value,'','compiled/admission.csv.gz')
        for path in sorted((run/'compiled').glob('*-verifier.log.gz')):
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',read(run,str(path.relative_to(run))));assert match
            for metric,value in zip(('processed_instructions','instruction_limit'),match.groups()):add(run,'verifier',metric,phase+':'+path.name.removesuffix('-verifier.log.gz'),value,'instructions',path.relative_to(run))
    timings=[]
    for mode in ('native','compiled'):
        data=table(recovery,mode+'/timings.csv.gz');assert len(data)==8;timings.extend(dict(mode=mode,**r) for r in data)
        for metric in ('cancellation_ns','publication_ns'):
            values=[int(r[metric]) for r in data]
            for statistic,value in zip(('min','median','max'),(min(values),statistics.median(values),max(values))):add(recovery,'timing',statistic,mode+':'+metric,value,'ns',mode+'/timings.csv.gz')
    def write(name,data):
        with (out/name).open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
    write('prefix.csv',keys);write('prefix-addresses.csv',json.loads(read(root,'append.json.gz'))['address_changes']);write('prefix-recovery-timings.csv',timings)
    for path in out.glob('prefix*.csv'):assert path.stat().st_size<=1000000
    print(len(keys),'key rows; 37 relocated accesses; original-Linux prefix and tail differentials match')


if __name__=='__main__':main()
