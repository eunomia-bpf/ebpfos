#!/usr/bin/env python3
"""Measure a compiler index check and exercise loop exhaustion through stock exceptions."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['null-plugin','bounds-before','bounds-plugin','loop-before','loop-after','bindings','btf','image','libbpf','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument("--array",action="store_true",help="Check an exact private byte array using constant-address dispatch")
    p.add_argument("--array-control",action="store_true",help="Execute valid and faulting array indices in the checked entry itself")
    a=p.parse_args()
    for name in ['work','out']:getattr(a,name).mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()))
    events=[]
    def run(label,argv):
        argv=list(map(str,argv));q=subprocess.run(argv,env=env,capture_output=True)
        events.append(dict(label=label,argv=argv,rc=q.returncode))
        (a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr))
        (a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(events).encode()))
        q.check_returncode()
        return q.stdout
    fixture=ROOT/'tools/componentizer/idioms/fixtures'
    if a.array_control:
        source=a.work/'array.bc'
        run('array-source',['clang-18','-target','bpf','-O1','-g','-DTYPED_CONTROL','-emit-llvm','-c',fixture/'checked_guard_cost.bpf.c','-o',source])
        files={}
        for label,scope in [('unsafe',''),('checked','index_control')]:
            output=a.work/(label+'.bc');obj=a.work/(label+'.o')
            result=json.loads(run(label+'-checks',['opt-18','-load-pass-plugin='+str(a.null_plugin.resolve()),
                '-load-pass-plugin='+str(a.bounds_plugin.resolve()),
                '-passes=ebpfos-check-scope<'+scope+'>,ebpfos-checked-global-words,verify',source,'-o',output]))
            assert result['typed_word_checks']==int(bool(scope)),result
            if scope:assert result['sites'][0]['failure']=='stock exception -ERANGE',result
            run(label+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',obj])
            (a.out/(label+'.bc.gz')).write_bytes(gzip.compress(output.read_bytes()))
            (a.out/(label+'.o.gz')).write_bytes(gzip.compress(obj.read_bytes()))
            files[label+'.o']=obj
        loader=a.work/'loader'
        run('loader-build',['cc','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),
            '-I'+str(ROOT/'kernel/tools/include'),fixture/'measure_checked_guards.c',
            a.libbpf,'-lelf','-lz','-lzstd','-o',loader]);files['loader']=loader
        sys.path.insert(0,str(ROOT))
        from runtime.link.pipeline import guest
        guest(a.work/'guest',a.out/'kvm',a.image.resolve(),files,
            '/loader --array-control /unsafe.o /checked.o > /output/controls.csv 2> /output/loader.log\necho $? > /output/rc\n',
            'array-control',memory_mib=2048,timeout_seconds=180,retire_staging=True)
        logs=a.out/'kvm/array-control'
        assert gzip.decompress((logs/'rc.gz').read_bytes()).strip()==b'0'
        rows=list(csv.DictReader(gzip.decompress((logs/'controls.csv.gz').read_bytes()).decode().splitlines()))
        assert len(rows)==12,rows
        result=dict(valid_indices=8,index_faults=4,unsafe_refusals=1,
            scope='KVM checked entry; global-subprogram timing SCC refusal retained separately; no stable-fix cost or whole-image gain')
        (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result));return
    files={}
    for label,flags in [('bounded',[]),('checked',['-DCHECKED_INDEX']),('null',['-DNULL_CONTROL']),('loop',['-DLOOP_CONTROL'])]:
        source=a.work/(label+'.bc')
        run(label+'-source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks',
            *flags,*(['-DTYPED_INDEX']if a.array else []),'-emit-llvm','-c',fixture/'checked_guard_cost.bpf.c','-o',source])
        bound=a.work/(label+'-bound.bc')
        run(label+'-bind',['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),
            '-passes=ebpfos-koperation-bindings,verify',source,'-o',bound])
        variants=[(label,a.bounds_plugin,'read_value','ebpfos-checked-global-words')]
        if label=='checked':variants.append(('unsafe-index',a.bounds_before,'read_value','ebpfos-checked-global-words'))
        if label=='null':variants=[('null-checked',a.null_plugin,'null_control','ebpfos-checked-null-uses'),
            ('unsafe-null',a.null_plugin,'','ebpfos-checked-null-uses')]
        if label=='loop':variants=[
            ('loop-terminal',a.loop_before,'loop_control','ebpfos-checked-loop-backedges'),
            ('loop-exception',a.loop_after,'loop_control','ebpfos-checked-loop-backedges')]
        for variant,plugin,function,passes in variants:
            output=a.work/(variant+'-final.bc');obj=a.work/(variant+'.o')
            scope=function if label!='bounded' else ''
            run(variant+'-checks',['opt-18','-load-pass-plugin='+str(a.null_plugin.resolve()),
                '-load-pass-plugin='+str(plugin.resolve()),
                '-passes=ebpfos-check-scope<'+scope+'>,'+passes+',verify',
                source if variant=='loop-exception' else bound,'-o',output])
            ir=run(variant+'-IR',['llvm-dis-18',output,'-o','-']).decode()
            if variant in ['loop-exception','null-checked']:
                assert 'call void @bpf_throw' in ir and '.ebpfos.exceptions' not in ir,variant
            if variant=='loop-terminal':assert '.ebpfos.exceptions' in ir
            run(variant+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',obj])
            (a.out/(variant+'.bc.gz')).write_bytes(gzip.compress(output.read_bytes()))
            (a.out/(variant+'.o.gz')).write_bytes(gzip.compress(obj.read_bytes()))
            files[variant+'.o']=obj
    loader=a.work/'loader'
    run('loader-build',['clang-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(ROOT/'kernel/tools/include'),fixture/'measure_checked_guards.c',
        a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',loader])
    files['loader']=loader
    sys.path.insert(0,str(ROOT));from runtime.link.pipeline import guest
    guest(a.work/'guest',a.out/'kvm',a.image.resolve(),files,
        '/bin/busybox timeout 120 /loader /bounded.o /checked.o /loop-terminal.o /loop-exception.o /null-checked.o /unsafe-index.o /unsafe-null.o > /output/samples.csv 2> /output/loader.log\necho $? > /output/rc\n',
        'guard-cost',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    logs=a.out/'kvm/guard-cost'
    assert gzip.decompress((logs/'rc.gz').read_bytes()).strip()==b'0'
    data=gzip.decompress((logs/'samples.csv.gz').read_bytes()).decode()
    rows=list(csv.DictReader(data.splitlines()))
    assert len([r for r in rows if r['kind']=='timing'])==1000
    copies=[]
    for copy in range(5):
        medians={arm:statistics.median(int(r['elapsed_ns'])/int(r['calls']) for r in rows
            if r['kind']=='timing' and int(r['copy'])==copy and r['arm']==arm)
            for arm in ['bounded','checked']}
        copies.append(dict(copy=copy,**medians,added_ns=medians['checked']-medians['bounded']))
    result=dict(copies=copies,timed_calls=512000,index_faults=5,loop_controls=4,null_controls=2,unsafe_refusals=2,
        scope=('KVM fixture; byte-array range'if a.array else 'KVM fixture; zero-bounded')+' versus compiler-checked index; no real stable-fix cost, process rollback or whole-image gain')
    (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
