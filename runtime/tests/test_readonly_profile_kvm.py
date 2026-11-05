"""A single production emission checks read-only scalar byte profiles."""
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
@pytest.mark.parametrize('mode',('whole-image','source-only','forwarded','nonnull','readonly'))
def test_readonly_profile(request,tmp_path,mode):
    source_only=mode!='whole-image'
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    output=output/('qualified-profile' if mode=='readonly' else mode+'-profile' if mode in ('nonnull','forwarded') else 'mandatory-profile' if source_only else 'readonly-profile');output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    def run(argv,env=None,expected=0):
        argv=list(map(str,argv));result=subprocess.run(argv,env=env,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))
        (output/'commands.json').write_text(json.dumps(commands,indent=2))
        assert result.returncode==expected,(argv,result.stdout,result.stderr)
    run = partial(run_recorded, commands=commands, record=output/'commands.json', check=False)
    source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/readonly_profile.bpf.c').read_bytes())
    loader=tmp_path/'loader'
    _command = run(['cc','-O2','-static',*includes,ROOT/'runtime/measure/owned_scalar_load.c',library,'-lelf','-lz','-lzstd','-o',loader])
    assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
    plugin=output/'producer.so';shutil.copy2(toolchain.path('test-btf_type_pass-plugin'),plugin)
    files={'loader':loader};baseline=os.environ.get(
        'BPF_QUALIFIED_PROFILE_BASELINE' if mode=='readonly' else
        'BPF_NONNULL_PROFILE_BASELINE' if mode=='nonnull' else
        'BPF_FORWARDED_PROFILE_BASELINE' if mode=='forwarded' else
        'BPF_MANDATORY_PROFILE_BASELINE' if source_only else 'BPF_READONLY_PROFILE_BASELINE')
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
        if case in (0,1,4,6) or (mode=='readonly' and case==5):
            native=tmp_path/f'native-{case}'
            _command = run(['clang-18','-O2',f'-DCASE={case}','-DNATIVE_ORACLE',*defines,*includes,source,'-o',native])
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
            _command = run([native],check=False)
            assert _command.returncode == {0: 20, 1: 12, 4: 9, 5: 9, 6: 7}[case], (_command.args, _command.stdout, _command.stderr)
        if case in (0,4) and baseline:
            before=tmp_path/f'before-{case}.bc';before_obj=tmp_path/f'before-{case}.o'
            _command = run(['opt-18','-load-pass-plugin='+baseline,passes,original,'-o',before],env=env)
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr)
            _command = run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',before,'-o',before_obj])
            assert _command.returncode == 0, (_command.args, _command.stdout, _command.stderr);files[before_obj.name]=before_obj
    launch=''
    if baseline:launch+='/loader /before-0.o /before-4.o > /output/before.csv 2> /output/before.log\nmv /output/control-0.verifier /output/before-0.verifier\nmv /output/control-1.verifier /output/before-4.verifier\n'
    launch+='/loader --execute /case-0.o /case-1.o /case-4.o'+(' /case-5.o /case-6.o' if mode=='readonly' else ' /case-6.o' if mode=='nonnull' else '')+' > /output/positive.csv 2> /output/positive.log\nmv /output/control-0.verifier /output/low.verifier\nmv /output/control-1.verifier /output/high.verifier\nmv /output/control-2.verifier /output/erased.verifier\n'
    launch+='/loader /case-2.o /case-3.o'+(' /case-7.o' if mode=='readonly' else ' /case-5.o' if mode=='nonnull' else '')+' > /output/negative.csv 2> /output/negative.log\n'
    guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress((output/'candidate'/name).read_bytes()).decode())))
    expected=('20','12','9','9','7') if mode=='readonly' else ('20','12','9','7') if mode=='nonnull' else ('20','12','9')
    positive=rows('positive.csv.gz');assert len(positive)==len(expected)
    for row,value in zip(positive,expected):assert row['loaded']=='1' and row['run_error']=='0' and row['return_value']==value,row
    negative=rows('negative.csv.gz');assert len(negative)==(3 if mode in ('nonnull','readonly') else 2) and all(row['loaded']=='0' for row in negative),negative
    if mode=='readonly':
        log=gzip.decompress((output/'candidate/control-2.verifier.gz').read_bytes()).decode()
        assert 'cannot write into rdonly_' in log,log[-3000:]
    if mode=='nonnull':
        log=gzip.decompress((output/'candidate/control-2.verifier.gz').read_bytes()).decode()
        assert 'expected to be non-NULL' in log,log[-3000:]
    if baseline:
        before=rows('before.csv.gz');assert len(before)==2 and all(row['loaded']=='0' for row in before),before
        for case in (0,4):
            log=gzip.decompress((output/'candidate'/f'before-{case}.verifier.gz').read_bytes()).decode()
            expected="invalid mem access 'rdonly_mem_or_null'" if mode=='readonly' and case==0 else 'Caller passes invalid args'
            assert expected in log,log[-3000:]
