"""Check field range emission and execute the same controls under both policies."""
from tools import toolchain
import csv
import gzip
import io
import os
from functools import partial
from pathlib import Path

import pytest

from runtime.tests.fixtures.safety_policy import build_driver, check_readonly_execution
from tests.toolchain import libbpf
from tools.aot.elf import btf_types
from tools.kvm_guest import guest
from tools.common import run_logged

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_field_range_compiler(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output = output / 'field-range-compiler'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    includes = ['-I' + str(library.parent.parent / 'uapi'),
                '-I' + str(ROOT / 'kernel/tools/lib'), '-I/usr/include/x86_64-linux-gnu']
    run = partial(run_logged, commands=[], record=output / 'build.json',
                  record_output=True, text=True)

    units, driver = toolchain.path('test-whole_kernel-batch_units'), toolchain.path('test-whole_kernel-batch_driver')
    codegen = toolchain.path('test-whole_kernel-bpf_codegen')
    files = {}
    expected = {f'case-{i}': value for i, value in enumerate((7, 8, 7, 8))}
    for case, name in enumerate(expected):
        folder = tmp_path / str(case)
        folder.mkdir()
        source = ROOT / 'runtime/measure/field_range_source.bpf.c'
        flags = ['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE=' + str(case), *includes]
        run([*flags, '-c', source, '-o', folder / 'reference.o'])
        run([*flags, '-emit-llvm', '-c', source, '-o', folder / 'source.bc'])
        env = dict(os.environ, EBPFOS_TYPE_BTF=str(folder / 'reference.o'))
        run([units, '--input', folder / 'source.bc', '--out', folder / 'prepared', '--prepare', '--preserve-source-bodies'], env=env)
        run([units, '--input', folder / 'prepared/linked.bc', '--out', folder / 'units', '--select-function=control', '--direct-call-closure'], env=env)
        rows = list(csv.DictReader((folder / 'units/functions-0.tsv').open(), delimiter='\t'))
        index = next(row['id'] for row in rows if row['function'] == 'control')
        run([driver, '--input', folder / 'units' / (index + '.bc'), '--entry', 'control', '--btf', folder / 'reference.o', '--out', folder / 'driven.bc'], env=env)
        obj = tmp_path / f'{name}.o'
        run([codegen, folder / 'driven.bc', '-o', obj], env=env)
        tags = [t for t in btf_types(obj).values() if t['kind'] == 17 and t['name'].startswith('field:umax:')]
        assert [t['name'] for t in tags] == (['field:umax:7'] if case == 0 else ['field:umax:15'] if case == 1 else []), (case, tags)
        files[obj.name] = obj
    loader = tmp_path / 'loader'
    run(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader])
    files['loader'] = loader
    guest(tmp_path / 'guest', output, image.resolve(), files,
          '/loader --execute /case-0.o /case-1.o /case-2.o /case-3.o > /output/results.csv 2> /output/loader.log\n',
          'run', memory_mib=2048, timeout_seconds=240, retire_staging=True)
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (output / 'run/results.csv.gz').read_bytes()).decode())))
    for row, (name, value) in zip(rows, expected.items(), strict=True):
        assert row['case'] == f'/{name}.o' and row['loaded'] == '1', row
        assert row['error'] == row['run_error'] == '0' and int(row['return_value']) == value, row

    files['driver'], _ = build_driver(tmp_path, run)
    check_readonly_execution(tmp_path, output, image, files, expected)
