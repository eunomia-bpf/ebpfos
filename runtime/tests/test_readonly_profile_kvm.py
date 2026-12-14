"""A single production emission checks read-only scalar byte profiles."""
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
from tools.kvm_guest import case_option, guest

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
@pytest.mark.parametrize('mode',('whole-image','source-only','forwarded','nonnull','readonly'))
def test_readonly_profile(request,tmp_path,mode):
    source_only=mode!='whole-image'
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    output=output/('qualified-profile' if mode=='readonly' else mode+'-profile' if mode in ('nonnull','forwarded') else 'mandatory-profile' if source_only else 'readonly-profile');output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    run = partial(run_logged, commands=commands, record=output / 'commands.json', check=False, record_output=True, text=True)
    source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/readonly_profile.bpf.c').read_bytes())
    plugin=output/'producer.so';shutil.copy2(toolchain.path('test-btf_type_pass-plugin'),plugin)
    baseline=case_option(request, '--baseline')
    files = {}
    positive = {0: 20, 1: 12, 4: 9}
    if mode in ('nonnull', 'readonly'):
        positive[6] = 7
    if mode == 'readonly':
        positive[5] = 9
    defines=['-D'+{'forwarded':'FORWARDED_PROFILE','nonnull':'NONNULL_PROFILE','readonly':'READONLY_PROFILE'}[mode]] if mode in ('forwarded','nonnull','readonly') else []
    passes='-passes='+('' if source_only else 'ebpfos-closed-image-nonnull,')+'ebpfos-btf-call-types,verify'
    for case in range(8 if mode=='readonly' else 7 if mode=='nonnull' else 5):
        original=tmp_path/f'case-{case}.bc';plain=tmp_path/f'plain-{case}.o';typed=tmp_path/f'typed-{case}.bc';obj=tmp_path/f'case-{case}.o'
        _command = run(['clang-18','-target','bpf','-O2','-g','-fno-delete-null-pointer-checks',f'-DCASE={case}',*defines,*includes,'-emit-llvm','-c',source,'-o',original])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        _command = run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',original,'-o',plain])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        env=dict(os.environ,EBPFOS_TYPE_BTF=str(plain))
        _command = run(['opt-18','-load-pass-plugin='+str(plugin),passes,original,'-o',typed],env=env)
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        _command = run(['llvm-diff-18',original,typed])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        _command = run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',typed,'-o',obj])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr);files[obj.name]=obj
        if case in positive:
            native=tmp_path/f'native-{case}'
            _command = run(['clang-18','-O2',f'-DCASE={case}','-DNATIVE_ORACLE',*defines,*includes,source,'-o',native])
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
            _command = run([native],check=False)
            assert _command.returncode == positive[case], (_command.args, _command.stdout, _command.stderr)
        if case in (0,4) and baseline:
            before=tmp_path/f'before-{case}.bc';before_obj=tmp_path/f'before-{case}.o'
            _command = run(['opt-18','-load-pass-plugin='+baseline,passes,original,'-o',before],env=env)
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
            _command = run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',before,'-o',before_obj])
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr);files[before_obj.name]=before_obj
    target = 'forward_pair' if mode == 'forwarded' else 'read_pair'
    contract = f'safe policy: unsatisfied argument contract for {target} arg#0'
    refusals = {
        2: (-errno.EACCES, 'value_size=32 off=32 size=8'),
        3: (-errno.EACCES, 'R1=0', contract),
    }
    if mode == 'forwarded':
        refusals[2] = (-errno.EACCES, 'value_size=32 off=24 size=16', contract)
    if mode == 'nonnull':
        refusals[5] = (-errno.EACCES, 'R1=0',
                       'safe policy: unsatisfied argument contract for nonnull_conditional arg#0')
    if mode == 'readonly':
        refusals[7] = (-errno.EACCES, 'cannot write into rdonly_mem')
    check_readonly_arguments(tmp_path, output, image, files, positive, refusals,
                             livepatch=() if mode == 'forwarded' else (2,),
                             plain_only=(7,) if mode == 'readonly' else ())
    if baseline:
        loader=tmp_path/'loader'
        _command = run(['cc','-O2','-static',*includes,ROOT/'runtime/measure/owned_scalar_load.c',library,'-lelf','-lz','-lzstd','-o',loader])
        assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
        files['loader'] = loader
        launch=''
        launch+='/loader /before-0.o /before-4.o > /output/before.csv 2> /output/before.log\nmv /output/control-0.verifier /output/before-0.verifier\nmv /output/control-1.verifier /output/before-4.verifier\n'
        guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress((output/'candidate'/name).read_bytes()).decode())))
        before=rows('before.csv.gz');assert len(before)==2 and all(row['loaded']=='0' for row in before),before
        for case in (0,4):
            log=gzip.decompress((output/'candidate'/f'before-{case}.verifier.gz').read_bytes()).decode()
            expected="invalid mem access 'rdonly_mem_or_null'" if mode=='readonly' and case==0 else 'Caller passes invalid args'
            assert expected in log,log[-3000:]
