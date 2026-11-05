"""Checked buffer results retain bounds, read-only rights and stable storage."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import build, libbpf
from tools.kvm_guest import guest
from tests.compiler.btf import btf_types
from tools.common import run_recorded

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_readonly_result(request,tmp_path):
    image=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output=output/'readonly-result';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
    loader=tmp_path/'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json')
    files={'loader':loader}
    source=output/'source.c'
    source.write_bytes((ROOT/'runtime/measure/readonly_result.bpf.c').read_bytes())
    generator=build('whole_kernel/bpf_codegen.cpp')
    for case in range(13):
        bc=tmp_path/f'case-{case}.bc';obj=tmp_path/f'case-{case}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', source, '-o', bc], commands, output / 'build.json')
        run_recorded([generator, bc, '-o', obj], commands, output / 'build.json');files[obj.name]=obj
        tags=[t['name'] for t in btf_types(obj).values() if t['kind']==17 and t['name'].startswith('ret:ro_mem:')]
        assert (not tags) if case in (9,10) else tags and (case>2 or tags==['ret:ro_mem:4']),tags
    baseline=os.environ.get('BPF_RESULT_BASELINE_IMAGE')
    arms=[('baseline',Path(baseline),False)] if baseline else []
    arms.append(('candidate',image,True))
    for label,kernel,accepted in arms:
        selected=range(13) if accepted else range(1)
        launch='/loader '+('--execute ' if accepted else '')+'/case-0.o > /output/results.csv 2> /output/loader.log\n'
        if accepted:
            launch+='mv /output/control-0.verifier /output/positive.verifier\n'
            launch+='/loader '+' '.join(f'/case-{case}.o' for case in range(1,13))+' > /output/negative.csv 2> /output/negative.log\n'

        guest(tmp_path/label,output,kernel.resolve(),files,launch,label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        rows=list(csv.DictReader(io.StringIO(gzip.decompress((output/label/'results.csv.gz').read_bytes()).decode())))
        if accepted:
            rows+=list(csv.DictReader(io.StringIO(gzip.decompress((output/label/'negative.csv.gz').read_bytes()).decode())))
        assert len(rows)==len(selected)
        for case,row in zip(selected,rows):
            assert (row['loaded']=='1')==(accepted and case==0),row
            if accepted and case==0:
                assert row['run_error']=='0' and row['return_value']=='21',row

        if accepted:
            expected={3:'invalid access to map value',4:'read-only result requires stable unmanaged array storage',
                      5:'read-only result requires stable unmanaged array storage',
                      6:'read-only result requires stable unmanaged array storage',
                      11:'read-only result requires stable unmanaged array storage',12:'read from map forbidden'}
            for case,message in expected.items():
                log=gzip.decompress((output/label/f'control-{case-1}.verifier.gz').read_bytes()).decode()
                assert message in log,(case,log[-2000:])


@pytest.mark.guest
def test_argument_results(request,tmp_path):
    """Exact input-relative results preserve caller bounds and provenance."""
    image=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results')/'argument-results'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu']
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
    loader=tmp_path/'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json')
    files={'loader':loader}
    generator=os.environ.get('EBPFOS_UNUSED_ARGUMENT_CODEGEN')
    if not generator:pytest.skip('set EBPFOS_UNUSED_ARGUMENT_CODEGEN to the production native-ABI backend')
    positive={13:2,22:2,23:7,24:7,25:2};negative=[14,15,16,17,18,19,21]
    for case in [*positive,*negative]:
        before=tmp_path/f'before-{case}.bc'
        bc=tmp_path/f'argument-{case}.bc';obj=tmp_path/f'argument-{case}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_result.bpf.c', '-o', before], commands, output / 'build.json')
        # Preserve real calls and both input identities; IPO must not
        # specialize away a wrong-origin negative.
        run_recorded(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', before, '-o', bc], commands, output / 'build.json')
        run_recorded([generator, bc, '-o', obj], commands, output / 'build.json');files[obj.name]=obj
        tags=[t['name']for t in btf_types(obj).values()if t['kind']==17]
        assert any(tag.startswith('ret:arg:')for tag in tags),(case,tags)
    baseline=os.environ.get('BPF_ARGUMENT_RESULT_BASELINE_IMAGE')
    arms=[('baseline',Path(baseline),False)]if baseline else[]
    arms.append(('candidate',image,True))
    for label,kernel,accepted in arms:
        launch='/loader '+('--execute 'if accepted else'')+' '.join(f'/argument-{case}.o'for case in positive)+' > /output/positive.csv 2> /output/positive.log\n'
        launch+='mkdir /output/positive-verifiers; mv /output/control-*.verifier /output/positive-verifiers/\n'
        launch+='/loader '+' '.join(f'/argument-{case}.o'for case in negative)+' > /output/negative.csv 2> /output/negative.log\n'
        guest(tmp_path/label,output,kernel.resolve(),files,launch,label,
              memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def read(name):
            return gzip.decompress((output/label/(name+'.gz')).read_bytes()).decode()
        positives=list(csv.DictReader(io.StringIO(read('positive.csv'))))
        negatives=list(csv.DictReader(io.StringIO(read('negative.csv'))))
        assert len(positives)==len(positive) and len(negatives)==len(negative),(positives,negatives)
        assert all((row['loaded']=='1')==accepted for row in positives),positives
        assert all(row['loaded']=='0'for row in negatives),negatives
        if accepted:
            assert [row['run_error']for row in positives]==['0']*len(positive),positives
            assert [row['return_value']for row in positives]==list(map(str,positive.values())),positives
            for i in (1,6):
                assert 'result must retain its declared input pointer and offset'in read(f'control-{i}.verifier')


@pytest.mark.guest
def test_boolean_results(request,tmp_path):
    # Materialize the logical bit without granting a BTF byte-value range.
    output=request.config.getoption('--guest-results')/'boolean-results'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu']
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
    candidate=os.environ.get('EBPFOS_UNUSED_ARGUMENT_CODEGEN')
    if not candidate:pytest.skip('set EBPFOS_UNUSED_ARGUMENT_CODEGEN to the production native-ABI backend')
    baseline=os.environ.get('EBPFOS_RESULT_BASELINE_CODEGEN')
    arms=([('baseline',baseline,True)]if baseline else[])+[('candidate',candidate,True)]
    loader=tmp_path/'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json')
    files={'loader':loader}
    for case in (26,27):
        source=tmp_path/f'boolean-{case}.bc';bc=tmp_path/f'prepared-{case}.bc'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_result.bpf.c', '-o', source], commands, output / 'build.json')
        run_recorded(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', source, '-o', bc], commands, output / 'build.json')
        for label,generator,_ in arms:
            obj=tmp_path/f'{label}-{case}.o';run_recorded([generator, bc, '-o', obj], commands, output / 'build.json');files[obj.name]=obj
    for label,_,accepted in arms:
        launch='/loader '+('--execute 'if accepted else'')+' '.join(f'/{label}-{case}.o'for case in (26,27))+' > /output/results.csv 2> /output/loader.log\n'
        guest(tmp_path/label,output,request.config.getoption('--kernel-image').resolve(),
              files,launch,label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def read(name):
            return gzip.decompress((output/label/(name+'.gz')).read_bytes()).decode()
        rows=list(csv.DictReader(io.StringIO(read('results.csv'))))
        assert len(rows)==2 and all((row['loaded']=='1')==accepted for row in rows),rows
        if accepted:
            assert [row['return_value']for row in rows]==['0','1'],rows
            assert all(row['run_error']=='0'for row in rows),rows


@pytest.mark.guest
def test_nullable_argument_results(request,tmp_path):
    """A nullable borrow preserves its input's bounds and access rights."""
    output=request.config.getoption('--guest-results')/'nullable-argument-results'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu']
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
    generator=os.environ.get('EBPFOS_UNUSED_ARGUMENT_CODEGEN')
    if not generator:pytest.skip('set EBPFOS_UNUSED_ARGUMENT_CODEGEN to the production native-ABI backend')
    loader=tmp_path/'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json')
    files={'loader':loader};positive={28:7,29:8};negative=range(30,37)
    for case in [*positive,*negative]:
        before=tmp_path/f'before-{case}.bc';bc=tmp_path/f'nullable-{case}.bc'
        obj=tmp_path/f'nullable-{case}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_result.bpf.c', '-o', before], commands, output / 'build.json')
        run_recorded(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', before, '-o', bc], commands, output / 'build.json')
        run_recorded([generator, bc, '-o', obj], commands, output / 'build.json');files[obj.name]=obj
        assert any(t['kind']==17 and t['name'].startswith('ret:arg_or_null:')
                   for t in btf_types(obj).values()),case
    baseline=os.environ.get('BPF_ARGUMENT_RESULT_BASELINE_IMAGE')
    arms=([('baseline',Path(baseline),False)]if baseline else[])
    arms.append(('candidate',request.config.getoption('--kernel-image'),True))
    for label,image,accepted in arms:
        launch='/loader '+('--execute 'if accepted else'')+' '.join(f'/nullable-{c}.o'for c in positive)+' > /output/positive.csv 2> /output/positive.log\n'
        launch+='mkdir /output/positive-verifiers; mv /output/control-*.verifier /output/positive-verifiers/\n'
        launch+='/loader '+' '.join(f'/nullable-{c}.o'for c in negative)+' > /output/negative.csv 2> /output/negative.log\n'
        guest(tmp_path/label,output,image.resolve(),files,launch,label,
              memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def rows(name):
            return list(csv.DictReader(io.StringIO(gzip.decompress(
                (output/label/(name+'.csv.gz')).read_bytes()).decode())))
        positives=rows('positive');negatives=rows('negative')
        assert len(positives)==2 and len(negatives)==7,(positives,negatives)
        assert all((r['loaded']=='1')==accepted for r in positives),positives
        assert all(r['loaded']=='0'for r in negatives),negatives
        if accepted:
            assert [r['return_value']for r in positives]==list(map(str,positive.values())),positives
            assert all(r['run_error']=='0'for r in positives),positives
            expected={0:'result must retain its declared input pointer and offset',
                      1:'result must retain its declared input pointer and offset',
                      2:'invalid argument-derived result contract',
                      3:'invalid mem access',4:'write into map forbidden',5:'invalid access',
                      6:'nullable input result requires a zero-offset data pointer'}
            for i,message in expected.items():
                log=gzip.decompress((output/label/f'control-{i}.verifier.gz').read_bytes()).decode()
                assert message in log,(i,log[-3000:])
