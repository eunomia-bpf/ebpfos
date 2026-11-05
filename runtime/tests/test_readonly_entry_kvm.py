"""Permanent read-only results cross real native entries without map lifetimes."""
from tools import toolchain
import csv
import io
import gzip
import json
from pathlib import Path
import pytest
from tests.toolchain import libbpf
from runtime.link.image import prepare
from tools.kvm_guest import guest
from tools.aot.elf import btf_types
from tools.common import run_logged as run_recorded
ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_readonly_entry(request,tmp_path, *, readonly_entry_inputs=None):
    run_readonly_entry(request,tmp_path,readonly_entry_inputs)

@pytest.mark.guest
def test_readonly_offset_entry(request,tmp_path, *, readonly_offset_inputs=None):
    run_readonly_entry(request,tmp_path,readonly_offset_inputs,offsets=True)

def run_readonly_entry(request,tmp_path,supplied,offsets=False, *, baseline=None, readonly_offset_baseline_codegen=None):
    if not supplied:pytest.skip('set EBPFOS_READONLY_ENTRY_INPUTS to the source-built module and image-link')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')/('readonly-offset'if offsets else'readonly-entry')
    output.mkdir(parents=True,exist_ok=True);library=libbpf();generator=toolchain.path('test-whole_kernel-bpf_codegen');commands=[]
    files={'fixture.ko':inputs/'module/readonly_entry_native.ko','image-link':inputs/'image-link'}
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu','-I'+str(ROOT/'runtime/measure')]
    if offsets:includes.append('-DBOUNDED_OFFSET')
    for case in range(10):
        bc=tmp_path/f'case-{case}.bc';obj=tmp_path/f'case-{case}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-funsigned-char', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_entry.bpf.c', '-o', bc], commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_recorded(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', bc, '-o', obj] if case == 9 else [generator, '-mcpu=v3', bc, '-o', obj], commands=commands, record=output / 'build.json', record_output=True, text=True)
        tags={t['name'] for t in btf_types(obj).values()if t['kind']==17}
        if case==0:assert {'ret:ro_kernel_mem:17','ret:ro_kernel_mem:'+('2'if offsets else'7')}<=tags,tags
        if case==3:assert 'ret:ro_mem:18'in tags and not any(t.startswith('ret:ro_kernel_mem:')for t in tags),tags
        entries=[dict(object=str(obj),program='load_result',target='u_readonly_result',tier='verified')]
        if case==0:entries.append(dict(object=str(obj),program='load_forward',target='u_readonly_forward',tier='verified'))
        bundle=tmp_path/f'case-{case}';prepare(entries,bundle)
        files.update({f'case-{case}/'+p.name:p for p in bundle.iterdir()if p.is_file()})
    program_bc=tmp_path/'program.bc';program_obj=tmp_path/'program.o'
    run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-funsigned-char', '-DPROGRAM_ENTRY', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_entry.bpf.c', '-o', program_bc], commands=commands, record=output / 'build.json', record_output=True, text=True)
    run_recorded([generator, '-mcpu=v3', program_bc, '-o', program_obj], commands=commands, record=output / 'build.json', record_output=True, text=True);files['program.o']=program_obj
    loader=tmp_path/'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands=commands, record=output / 'build.json', record_output=True, text=True);files['loader']=loader
    for label,case in [('private',1),('weak-program',3)]:
        bc=tmp_path/(label+'.bc');obj=tmp_path/(label+'.o')
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-funsigned-char', '-DPROGRAM_ENTRY', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_entry.bpf.c', '-o', bc], commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_recorded([generator, '-mcpu=v3', bc, '-o', obj], commands=commands, record=output / 'build.json', record_output=True, text=True);files[label+'.o']=obj
    if offsets:
        bc=tmp_path/'invalid-offset.bc';obj=tmp_path/'invalid-offset.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-funsigned-char', '-DPROGRAM_ENTRY', '-DINVALID_OFFSET', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_entry.bpf.c', '-o', bc], commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_recorded([generator, '-mcpu=v3', bc, '-o', obj], commands=commands, record=output / 'build.json', record_output=True, text=True);files['invalid-offset.o']=obj
    before_obj=program_obj
    if offsets:
        prior=readonly_offset_baseline_codegen
        assert prior,'set BPF_READONLY_OFFSET_BASELINE_CODEGEN to the preceding production compiler'
        before_obj=tmp_path/'before.o';run_recorded([prior, '-mcpu=v3', program_bc, '-o', before_obj], commands=commands, record=output / 'build.json', record_output=True, text=True)
        tags={t['name']for t in btf_types(before_obj).values()if t['kind']==17}
        assert 'ret:ro_kernel_mem:17'in tags and 'ret:ro_kernel_mem:2'not in tags,tags
        baseline=str(image.resolve())
    if baseline:
        guest(tmp_path/'baseline',output,Path(baseline),{'loader':loader,'program.o':before_obj},
              '/loader /program.o > /output/result.csv 2> /output/loader.log\n','baseline',memory_mib=2048,timeout_seconds=180,retire_staging=True)
        text=gzip.decompress((output/'baseline/result.csv.gz').read_bytes()).decode()
        assert list(csv.DictReader(io.StringIO(text)))[0]['loaded']=='0',text
        log=gzip.decompress((output/'baseline/control-0.verifier.gz').read_bytes()).decode()
        assert 'return value not void or scalar' in log,log[-2500:]
    launch='''set -e
/loader /private.o > /output/private.csv 2> /output/private.log
mv /output/control-0.verifier /output/private.verifier
/loader --execute /weak-program.o > /output/weak-program.csv 2> /output/weak-program.log
/loader --execute /program.o > /output/program.csv 2> /output/program.log
/bin/busybox insmod /fixture.ko
/bin/busybox cat /proc/u_readonly_result > /output/native.txt
'''
    if offsets:
        launch+='''/loader /invalid-offset.o > /output/invalid-offset.csv 2> /output/invalid-offset.log
mv /output/control-0.verifier /output/invalid-offset.verifier
'''
    for case in range(1,10):
        launch+=f'''set +e
/image-link --result /output/negative-{case}.json --module readonly_entry_native /case-{case}/image.tsv -- /bin/busybox true > /output/negative-{case}.stdout 2> /output/negative-{case}.stderr
echo $? > /output/negative-{case}.rc
set -e
'''
    launch+='''/image-link --result /output/linked.json --module readonly_entry_native /case-0/image.tsv -- /bin/busybox sh -c '/bin/busybox cat /proc/u_readonly_result > /output/linked.txt' > /output/owner.stdout 2> /output/owner.stderr
/bin/busybox cat /proc/u_readonly_result > /output/restored.txt
'''
    guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(name):return gzip.decompress((output/'candidate'/(name+'.gz')).read_bytes()).decode()
    assert read('launch.rc').strip()=='0',read('owner.stderr')
    private=list(csv.DictReader(io.StringIO(read('private.csv'))))[0]
    assert private['loaded']=='0',private
    assert 'record pointer result requires permanent native storage' in read('private.verifier')
    weak=list(csv.DictReader(io.StringIO(read('weak-program.csv'))))[0]
    assert weak['loaded']=='1' and weak['run_error']=='0' and weak['return_value']=='48',weak
    program=list(csv.DictReader(io.StringIO(read('program.csv'))))[0]
    assert program['loaded']=='1' and program['run_error']=='0' and program['return_value']==('48'if offsets else'97'),program
    linked=json.loads(read('linked.json'))
    assert linked['returncode']==0 and linked['linked_entries']==linked['restored_entries']==2,linked
    assert linked['loaded_programs']==dict(verified=2,trusted=0),linked
    expected=(''.join(f'48:{ord(("0123456789ABCDEF"if i&1 else"0123456789abcdef")[i&15])}:1:1\n'for i in range(32))
              if offsets else '48:97:1:1\n48:65:1:1\n'*2)
    assert read('native.txt')==read('linked.txt')==read('restored.txt')==expected
    for case in range(1,10):
        assert read(f'negative-{case}.rc').strip()=='1'
        result=json.loads(read(f'negative-{case}.json'))
        assert result['returncode']<0 and result['linked_entries']==result['restored_entries']==0,result
        assert result['loaded_programs']==dict(verified=0,trusted=0),result
        if case in (8,9):assert result['returncode']==-91,result
    if offsets:
        result=list(csv.DictReader(io.StringIO(read('invalid-offset.csv'))))[0]
        assert result['loaded']=='0',result
        assert 'invalid access to memory' in read('invalid-offset.verifier')
