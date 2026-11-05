"""Use a production-emitted field fact on an actual native module object."""
from tools import toolchain
import csv
import gzip
import io
import os
from pathlib import Path
import shutil

import pytest

from tests.toolchain import libbpf
from tools.aot.elf import btf_types
from tools.kvm_guest import guest
from tools.common import run_logged as run_recorded

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_field_range_native(request, tmp_path, *, kernel_build=None, kernel_source=None):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    if not kernel_build or not kernel_source:
        pytest.skip('set BPF_FIELD_KERNEL_BUILD, BPF_FIELD_KERNEL_SOURCE')
    output = output / 'field-range-native'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    includes = ['-I' + str(library.parent.parent / 'uapi'),
                '-I' + str(ROOT / 'kernel/tools/lib'), '-I/usr/include/x86_64-linux-gnu']
    commands = []

    native = tmp_path / 'native'
    native.mkdir()
    shutil.copy(ROOT / 'runtime/measure/field_range_native.c', native / 'field_range_native.c')
    (native / 'Makefile').write_text('obj-m += field_range_native.o\n')
    run_recorded(['make', '-C', kernel_source, 'O=' + kernel_build, 'LLVM=-18', 'modules_prepare'], commands=commands, record=output / 'build.json', record_output=True, text=True)
    run_recorded(['make', '-C', kernel_source, 'O=' + kernel_build, 'M=' + str(native), 'LLVM=-18', 'KBUILD_EXTRA_SYMBOLS=' + str(Path(kernel_build) / 'vmlinux.symvers'), '-j2', 'modules'], commands=commands, record=output / 'build.json', record_output=True, text=True)
    source = ROOT / 'runtime/measure/field_range_native.c'
    run_recorded(['clang-18', '-target', 'bpf', '-DBPF_SOURCE', '-O2', '-g', *includes, '-c', source, '-o', tmp_path / 'reference.o'], commands=commands, record=output / 'build.json', record_output=True, text=True)
    run_recorded(['clang-18', '-target', 'bpf', '-DBPF_SOURCE', '-O2', '-g', *includes, '-emit-llvm', '-c', source, '-o', tmp_path / 'source.bc'], commands=commands, record=output / 'build.json', record_output=True, text=True)
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(tmp_path / 'reference.o'))
    units = toolchain.path('test-whole_kernel-batch_units')
    run_recorded([units, '--input', tmp_path / 'source.bc', '--out', tmp_path / 'prepared', '--prepare', '--preserve-source-bodies'], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    run_recorded([units, '--input', tmp_path / 'prepared/linked.bc', '--out', tmp_path / 'units', '--select-function=control', '--direct-call-closure'], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    rows = list(csv.DictReader((tmp_path / 'units/functions-0.tsv').open(), delimiter='\t'))
    index = next(row['id'] for row in rows if row['function'] == 'control')
    run_recorded([toolchain.path('test-whole_kernel-batch_driver'), '--input', tmp_path / 'units' / (index + '.bc'), '--entry', 'control', '--btf', tmp_path / 'reference.o', '--out', tmp_path / 'driven.bc'], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    harness = toolchain.path('test-tests-field_native_entry')
    codegen = toolchain.path('test-whole_kernel-bpf_codegen')
    files = {'field_range_native.ko': native / 'field_range_native.ko'}
    for tag in range(2):
        bitcode, obj = tmp_path / f'case-{tag}.bc', tmp_path / f'case-{tag}.o'
        run_recorded([harness, tmp_path / 'driven.bc', bitcode, tag], commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_recorded([codegen, bitcode, '-o', obj], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
        tags = [t['name'] for t in btf_types(obj).values() if t['kind'] == 17 and t['name'].startswith('field:umax:')]
        assert tags == (['field:umax:7'] if tag else []), tags
        files[obj.name] = obj
    loader = tmp_path / 'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands=commands, record=output / 'build.json', record_output=True, text=True)
    files['loader'] = loader
    guest(tmp_path / 'guest', output, image.resolve(), files,
          'insmod /field_range_native.ko\necho $? > /output/module-status\n'
          'cat /sys/module/field_range_native/parameters/native_result > /output/native-result\n'
          '/loader --execute /case-0.o /case-1.o > /output/results.csv 2> /output/loader.log\n',
          'run', memory_mib=2048, timeout_seconds=300, retire_staging=True)
    assert gzip.decompress((output / 'run/module-status.gz').read_bytes()).strip() == b'0'
    native_result = int(gzip.decompress((output / 'run/native-result.gz').read_bytes()))
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (output / 'run/results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 2 and rows[0]['loaded'] == '0', rows
    assert rows[1]['loaded'] == '1' and rows[1]['run_error'] == '0' and int(rows[1]['return_value']) == native_result == 49, rows
