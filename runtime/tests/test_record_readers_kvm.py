"""Read-only record interfaces keep typed fields and reject write/trust escalation."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import shutil
import pytest
from tools.aot.elf import ELF
from tests.toolchain import build,libbpf
from tools.kvm_guest import guest
from tests.compiler.btf import btf_types
from tools.common import run_recorded
ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_record_readers(request,tmp_path):
    supplied=os.environ.get('EBPFOS_RECORD_READER_BTF')
    if not supplied:pytest.skip('set EBPFOS_RECORD_READER_BTF to the prepared guest vmlinux')
    output=request.config.getoption('--guest-results')/'record-readers';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu','-I'+str(tmp_path)]
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
    header=tmp_path/'header'
    run_recorded(['cc', '-O2', *includes, ROOT / 'tools/componentizer/btf/btf_header.c', library, '-lelf', '-lz', '-lzstd', '-o', header], commands, output / 'build.json', newline='\n')
    (tmp_path/'native_types.h').write_text(run_recorded([header, supplied, 'anon_inode_getfile', 'try_module_get'], commands, output / 'build.json', newline='\n').stdout)
    loader=tmp_path/'check'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/record_readers_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json', newline='\n')
    emitter=build('whole_kernel/test_record_readers.cpp');files={}
    for case in range(11):
        before=tmp_path/f'before-{case}.bc';after=tmp_path/f'after-{case}.bc'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-funsigned-char', '-fno-inline', '-fno-delete-null-pointer-checks', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/tests/record_readers.bpf.c', '-o', before], commands, output / 'build.json', newline='\n')
        run_recorded([emitter, before, supplied, after], commands, output / 'build.json', newline='\n')
        for arm,source in [('before',before),('after',after)]:
            obj=tmp_path/f'{arm}-{case}.o';run_recorded(['llc-18', '-mcpu=v3', '-filetype=obj', source, '-o', obj], commands, output / 'build.json', newline='\n');files[(arm,case)]=obj
            tags=[t['name']for t in btf_types(obj).values()if t['kind']==17]
            if case in (0,1,2,3,4,10):assert ('arg:untrusted'in tags)==(arm=='after'),(case,arm,tags)
            if case==5:assert 'arg:untrusted'not in tags,tags
            if case==8:assert 'arg:trusted'in tags and 'arg:untrusted'not in tags,tags
    def instructions(path):
        return {section.name:section.data for section in ELF(path,machine=247).sections
                if section.header[2] & 4}
    for case in range(11):assert instructions(files['before',case])==instructions(files['after',case]),case
    for arm in ['before','after']:
        guest(tmp_path/arm,output,request.config.getoption('--kernel-image'),
              {'check':loader,**{f'case-{case}.o':files[arm,case]for case in range(11)}},
              '/check '+str(sum(1<<case for case in ([0,1,2,3,4,9,10]if arm=='after'else[9])))+' '+' '.join(f'/case-{case}.o'for case in range(11))+
              ' > /output/results.csv 2> /output/loader.log\n',arm,
              memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def read(name):return gzip.decompress((output/arm/(name+'.gz')).read_bytes()).decode()
        rows=list(csv.DictReader(io.StringIO(read('results.csv'))));assert len(rows)==11,rows
        for case,row in enumerate(rows):
            positive=case==9 or (arm=='after'and case in(0,1,2,3,4,10))
            assert (row['loaded']=='1')==positive,(arm,case,row,read(f'case-{case}.verifier')[-3500:])
            if positive:
                assert row['tier']=='0'and int(row['verified_insns'])>0,row
                assert row['run_error']=='0'and int(row['return_value'])==({1:23,2:23,4:0}.get(case,17)),row
            if arm=='after'and case in(5,6,7,8):
                log=read(f'case-{case}.verifier')
                reason={5:'cannot erase typed write authority',6:'is not writable',7:'untrusted',8:'typed pointer requires a pointer'}[case]
                assert reason in log,(case,log[-3500:])

@pytest.mark.guest
def test_record_reader_environment_path(request,tmp_path):
    from runtime.link.image import compile_trusted
    supplied=os.environ.get('EBPFOS_RECORD_READER_BTF')
    if not supplied:pytest.skip('set EBPFOS_RECORD_READER_BTF to the prepared guest vmlinux')
    output=request.config.getoption('--guest-results')/'record-reader-environment';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu','-I'+str(tmp_path)]
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
    header=tmp_path/'header'
    run_recorded(['cc', '-O2', *includes, ROOT / 'tools/componentizer/btf/btf_header.c', library, '-lelf', '-lz', '-lzstd', '-o', header], commands, output / 'build.json', newline='\n')
    (tmp_path/'native_types.h').write_text(run_recorded([header, supplied, 'anon_inode_getfile', 'try_module_get'], commands, output / 'build.json', newline='\n').stdout)
    loader=tmp_path/'check';run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/record_readers_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json', newline='\n')
    emitter=build('whole_kernel/test_record_readers.cpp');driver=build('whole_kernel/batch_driver.cpp');files={'check':loader}
    for case in(0,7):
        before=tmp_path/f'source-{case}.bc'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-funsigned-char', '-fno-inline', '-fno-delete-null-pointer-checks', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/tests/record_readers.bpf.c', '-o', before], commands, output / 'build.json', newline='\n')
        packaged=tmp_path/f'package-{case}'
        compile_trusted([dict(ir=str(before),function='entry',target='entry',tier='auto')],
            packaged,driver=driver,codegen='llc-18',environment={'EBPFOS_TYPE_BTF':supplied})
        for receipt in packaged.iterdir():
            if receipt.name.endswith(('.json','.log')):
                shutil.copy2(receipt,output/(packaged.name+'-'+receipt.name))
        command=json.loads((packaged/'component-0.driver.json').read_text());assert '--btf'not in command
        after=tmp_path/f'after-{case}.bc';obj=tmp_path/f'case-{case}.o';prior=tmp_path/f'prior-{case}.o'
        run_recorded([emitter, '--source-program', packaged / 'component-0.load.bc', 'entry', after], commands, output / 'build.json', newline='\n')
        run_recorded(['llc-18', '-mcpu=v3', '-filetype=obj', before, '-o', prior], commands, output / 'build.json', newline='\n');run_recorded(['llc-18', '-mcpu=v3', '-filetype=obj', after, '-o', obj], commands, output / 'build.json', newline='\n')
        def instructions(path):return {s.name:s.data for s in ELF(path,machine=247).sections if s.header[2]&4}
        assert instructions(prior)==instructions(obj),case
        tags=[t['name']for t in btf_types(obj).values()if t['kind']==17];assert 'arg:untrusted'in tags,tags
        files[f'case-{case}.o']=obj
    guest(tmp_path/'guest',output,request.config.getoption('--kernel-image'),files,
          '/check 1 /case-0.o /case-7.o > /output/results.csv 2> /output/loader.log\n',
          'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(name):return gzip.decompress((output/'candidate'/(name+'.gz')).read_bytes()).decode()
    rows=list(csv.DictReader(io.StringIO(read('results.csv'))));assert len(rows)==2,rows
    assert rows[0]['loaded']=='1'and rows[0]['run_error']=='0'and rows[0]['return_value']=='17',rows
    assert rows[0]['tier']=='0'and int(rows[0]['verified_insns'])>0,rows
    assert rows[1]['loaded']=='0'and rows[1]['run_error']=='-1',rows
    assert 'untrusted'in read('case-7.verifier')and 'expected='in read('case-7.verifier')
