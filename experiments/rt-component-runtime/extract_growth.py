#!/usr/bin/env python3
"""Check live sample growth, allocation lifetimes and packed access widths and recovery in KVM."""
import argparse
import collections
import csv
import gzip
import io
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tarfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--recovery',type=Path,required=True)
    parser.add_argument('--regression',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args();out=args.out;root=args.run;recovery=args.recovery
    subprocess.check_call([sys.executable,str(Path(__file__).with_name('extract_layout.py')),'--run',str(root),'--out',str(out),'--stem','growth'])
    def read(run,name):return gzip.decompress((run/name).read_bytes()).decode()
    def table(run,name):return list(csv.DictReader(io.StringIO(read(run,name))))
    keys=list(csv.DictReader((out/'growth.csv').open()))
    def add(run,phase,metric,subject,value,unit,raw):
        keys.append(dict(run=run.name,phase=phase,metric=metric,subject=subject,value=value,unit=unit,raw=str(run/raw)))
    accesses=[]
    for run in (root,recovery):
        report=json.loads(read(run,'append.json.gz'));assert report['roots']==6 and report['memory_accesses']==51 and report['packed_permutations']==29 and report['debug_fragments']==8
        assert report['old_size']==24 and report['new_size']==56
        allocations=report['allocations'];assert len(allocations)==2
        assert all(a['old_size']==8 and a['new_size']==16 and a['alignment']==8 and a['lifetimes']==2 for a in allocations)
        for allocation in allocations:
            for metric in ('old_size','new_size','alignment','lifetimes'):
                add(run,'local_allocation',metric,allocation['function'],allocation[metric],'bytes' if metric!='lifetimes' else 'count','append.json.gz')
        rows=report['accesses'];assert len(rows)==51 and sum(r['packed_permutation'] for r in rows)==29
        assert sum(r['root']=='local' for r in rows)==8
        for row in rows:
            fields=row['fields'];assert row['bytes'] in (4,8)
            for offset in ('old_offset','new_offset'):
                spans=sorted((f[offset],f[offset]+f['bytes']) for f in fields)
                assert spans[0][0]==row[offset] and spans[-1][1]==row[offset]+row['bytes']
                assert all(a[1]==z[0] for a,z in zip(spans,spans[1:]))
            if row['packed_permutation']:assert row['bytes']==8 and len(fields)==2 and all(f['bytes']==4 for f in fields)
        # The output IR, independently of the mapping report, must retain every
        # source load/store width. This catches replacing a wide access with
        # two field accesses during source relayout.
        old=gzip.decompress((run/'source.bc.gz').read_bytes())
        with tarfile.open(run/'work.tar.gz','r:gz') as archive:new=archive.extractfile('work/new-source.bc').read()
        counts=[]
        for bitcode in (old,new):
            ir=subprocess.check_output(['llvm-dis-18','-o','-','-'],input=bitcode).decode().split('!llvm.dbg.cu')[0]
            counts.append(collections.Counter(re.findall(r'\b(load|store) (?:atomic |volatile )?i(\d+)\b',ir)))
        assert counts[0]==counts[1] and sum(counts[0].values())==51
        old_ir=subprocess.check_output(['llvm-dis-18','-o','-','-'],input=old).decode()
        new_ir=subprocess.check_output(['llvm-dis-18','-o','-','-'],input=new).decode()
        assert len(re.findall(r'alloca \[16 x i8\]',new_ir))==2
        assert len(re.findall(r'call void @llvm.lifetime.(?:start|end).p0\(i64 16,',new_ir))==4
        assert len(re.findall(r'call void @llvm.lifetime.(?:start|end).p0\(i64 8,',old_ir))==4
        sample=[r for r in rows if r['type']=='minmax_sample'];assert sample
        parent=[r for r in rows if r['type']=='minmax']
        for row in parent:
            for f in row['fields']:
                index=int(re.search(r'\[(\d+)\]',f['path'])[1])
                assert f['new_offset']==8+16*index+(4 if f['path'].endswith('.t') else 0)
        add(run,'array_layout','old_stride','sample',8,'bytes','append.json.gz')
        add(run,'array_layout','new_stride','sample',16,'bytes','append.json.gz')
        add(run,'source_relayout','load_store_widths_retained','original_vs_evolved_ir',51,'instructions','work.tar.gz')
        migration=json.loads(read(run,'migration.json.gz'));assert migration['converted_leaves']==6 and migration['copied']==0
        context=json.loads(read(run,'context.json.gz'));assert context['reorder_layout'] is True and context['grow_samples'] is True
        command=json.loads(read(run,'v2-native-names.log.gz').splitlines()[0]);assert Path(command['argv'][1]).name=='source.bc' and command['argv'][-1]=='oracle_'
        for case,message in (('escape','pointer escape requires reference migration'),('dynamic','dynamic or mixed pointer requires another relayout policy'),('unclosed','unclosed object call requires another relayout policy')):
            log=read(run,'refusal-'+case+'.log.gz');assert json.loads(log.splitlines()[0])['rc']==1 and message in log
            add(run,'source_relayout','unsupported_user_refused',case,1,'boolean','refusal-'+case+'.log.gz')
        if run==root:
            accesses=[dict(**{k:v for k,v in row.items() if k!='fields'},fields=json.dumps(row['fields'],sort_keys=True)) for row in rows]
    for run,phase in ((recovery,'recovery'),(args.regression,'reorder_regression')):
        for name in ('cases.csv','storage.csv','verdict.csv'):assert read(run,'native/'+name+'.gz')==read(run,'compiled/'+name+'.gz'),(run,name)
        verdict=table(run,'compiled/verdict.csv.gz')[0]
        if run==recovery:
            assert verdict==dict(trials='8',cancellations='8',inverse_refusals='8',publication_validation_aborts='8',publications='8',observations='81',source_calls='112',denials='192',unsafe_reopens='0',failures='0')
            cases=table(run,'compiled/cases.csv.gz');assert len(cases)==243
            def stage(trial,name):return sorted((r for r in cases if int(r['trial'])==trial and r['stage']==name),key=lambda r:int(r['slot']))
            for trial in range(8):
                before=stage(trial,'post_drain_current_objects');after=stage(trial,'cancellation_reverses_export_before_writer_release');prefix='old_' if trial%2==0 else 'new_'
                for a,z in zip(before,after):
                    assert z['phase']=='2' and z['closed']=='1' and int(z['generation'])%2==0
                    assert all(a[k]==z[k] for k in a if k.startswith(prefix) or k in ('reserved','calls','returned'))
                assert all(r['phase']=='1' and r['closed']=='1' and int(r['generation'])%2==1 for r in stage(trial,'unrepresentable_inverse_keeps_writer_reserved'))
                for row in stage(trial,'fresh_layout_publication_after_cancelled_attempt'):
                    assert row['phase']=='3' and row['completed']=='3' and row['reserved']=='0'
                    assert all(row['old_'+field]==row['new_'+field] for field in ('t0','v0','t1','v1','t2','v2'))
            for name in ('cases','storage'):(out/('growth-recovery-'+name+'.csv')).write_text(read(run,'compiled/'+name+'.csv.gz'))
        else:
            assert verdict==dict(trials='8',publications='8',observations='97',source_calls='112',copy_and_publication_aborts='16',inverse_refusals='4',denials='256',failures='0')
        for metric,value in verdict.items():add(run,phase,metric,'compiled_transaction',value,'count','compiled/verdict.csv.gz')
        admission=table(run,'compiled/admission.csv.gz')[0];assert admission['error']=='0' and admission['programs']=='2'
        for metric,value in admission.items():add(run,'admission',metric,phase,value,'','compiled/admission.csv.gz')
        for path in sorted((run/'compiled').glob('*-verifier.log.gz')):
            match=re.search(r'processed (\d+) insns \(limit (\d+)\)',read(run,str(path.relative_to(run))));assert match
            for metric,value in zip(('processed_instructions','instruction_limit'),match.groups()):add(run,'verifier',metric,phase+':'+path.name.removesuffix('-verifier.log.gz'),value,'instructions',path.relative_to(run))
    times=[]
    for mode in ('native','compiled'):
        data=table(recovery,mode+'/timings.csv.gz');assert len(data)==8;times.extend(dict(mode=mode,**r) for r in data)
        for metric in ('cancellation_ns','publication_ns'):
            nums=[int(r[metric]) for r in data]
            for statistic,value in zip(('min','median','max'),(min(nums),statistics.median(nums),max(nums))):add(recovery,'timing',statistic,mode+':'+metric,value,'ns',mode+'/timings.csv.gz')
    def write(name,data):
        with (out/name).open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
    write('growth.csv',keys);write('growth-accesses.csv',accesses);write('growth-recovery-timings.csv',times)
    for path in out.glob('growth*.csv'):assert path.stat().st_size<=1000000
    print(len(keys),'key rows; 51 original memory widths retained; 29 packed permutations; all KVM histories match')


if __name__=='__main__':main()
