"""Finite source offsets keep original indexed reads within checked regions."""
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
def test_bounded_readonly(request,tmp_path, *, baseline=None):
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    output=output/'bounded-readonly';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    def run(argv,env=None,expected=0):
        argv=list(map(str,argv));result=subprocess.run(argv,env=env,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))
        (output/'commands.json').write_text(json.dumps(commands,indent=2))
        assert result.returncode==expected,(argv,result.stdout,result.stderr)
    run = partial(run_recorded, commands=commands, record=output/'commands.json', check=False)
    source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/bounded_readonly.bpf.c').read_bytes())
    loader=tmp_path/'loader'
    _command = run(['cc','-O2','-static',*includes,ROOT/'runtime/measure/owned_scalar_load.c',library,'-lelf','-lz','-lzstd','-o',loader])
    assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
    plugin=output/'producer.so';shutil.copy2(toolchain.path('test-btf_type_pass-plugin'),plugin)
    files={'loader':loader};
    positive={0:11,1:11,4:9,5:5,6:9,9:32}
    for case in range(10):
        original=tmp_path/f'case-{case}.bc';plain=tmp_path/f'plain-{case}.o';typed=tmp_path/f'typed-{case}.bc';obj=tmp_path/f'case-{case}.o'
        common=['clang-18','-O2','-g','-fno-unroll-loops','-fno-delete-null-pointer-checks',f'-DCASE={case}',*includes]
        _command = run([*common,'-target','bpf','-emit-llvm','-c',source,'-o',original])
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
        if case in positive:
            native=tmp_path/f'native-{case}'
            _command = run([*common,'-DNATIVE_ORACLE',source,'-o',native])
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr);_command = run([native],check=False)
            assert _command.returncode == positive[case], (_command.args, _command.stdout, _command.stderr)
        if case in (0,1,9) and baseline:
            before=tmp_path/f'before-{case}.bc';before_obj=tmp_path/f'before-{case}.o'
            _command = run(['opt-18','-load-pass-plugin='+baseline,'-passes=ebpfos-btf-call-types,verify',original,'-o',before],env=env)
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
            _command = run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',before,'-o',before_obj])
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr);files[before_obj.name]=before_obj
    launch=''
    if baseline:launch+='/loader /before-0.o /before-1.o /before-9.o > /output/before.csv 2> /output/before.log\n'
    if baseline:launch+='mkdir /output/before-verifiers; mv /output/control-*.verifier /output/before-verifiers/\n'
    launch+='/loader --execute '+' '.join('/case-'+str(case)+'.o' for case in positive)+' > /output/positive.csv 2> /output/positive.log\n'
    launch+='mkdir /output/positive-verifiers; mv /output/control-*.verifier /output/positive-verifiers/\n'
    launch+='/loader /case-2.o /case-3.o /case-7.o /case-8.o > /output/negative.csv 2> /output/negative.log\n'
    guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress((output/'candidate'/name).read_bytes()).decode())))
    actual=rows('positive.csv.gz');assert len(actual)==len(positive)
    for row,value in zip(actual,positive.values()):assert row['loaded']=='1' and row['run_error']=='0' and row['return_value']==str(value),row
    negative=rows('negative.csv.gz');assert len(negative)==4 and all(row['loaded']=='0' for row in negative),negative
    for index,reason in enumerate(('invalid access to map value','expected to be non-NULL',
                                    'size cannot be determined','size cannot be determined')):
        log=gzip.decompress((output/'candidate'/f'control-{index}.verifier.gz').read_bytes()).decode()
        assert reason in log,log[-2500:]
    if baseline:
        before=rows('before.csv.gz');assert len(before)==3 and all(row['loaded']=='0' for row in before),before
        for index in range(3):
            log=gzip.decompress((output/'candidate'/'before-verifiers'/f'control-{index}.verifier.gz').read_bytes()).decode()
            assert 'size cannot be determined' in log,log[-2500:]
