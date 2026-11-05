"""Typed native pointer cells retain only untrusted read permission."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.common import run_recorded
ROOT=Path(__file__).resolve().parents[2]
@pytest.mark.guest
def test_pointer_globals(request,tmp_path):
    supplied=os.environ.get('EBPFOS_POINTER_GLOBALS_MODULE')
    if not supplied:pytest.skip('set EBPFOS_POINTER_GLOBALS_MODULE to the matched fixture module')
    module=Path(supplied)
    btf=Path(os.environ['EBPFOS_POINTER_GLOBALS_BTF'])
    output=request.config.getoption('--guest-results')/'pointer-globals'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    def run(cmd):
        cmd=list(map(str,cmd));p=subprocess.run(cmd,capture_output=True,text=True)
        commands.append(dict(argv=cmd,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))
        (output/'build.json').write_text(json.dumps(commands,indent=2)+'\n');p.check_returncode();return p.stdout
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu','-I'+str(tmp_path)]
    header=tmp_path/'header'
    run_recorded(['cc', '-O2', *includes, ROOT / 'tools/componentizer/btf/btf_header.c', library, '-lelf', '-lz', '-lzstd', '-o', header], commands, output / 'build.json', newline='\n')
    (tmp_path/'native_types.h').write_text(run_recorded([header, btf, 'try_module_get'], commands, output / 'build.json', newline='\n').stdout)
    loader=tmp_path/'check';run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/pointer_globals_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json', newline='\n')
    files={'check':loader,'fixture.ko':module}
    for case in range(20):
        obj=tmp_path/f'case-{case}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}', *includes, '-c', ROOT / 'runtime/tests/pointer_globals.bpf.c', '-o', obj], commands, output / 'build.json', newline='\n');files[obj.name]=obj
    command='/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\nmodule_rc=$?\necho $module_rc > /output/module.rc\nif [ "$module_rc" != 0 ]; then exit "$module_rc"; fi\n/check '+' '.join('/case-'+str(n)+'.o' for n in range(20))+' > /output/results.csv 2> /output/loader.log\n'
    guest(tmp_path/'guest',output,request.config.getoption('--kernel-image'),files,command,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(name):return gzip.decompress((output/'candidate'/(name+'.gz')).read_bytes()).decode()
    assert read('module.rc').strip()=='0',read('module.log')
    assert read('launch.rc').strip()=='0',read('loader.log')
    rows=list(csv.DictReader(io.StringIO(read('results.csv'))))
    assert {r['case'] for r in rows}=={str(n) for n in range(20)}
    for r in rows:
        case=int(r['case']);positive=case<8 or case in (12,14,15,19)
        assert (r['loaded']=='1')==positive,(r,read(f'case-{case}.verifier')[-3500:])
        if positive:
            assert r['tier']=='0',r
            if case<8 or case==19:assert 'verifier option A' in read(f'case-{case}.verifier')
            if case in (14,15):assert 'btf_func' in read(f'case-{case}.verifier')
    for case,why in [(8,'not writable'),(10,'scalar'),(11,'null'),(13,'unbounded'),(16,'user memory'),(17,'percpu memory'),(18,'trusted')]:
        assert why in read(f'case-{case}.verifier').lower()
    # The retained verifier returns EACCES for a write through the typed
    # readonly cell without printing an additional reason string.
    denied=next(r for r in rows if r['case']=='9')
    assert denied['load_error']=='-13',denied
    log=read('case-9.verifier')
    assert 'rdonly_trusted_ptr_' in log and '(7b)' in log
