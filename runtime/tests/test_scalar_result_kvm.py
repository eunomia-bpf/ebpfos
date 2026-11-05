"""Complete scalar result objects retain native bounds, lifetime and layout."""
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
def test_scalar_results(request,tmp_path):
    supplied=os.environ.get('EBPFOS_SCALAR_RESULT_INPUTS')
    if not supplied:pytest.skip('set EBPFOS_SCALAR_RESULT_INPUTS to the source-built module and image-link')
    inputs=Path(supplied);output=request.config.getoption('--guest-results')/'scalar-results'
    output.mkdir(parents=True,exist_ok=True);commands=[];library=libbpf();generator=build('whole_kernel/bpf_codegen.cpp')
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu','-I'+str(ROOT/'runtime/measure')]
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(output/'build.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
    def compile(case,flag=None):
        stem=f'case-{case}'+('-'+flag if flag else'');bc=tmp_path/(stem+'.bc');obj=tmp_path/(stem+'.o')
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes', '-g', '-funsigned-char', f'-DCASE={case}', *(['-D' + flag] if flag else []), *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/scalar_result.bpf.c', '-o', bc], commands, output / 'build.json')
        run_recorded([generator, '-mcpu=v3', bc, '-o', obj], commands, output / 'build.json');return obj
    files={'fixture.ko':inputs/'module/scalar_result_native.ko','image-link':inputs/'image-link'}
    for case in range(8):
        obj=compile(case)
        if not case:
            tags=[t['name']for t in btf_types(obj).values()if t['kind']==17]
            assert tags.count('ret:ro_kernel_mem:16')==2 and 'ret:ro_kernel_mem:1'in tags,tags
        entries=[dict(object=str(obj),program='load_result',target='u_guid_result',tier='verified')]
        if not case:entries.extend(dict(object=str(obj),program=program,target=target,tier='verified')for program,target in [('load_forward','u_guid_forward'),('load_byte','u_guid_byte')])
        folder=tmp_path/f'case-{case}';prepare(entries,folder)
        files.update({f'case-{case}/'+p.name:p for p in folder.iterdir()if p.is_file()})
    program=compile(0,'PROGRAM_ENTRY');files['program.o']=program
    files['words.o']=compile(0,'WORD_PROGRAM')
    loader=tmp_path/'loader';run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json');files['loader']=loader
    baseline=os.environ.get('BPF_SCALAR_RESULT_BASELINE_IMAGE')
    if baseline:
        guest(tmp_path/'baseline',output,Path(baseline),{'loader':loader,'program.o':program},'/loader /program.o > /output/result.csv 2> /output/loader.log\n','baseline',memory_mib=2048,timeout_seconds=180,retire_staging=True)
        record=list(csv.DictReader(io.StringIO(gzip.decompress((output/'baseline/result.csv.gz').read_bytes()).decode())))[0]
        assert record['loaded']=='0',record
        assert 'read-only result requires a byte pointer'in gzip.decompress((output/'baseline/control-0.verifier.gz').read_bytes()).decode()
    launch='''set -e
/loader --execute /program.o /words.o > /output/program.csv 2> /output/program.log
/bin/busybox insmod /fixture.ko
/bin/busybox cat /proc/u_scalar_results > /output/native.txt
'''
    for case in range(1,8):
        launch+=f'''set +e
/image-link --result /output/negative-{case}.json --module scalar_result_native /case-{case}/image.tsv -- /bin/busybox true > /output/negative-{case}.stdout 2> /output/negative-{case}.stderr
echo $? > /output/negative-{case}.rc
set -e
'''
    launch+='''/image-link --result /output/linked.json --module scalar_result_native /case-0/image.tsv -- /bin/busybox sh -c '/bin/busybox cat /proc/u_scalar_results > /output/linked.txt' > /output/owner.stdout 2> /output/owner.stderr
/bin/busybox cat /proc/u_scalar_results > /output/restored.txt
'''
    guest(tmp_path/'guest',output,request.config.getoption('--kernel-image').resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(name):return gzip.decompress((output/'candidate'/(name+'.gz')).read_bytes()).decode()
    assert read('launch.rc').strip()=='0',read('owner.stderr')
    rows=list(csv.DictReader(io.StringIO(read('program.csv'))))
    assert [row['return_value']for row in rows]==['7','255'],rows
    assert all(row['loaded']=='1' and row['run_error']=='0'for row in rows),rows
    linked=json.loads(read('linked.json'))
    assert linked['returncode']==0 and linked['linked_entries']==linked['restored_entries']==3,linked
    assert linked['loaded_programs']==dict(verified=3,trusted=0),linked
    assert read('native.txt')==read('linked.txt')==read('restored.txt')=='1:1:1:0\n'*16
    for case in range(1,8):
        assert read(f'negative-{case}.rc').strip()=='1'
        result=json.loads(read(f'negative-{case}.json'))
        assert result['returncode']<0 and result['linked_entries']==result['restored_entries']==0,result
        if case==3:assert result['returncode']==-91,result
