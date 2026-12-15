"""Check field requests and operator grants without running task-field writers."""
import csv
import errno
import gzip
from pathlib import Path
import sys

import pytest

from tests.toolchain import libbpf
from tools import toolchain
from tools.kvm_guest import guest
from tools.common import run_logged

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_type_authority_default(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output = output / 'type-authority'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    includes = ['-I' + str(library.parent.parent / 'uapi'),
                '-I' + str(ROOT / 'kernel/tools/lib'),
                '-I/usr/include/x86_64-linux-gnu']
    commands = []

    def build(arguments):
        run_logged(arguments, commands=commands, record=output/'build.json',
                   record_output=True, text=True)

    binder = tmp_path / 'field-authority.o'
    build([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'field-authority-host-plain.o', '--output', binder])
    loader = tmp_path / 'loader'
    build(['clang++-18', '-std=c++17', '-O2', '-static', *includes,
           toolchain.path('guest-runtime-measure-type_authority_load.o'), binder, library,
           '-lelf', '-lz', '-lzstd', '-o', loader])
    files = {'loader': loader}
    for case in range(6):
        obj = tmp_path / f'case-{case}.o'
        build(['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE=' + str(case),
               *includes, '-c', ROOT / 'runtime/measure/type_authority.bpf.c', '-o', obj])
        files[obj.name] = obj

    launch = 'set -e\n'
    for policy in ('safe', 'livepatch'):
        launch += f'/loader {policy} > /output/{policy}.csv 2> /output/{policy}.log\n'
    for label in ('default', 'flags', 'pid'):
        grant = '' if label == 'default' else f'ebpfos_safe_writes=task_struct.{label}'
        guest(tmp_path / 'guest', output, image.resolve(), files, launch, label,
              kernel_args=grant, memory_mib=2048, timeout_seconds=240, retire_staging=True)
        directory = output / label
        with gzip.open(directory / 'cmdline.gz', 'rt') as stream:
            grants = [arg for arg in stream.read().split() if arg.startswith('ebpfos_safe_writes=')]
            assert grants == ([grant] if grant else [])
        with gzip.open(directory / 'launch.rc.gz', 'rt') as stream:
            assert stream.read().strip() == '0'
        for policy in ('safe', 'livepatch'):
            check_requests(directory, policy)


def check_requests(directory, policy):
    permitted = {
        'default': set(),
        'flags': {'original_field'},
        'pid': {'existing_second_field', 'callee_authority'},
    }
    names = ('original_field', 'existing_second_field', 'new_scalar_field', 'typed_pointer',
             'forged_pointer', 'partial_pointer', 'missing_authority', 'wrong_function',
             'callee_other_field', 'callee_authority')
    with gzip.open(directory / f'{policy}.csv.gz', 'rt') as stream:
        for name, row in zip(names, csv.DictReader(stream), strict=True):
            assert row['case'] == name, row
            with gzip.open(directory / f'{policy}-{name}.verifier.gz', 'rt') as log:
                text = log.read()
            detail = (directory.name, policy, row, text[-1000:])
            allowed = policy == 'livepatch' or name in permitted[directory.name]
            if allowed:
                assert row['loaded'] == '1' and row['error'] == '0', detail
            else:
                assert row['loaded'] == '0' and int(row['error']) == -errno.EACCES, detail
                assert 'safe policy: write to non-allowlisted shared field' in text, detail
            # The retired type-wide grant must never account for a load.
            assert 'relies on verifier option F' not in text, detail
