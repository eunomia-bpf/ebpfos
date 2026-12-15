"""Forward mandatory source memory requirements without changing instructions."""
from tools import toolchain
import csv
import errno
from functools import partial
import gzip
import io
import os
from pathlib import Path

import pytest
from runtime.tests.fixtures.safety_policy import build_driver, check_readonly_execution, load_objects
from tests.toolchain import libbpf
from tools.kvm_guest import case_option, guest
from tools.common import run_logged

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_required_call(request,tmp_path, *, baseline=None, extracted=False, explicit=False):
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    # The declaration and explicit variants call this function from separate tests.
    output = output / request.node.originalname.removeprefix('test_').replace('_', '-')
    output.mkdir(parents=True, exist_ok=True)
    commands = []
    build = partial(run_logged, commands=commands, record=output/'build.json',
                    record_output=True, text=True)
    driver, includes = build_driver(tmp_path, build)
    files = {'driver': driver}
    source = output/'source.c'
    source.write_bytes((ROOT/'runtime/measure/required_call.bpf.c').read_bytes())
    plugin=toolchain.path('test-btf_type_pass-plugin')
    extracted=extracted or case_option(request, '--extracted', flag=True)
    splitter=toolchain.path('test-idioms-writer_unit_test') if extracted else None
    source_flags=['-DEXPLICIT_REQUIRED'] if explicit or case_option(request, '--explicit', flag=True) else []
    arms=[('before',Path(baseline))] if baseline else []
    arms.append(('after',plugin))
    for case in range(4):
        bc=tmp_path/f'case-{case}.bc';plain=tmp_path/f'plain-{case}.o'
        build(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks', f'-DCASE={case}', *source_flags, *includes, '-emit-llvm', '-c', source, '-o', bc])
        build(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', bc, '-o', plain])
        input_bc=bc
        if extracted:
            saved=tmp_path/f'saved-{case}.bc';input_bc=tmp_path/f'unit-{case}.bc'
            original=tmp_path/f'original-{case}.bc'
            build([splitter, 'split-required', bc, 'outer', saved, input_bc])
            build(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-btf-call-types,verify', saved, '-o', original], env=dict(os.environ, EBPFOS_TYPE_BTF=str(plain)))
        for arm,producer in arms:
            typed=tmp_path/f'{arm}-{case}.bc';obj=tmp_path/f'{arm}-{case}.o'
            if extracted and arm=='before' and case==0:
                full=tmp_path/'before-full.bc';full_object=tmp_path/'before-full.o'
                build(['opt-18', '-load-pass-plugin=' + str(producer), '-passes=ebpfos-btf-call-types,verify', bc, '-o', full], env=dict(os.environ, EBPFOS_TYPE_BTF=str(plain)))
                build(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', full, '-o', full_object]);files[full_object.name]=full_object
            build(['opt-18', '-load-pass-plugin=' + str(producer), '-passes=ebpfos-btf-call-types,verify', input_bc, '-o', typed], env=dict(os.environ, EBPFOS_TYPE_BTF=str(plain)))
            if extracted:
                restored=tmp_path/f'{arm}-{case}-restored.bc'
                build([splitter, 'restore', original, 'outer', typed, restored]);typed=restored
            build(['llvm-diff-18', bc, typed])
            build(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', typed, '-o', obj]);files[obj.name]=obj
    names = [f'after-{case}' for case in range(4)]
    profiles = load_objects(tmp_path, image, output, files, names, 'loads', component=False)
    refusals = {
        'safe': {'after-1': 'safe policy: unsatisfied argument contract for leaf arg#0',
                 'after-3': 'safe policy: unsatisfied argument contract for outer arg#0'},
        'livepatch': {} if source_flags else {'after-1': "invalid mem access 'mem_or_null'"},
    }
    for policy, records in profiles.items():
        for name, (row, log) in records.items():
            detail = (policy, row, log[-1000:])
            if reason := refusals[policy].get(name):
                assert row['loaded'] == '0' and int(row['error']) == -errno.EACCES, detail
                assert any(line.endswith(reason) for line in log.splitlines()), detail
            else:
                assert row['loaded'] == '1' and row['error'] == '0', detail

    check_readonly_execution(tmp_path, output, image, files, {'after-0': 7, 'after-2': 9})

    if not baseline:
        return
    loader = tmp_path/'loader'
    build(['cc', '-O2', '-static', *includes, ROOT/'runtime/measure/owned_scalar_load.c',
           libbpf(), '-lelf', '-lz', '-lzstd', '-o', loader])
    inputs = {'loader': loader, 'before-0.o': files['before-0.o']}
    launch = 'set -e\n'
    if extracted:
        inputs['before-full.o'] = files['before-full.o']
        launch += ('/loader --execute /before-full.o > /output/before-full.csv 2> /output/before-full.log\n'
                   'mv /output/control-0.verifier /output/before-full.verifier\n')
    launch += ('/loader /before-0.o > /output/before.csv 2> /output/before.log\n'
               'mv /output/control-0.verifier /output/before.verifier\n')
    guest(tmp_path/'guest', output, image.resolve(), inputs, launch, 'candidate',
          memory_mib=2048, timeout_seconds=240, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'candidate'/f'{name}.gz').read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    if extracted:
        full, = csv.DictReader(io.StringIO(read('before-full.csv')))
        assert full['loaded'] == '1' and full['run_error'] == '0' and full['return_value'] == '7', full
    before, = csv.DictReader(io.StringIO(read('before.csv')))
    assert before['loaded'] == '0', before
    log = read('before.verifier')
    assert 'expected to be non-NULL' in log and 'Caller passes invalid args' in log, log[-3000:]
