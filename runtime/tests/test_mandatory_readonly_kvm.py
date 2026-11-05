"""Unannotated mandatory source reads impose checked read-only entry regions."""
from functools import partial
from tools.common import run_recorded
from tools import toolchain
import csv
import gzip
import io
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import guest

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_mandatory_readonly(request,tmp_path, *, baseline=None):
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    output=output/'mandatory-readonly';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    def run(argv,env=None,expected=0):
        argv=list(map(str,argv));result=subprocess.run(argv,env=env,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))
        (output/'commands.json').write_text(json.dumps(commands,indent=2))
        assert result.returncode==expected,(argv,result.stdout,result.stderr)
        return result.stdout
    run = partial(run_recorded, commands=commands, record=output/'commands.json', check=False)
    source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/mandatory_readonly.bpf.c').read_bytes())
    loader=tmp_path/'loader'
    _command = run(['cc','-O2','-static',*includes,ROOT/'runtime/measure/owned_scalar_load.c',library,'-lelf','-lz','-lzstd','-o',loader])
    assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
    plugin=output/'producer.so'
    shutil.copy2(toolchain.path('test-btf_type_pass-plugin'),plugin)
    files={'loader':loader}
    for case in range(6):
        original=tmp_path/f'case-{case}.bc';plain=tmp_path/f'plain-{case}.o';typed=tmp_path/f'typed-{case}.bc';obj=tmp_path/f'case-{case}.o'
        _command = run(['clang-18','-target','bpf','-O2','-g','-fno-delete-null-pointer-checks',f'-DCASE={case}',*includes,'-emit-llvm','-c',source,'-o',original])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        _command = run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',original,'-o',plain])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        env=dict(os.environ,EBPFOS_TYPE_BTF=str(plain))
        _command = run(['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-btf-call-types,verify',original,'-o',typed],env=env)
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        _command = run(['llvm-diff-18',original,typed])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        _command = run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',typed,'-o',obj])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr);files[obj.name]=obj
        if case in (0,2,5):
            native=tmp_path/f'native-{case}'
            _command = run(['clang-18','-O2',f'-DCASE={case}','-DNATIVE_ORACLE',*includes,source,'-o',native])
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
            _command = run([native],check=False)
            assert _command.returncode == {0: 7, 2: 9, 5: 12}[case], (_command.args, _command.stdout, _command.stderr)
        if case==0 and baseline:
            before=tmp_path/'before.bc';before_obj=tmp_path/'before.o'
            _command = run(['opt-18','-load-pass-plugin='+baseline,'-passes=ebpfos-btf-call-types,verify',original,'-o',before],env=env)
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
            _command = run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',before,'-o',before_obj])
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr);files[before_obj.name]=before_obj
    launch=''
    if baseline:launch+='/loader /before.o > /output/before.csv 2> /output/before.log\nmv /output/control-0.verifier /output/before.verifier\n'
    launch+='/loader --execute /case-0.o /case-2.o /case-5.o > /output/positive.csv 2> /output/positive.log\nmv /output/control-0.verifier /output/scalar.verifier\nmv /output/control-1.verifier /output/nullable.verifier\nmv /output/control-2.verifier /output/record.verifier\n'
    launch+='/loader /case-1.o /case-3.o /case-4.o > /output/negative.csv 2> /output/negative.log\n'
    guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress((output/'candidate'/name).read_bytes()).decode())))
    positive=rows('positive.csv.gz');assert len(positive)==3
    for row,value in zip(positive,('7','9','12')):assert row['loaded']=='1' and row['run_error']=='0' and row['return_value']==value,row
    negative=rows('negative.csv.gz');assert len(negative)==3 and all(row['loaded']=='0' for row in negative),negative
    probe=gzip.decompress((output/'candidate/control-2.verifier.gz').read_bytes()).decode()
    assert 'fixed memory cannot erase untrusted provenance' in probe,probe[-3000:]
    if baseline:
        before=rows('before.csv.gz');assert len(before)==1 and before[0]['loaded']=='0',before
        log=gzip.decompress((output/'candidate/before.verifier.gz').read_bytes()).decode()
        assert 'Caller passes invalid args' in log,log[-3000:]
