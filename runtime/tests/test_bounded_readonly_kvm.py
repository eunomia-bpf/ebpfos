"""Finite source offsets keep original indexed reads within checked regions."""
from functools import partial
from tools.common import run_logged
from tools import toolchain
import csv
import errno
import gzip
import io
import os
from pathlib import Path
import shutil

import pytest
from runtime.tests.fixtures.safety_policy import check_readonly_arguments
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
    run = partial(run_logged, commands=commands, record=output / 'commands.json', check=False, record_output=True, text=True)
    source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/bounded_readonly.bpf.c').read_bytes())
    plugin=output/'producer.so';shutil.copy2(toolchain.path('test-btf_type_pass-plugin'),plugin)
    files = {}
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
    masked = 'safe policy: unsatisfied argument contract for masked arg#0'
    refusals = {
        2: (-errno.EACCES, 'value_size=32 off=8 size=32', masked),
        3: (-errno.EACCES, 'R1=0', masked),
        7: (-errno.EINVAL, 'unbounded min value is not allowed'),
        8: (-errno.EACCES, 'value_size=32 off=-8 size=8'),
    }
    check_readonly_arguments(tmp_path, output, image, files, positive, refusals,
                             livepatch=(7, 8))
    if baseline:
        loader=tmp_path/'loader'
        _command = run(['cc','-O2','-static',*includes,ROOT/'runtime/measure/owned_scalar_load.c',library,'-lelf','-lz','-lzstd','-o',loader])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        files['loader'] = loader
        launch=''
        launch+='/loader /before-0.o /before-1.o /before-9.o > /output/before.csv 2> /output/before.log\n'
        launch+='mkdir /output/before-verifiers; mv /output/control-*.verifier /output/before-verifiers/\n'
        guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress((output/'candidate'/name).read_bytes()).decode())))
        before=rows('before.csv.gz');assert len(before)==3 and all(row['loaded']=='0' for row in before),before
        for index in range(3):
            log=gzip.decompress((output/'candidate'/'before-verifiers'/f'control-{index}.verifier.gz').read_bytes()).decode()
            assert 'size cannot be determined' in log,log[-2500:]
