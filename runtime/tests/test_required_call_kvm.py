"""Forward mandatory source memory requirements without changing instructions."""
from tools import toolchain
import csv
import gzip
import io
import os
from pathlib import Path

import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import case_option, guest
from tools.common import run_logged

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_required_call(request,tmp_path, *, baseline=None, extracted=False, explicit=False):
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    output=output/'required-call';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    loader=tmp_path/'loader';run_logged(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], env=None, commands=commands, record=output / 'build.json', record_output=True, text=True)
    files={'loader':loader};source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/required_call.bpf.c').read_bytes())
    plugin=toolchain.path('test-btf_type_pass-plugin')
    extracted=extracted or case_option(request, '--extracted', flag=True)
    splitter=toolchain.path('test-idioms-writer_unit_test') if extracted else None
    source_flags=['-DEXPLICIT_REQUIRED'] if explicit or case_option(request, '--explicit', flag=True) else []
    arms=[('before',Path(baseline))] if baseline else []
    arms.append(('after',plugin))
    for case in range(4):
        bc=tmp_path/f'case-{case}.bc';plain=tmp_path/f'plain-{case}.o'
        run_logged(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks', f'-DCASE={case}', *source_flags, *includes, '-emit-llvm', '-c', source, '-o', bc], env=None, commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_logged(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', bc, '-o', plain], env=None, commands=commands, record=output / 'build.json', record_output=True, text=True)
        input_bc=bc
        if extracted:
            saved=tmp_path/f'saved-{case}.bc';input_bc=tmp_path/f'unit-{case}.bc'
            original=tmp_path/f'original-{case}.bc'
            run_logged([splitter, 'split-required', bc, 'outer', saved, input_bc], env=None, commands=commands, record=output / 'build.json', record_output=True, text=True)
            run_logged(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-btf-call-types,verify', saved, '-o', original], env=dict(os.environ, EBPFOS_TYPE_BTF=str(plain)), commands=commands, record=output / 'build.json', record_output=True, text=True)
        for arm,producer in arms:
            typed=tmp_path/f'{arm}-{case}.bc';obj=tmp_path/f'{arm}-{case}.o'
            if extracted and arm=='before' and case==0:
                full=tmp_path/'before-full.bc';full_object=tmp_path/'before-full.o'
                run_logged(['opt-18', '-load-pass-plugin=' + str(producer), '-passes=ebpfos-btf-call-types,verify', bc, '-o', full], env=dict(os.environ, EBPFOS_TYPE_BTF=str(plain)), commands=commands, record=output / 'build.json', record_output=True, text=True)
                run_logged(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', full, '-o', full_object], env=None, commands=commands, record=output / 'build.json', record_output=True, text=True);files[full_object.name]=full_object
            run_logged(['opt-18', '-load-pass-plugin=' + str(producer), '-passes=ebpfos-btf-call-types,verify', input_bc, '-o', typed], env=dict(os.environ, EBPFOS_TYPE_BTF=str(plain)), commands=commands, record=output / 'build.json', record_output=True, text=True)
            if extracted:
                restored=tmp_path/f'{arm}-{case}-restored.bc'
                run_logged([splitter, 'restore', original, 'outer', typed, restored], env=None, commands=commands, record=output / 'build.json', record_output=True, text=True);typed=restored
            run_logged(['llvm-diff-18', bc, typed], env=None, commands=commands, record=output / 'build.json', record_output=True, text=True)
            run_logged(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', typed, '-o', obj], env=None, commands=commands, record=output / 'build.json', record_output=True, text=True);files[obj.name]=obj
    launch=''
    if extracted and baseline:launch+='/loader --execute /before-full.o > /output/before-full.csv 2> /output/before-full.log\nmv /output/control-0.verifier /output/before-full.verifier\n'
    if baseline:launch+='/loader /before-0.o > /output/before.csv 2> /output/before.log\nmv /output/control-0.verifier /output/before.verifier\n'
    launch+='/loader --execute /after-0.o /after-2.o > /output/positive.csv 2> /output/positive.log\nmv /output/control-0.verifier /output/object.verifier\nmv /output/control-1.verifier /output/nullable.verifier\n'
    launch+='/loader /after-1.o /after-3.o > /output/negative.csv 2> /output/negative.log\n'
    guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress((output/'candidate'/name).read_bytes()).decode())))
    positive=rows('positive.csv.gz');assert len(positive)==2
    for row,expected in zip(positive,('7','9')):assert row['loaded']=='1' and row['run_error']=='0' and row['return_value']==expected,row
    negative=rows('negative.csv.gz');assert len(negative)==2 and all(row['loaded']=='0' for row in negative),negative
    if baseline:
        if extracted:
            full=rows('before-full.csv.gz');assert len(full)==1 and full[0]['loaded']=='1' and full[0]['return_value']=='7' and full[0]['run_error']=='0',full
        before=rows('before.csv.gz');assert len(before)==1 and before[0]['loaded']=='0',before
        log=gzip.decompress((output/'candidate'/'before.verifier.gz').read_bytes()).decode()
        assert 'expected to be non-NULL' in log and 'Caller passes invalid args' in log,log[-3000:]
