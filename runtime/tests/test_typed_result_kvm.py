"""Core read-only result records keep typed pointer fields and native lifetime."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import build,libbpf
from tools.kvm_guest import guest
from runtime.link.image import prepare
from tests.compiler.btf import btf_types
from tools.common import run_recorded
ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_typed_results(request,tmp_path):
    supplied=os.environ.get('EBPFOS_TYPED_RESULT_INPUTS')
    if not supplied:pytest.skip('set EBPFOS_TYPED_RESULT_INPUTS to the source-built module and image-link')
    inputs=Path(supplied);output=request.config.getoption('--guest-results')/'typed-results'
    output.mkdir(parents=True,exist_ok=True);commands=[];library=libbpf();generator=build('whole_kernel/bpf_codegen.cpp')
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu','-I'+str(ROOT/'runtime/measure'),'-I'+str(tmp_path)]
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(output/'build.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r.stdout
    header=tmp_path/'btf-header'
    run_recorded(['cc', '-O2', *includes, ROOT / 'tools/componentizer/btf/btf_header.c', library, '-lelf', '-lz', '-lzstd', '-o', header], commands, output / 'build.json')
    (tmp_path/'native_types.h').write_text(run_recorded([header, inputs / 'current/vmlinux', 'anon_inode_getfile', 'try_module_get'], commands, output / 'build.json').stdout)
    def compile(case,flag=None):
        stem=f'case-{case}'+('-'+flag if flag else'');bc=tmp_path/(stem+'.bc');obj=tmp_path/(stem+'.o')
        if flag=='STORE_CONTROL':
            # The stock LLVM pipeline lowers CO-RE type-ID intrinsics for
            # obj_new. Explicit result obligations and optnone preserve the
            # call boundary in this verifier-only negative control.
            run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-funsigned-char', '-DSTORE_CONTROL', *includes, '-c', ROOT / 'runtime/measure/typed_result.bpf.c', '-o', obj], commands, output / 'build.json');return obj
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes', '-g', '-funsigned-char', f'-DCASE={case}', *(['-D' + flag] if flag else []), *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/typed_result.bpf.c', '-o', bc], commands, output / 'build.json')
        run_recorded([generator, '-mcpu=v3', bc, '-o', obj], commands, output / 'build.json');return obj
    obj=compile(0)
    tags=[t['name']for t in btf_types(obj).values()if t['kind']==17]
    assert tags.count('ret:ro_kernel_btf')==2,tags
    entries=[dict(object=str(obj),program=program,target=target,tier='verified')for program,target in [('load_result','u_ops_result'),('load_forward','u_ops_forward'),('load_flags','u_ops_flags')]]
    folder=tmp_path/'entry';prepare(entries,folder)
    files={'fixture.ko':inputs/'module/typed_result_native.ko','image-link':inputs/'image-link'}
    files.update({'entry/'+p.name:p for p in folder.iterdir()if p.is_file()})
    small=compile(8);folder=tmp_path/'short'
    prepare([dict(object=str(small),program='load_result',target='u_ops_result',tier='verified')],folder)
    files.update({'short/'+p.name:p for p in folder.iterdir()if p.is_file()})
    program=compile(0,'PROGRAM_ENTRY');files['program.o']=program
    for case in range(1,7):files[f'negative-{case}.o']=compile(case,'PROGRAM_ENTRY')
    files['write.o']=compile(0,'WRITE_CONTROL');files['null.o']=compile(0,'NULL_CONTROL')
    files['call.o']=compile(0,'CALL_CONTROL');files['store.o']=compile(0,'STORE_CONTROL')
    loader=tmp_path/'loader';run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json');files['loader']=loader
    baseline=os.environ.get('BPF_TYPED_RESULT_BASELINE_IMAGE')
    if baseline:
        guest(tmp_path/'baseline',output,Path(baseline),{'loader':loader,'program.o':program},'/loader /program.o > /output/result.csv 2> /output/loader.log\n','baseline',memory_mib=2048,timeout_seconds=180,retire_staging=True)
        row=list(csv.DictReader(io.StringIO(gzip.decompress((output/'baseline/result.csv.gz').read_bytes()).decode())))[0]
        assert row['loaded']=='0',row
    launch='''set -e
/loader --execute /program.o > /output/program.csv 2> /output/program.log
/loader /negative-1.o /negative-2.o /negative-3.o /negative-4.o /negative-5.o /negative-6.o /write.o /null.o /call.o /store.o > /output/negative.csv 2> /output/negative.log
/bin/busybox insmod /fixture.ko
/bin/busybox cat /proc/u_typed_results > /output/native.txt
set +e
/image-link --result /output/short.json --module typed_result_native /short/image.tsv -- /bin/busybox true > /output/short.stdout 2> /output/short.stderr
echo $? > /output/short.rc
set -e
/image-link --result /output/linked.json --module typed_result_native /entry/image.tsv -- /bin/busybox sh -c '/bin/busybox cat /proc/u_typed_results > /output/linked.txt' > /output/owner.stdout 2> /output/owner.stderr
/bin/busybox cat /proc/u_typed_results > /output/restored.txt
'''
    guest(tmp_path/'guest',output,request.config.getoption('--kernel-image').resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(name):return gzip.decompress((output/'candidate'/(name+'.gz')).read_bytes()).decode()
    assert read('launch.rc').strip()=='0',read('owner.stderr')
    row=list(csv.DictReader(io.StringIO(read('program.csv'))))[0]
    assert row['loaded']=='1' and row['run_error']=='0' and row['return_value']=='7',row
    linked=json.loads(read('linked.json'))
    assert linked['returncode']==0 and linked['linked_entries']==linked['restored_entries']==3,linked
    assert linked['loaded_programs']==dict(verified=3,trusted=0),linked
    short=json.loads(read('short.json'))
    assert read('short.rc').strip()=='1' and short['returncode']==-91 and short['linked_entries']==short['restored_entries']==0,short
    assert read('native.txt')==read('linked.txt')==read('restored.txt')=='1:1:1:1\n'*16
    rows=list(csv.DictReader(io.StringIO(read('negative.csv'))))
    assert len(rows)==10 and all(row['loaded']=='0'for row in rows),rows
    for case in range(6):
        log=read(f'control-{case}.verifier')
        assert 'typed read-only result requires its permanent core object or NULL'in log,log
    assert 'write through a read-only BTF pointer'in read('control-6.verifier')
    assert 'ptr_or_null'in read('control-7.verifier')
    assert 'rdonly_ptr_'in read('control-8.verifier') and 'Caller passes invalid args'in read('control-8.verifier')
