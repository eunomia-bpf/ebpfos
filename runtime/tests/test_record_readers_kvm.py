"""Read-only record interfaces keep typed fields and reject write/trust escalation."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import pytest
from tools.aot.elf import ELF
from tests.toolchain import build,libbpf
from tools.kvm_guest import guest
from tools.componentizer.tests.test_abi_frame_types import btf_types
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
    run(['cc','-O2',*includes,ROOT/'tools/componentizer/btf/btf_header.c',library,'-lelf','-lz','-lzstd','-o',header])
    (tmp_path/'native_types.h').write_text(run([header,supplied,'anon_inode_getfile','try_module_get']))
    loader=tmp_path/'check'
    run(['cc','-O2','-static',*includes,ROOT/'runtime/tests/record_readers_check.c',library,
         '-lelf','-lz','-lzstd','-o',loader])
    emitter=build('whole_kernel/test_record_readers.cpp');files={}
    for case in range(11):
        before=tmp_path/f'before-{case}.bc';after=tmp_path/f'after-{case}.bc'
        run(['clang-18','-target','bpf','-O2','-g','-funsigned-char','-fno-inline','-fno-delete-null-pointer-checks',
             f'-DCASE={case}',*includes,'-emit-llvm','-c',ROOT/'runtime/tests/record_readers.bpf.c','-o',before])
        run([emitter,before,supplied,after])
        for arm,source in [('before',before),('after',after)]:
            obj=tmp_path/f'{arm}-{case}.o';run(['llc-18','-mcpu=v3','-filetype=obj',source,'-o',obj]);files[(arm,case)]=obj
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
