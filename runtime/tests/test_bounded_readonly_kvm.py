"""Check mandatory reads and bounded offsets against the original source."""
import errno
import os
import shutil
from functools import partial

import pytest

from runtime.tests.fixtures.safety_policy import check_readonly_arguments
from tests.toolchain import ROOT, libbpf
from tools import toolchain
from tools.common import run_logged


@pytest.mark.guest
def test_bounded_readonly(request, tmp_path):
    masked = 'safe policy: unsatisfied argument contract for masked arg#0'
    refusals = {
        2: (-errno.EACCES, 'value_size=32 off=8 size=32', masked),
        3: (-errno.EACCES, 'R1=0', masked),
        7: (-errno.EINVAL, 'unbounded min value is not allowed'),
        8: (-errno.EACCES, 'value_size=32 off=-8 size=8'),
    }
    check_source(request, tmp_path, 'bounded', {0: 11, 1: 11, 4: 9, 5: 5, 6: 9, 9: 32},
                 refusals, livepatch=(7, 8))


@pytest.mark.guest
def test_mandatory_readonly(request, tmp_path):
    outer = 'safe policy: unsatisfied argument contract for outer arg#0'
    refusals = {
        1: (-errno.EACCES, 'R1=0', outer),
        3: (-errno.EACCES, 'value_size=2 off=0 size=4', outer),
        4: (-errno.EACCES, 'Validating probe() func#1...', outer),
    }
    check_source(request, tmp_path, 'mandatory', {0: 7, 2: 9, 5: 12}, refusals)


def check_source(request, tmp_path, group, positive, refusals, *, livepatch=()):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output = output / f'{group}-readonly'
    output.mkdir(parents=True, exist_ok=True)
    run = partial(run_logged, commands=[], record=output/'commands.json', record_output=True, text=True)
    source = output/'source.c'
    shutil.copyfile(ROOT/f'runtime/measure/{group}_readonly.bpf.c', source)
    plugin = output/'producer.so'
    shutil.copy2(toolchain.path('test-btf_type_pass-plugin'), plugin)
    includes = ['-I'+str(libbpf().parent.parent/'uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                '-I/usr/include/x86_64-linux-gnu']
    llc = ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj']
    files = {}
    for case in sorted(positive.keys() | refusals.keys()):
        original, plain = tmp_path/f'case-{case}.bc', tmp_path/f'plain-{case}.o'
        typed, obj = tmp_path/f'typed-{case}.bc', tmp_path/f'case-{case}.o'
        common = ['clang-18', '-O2', f'-DCASE={case}', *includes]
        debug = ['-g', '-fno-delete-null-pointer-checks']
        if group == 'bounded':
            debug.append('-fno-unroll-loops')
        run([*common, *debug, '-target', 'bpf', '-emit-llvm', '-c', source, '-o', original])
        run([*llc, original, '-o', plain])
        run(['opt-18', '-load-pass-plugin='+str(plugin), '-passes=ebpfos-btf-call-types,verify',
             original, '-o', typed], env=dict(os.environ, EBPFOS_TYPE_BTF=str(plain)))
        run(['llvm-diff-18', original, typed])
        run([*llc, typed, '-o', obj])
        files[obj.name] = obj
        if case in positive:
            native = tmp_path/f'native-{case}'
            flags = debug if group == 'bounded' else []
            run([*common, *flags, '-DNATIVE_ORACLE', source, '-o', native])
            run([native], expected=positive[case])
    check_readonly_arguments(tmp_path, output, image, files, positive, refusals, livepatch=livepatch)
