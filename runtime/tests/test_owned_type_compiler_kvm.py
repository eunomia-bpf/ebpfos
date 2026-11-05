"""Compile ownership from source, then verify and execute with its emitted tag."""
from tools import toolchain
import csv
import gzip
import io
import os
from pathlib import Path

import pytest

from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.common import run_logged as run_recorded

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_owned_type_compiler(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output = output / 'owned-type-compiler'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    includes = ['-I' + str(library.parent.parent / 'uapi'),
                '-I' + str(ROOT / 'kernel/tools/lib'),
                '-I/usr/include/x86_64-linux-gnu']
    commands = []

    source = ROOT / 'runtime/measure/owned_type_source.bpf.c'
    before = tmp_path / 'before.o'
    bitcode = tmp_path / 'source.bc'
    run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-c', source, '-o', before], commands=commands, record=output / 'build.json', record_output=True, text=True)
    run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-emit-llvm', '-c', source, '-o', bitcode], commands=commands, record=output / 'build.json', record_output=True, text=True)
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(before))
    prepared = tmp_path / 'prepared'
    units = toolchain.path('test-whole_kernel-batch_units')
    run_recorded([units, '--input', bitcode, '--out', prepared, '--prepare', '--preserve-source-bodies'], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    extracted = tmp_path / 'units'
    run_recorded([units, '--input', prepared / 'linked.bc', '--out', extracted, '--select-function=control', '--direct-call-closure'], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    inventory = list(csv.DictReader((extracted / 'functions-0.tsv').open(), delimiter='\t'))
    index = next(row['id'] for row in inventory if row['function'] == 'control')
    driven = tmp_path / 'driven.bc'
    run_recorded([toolchain.path('test-whole_kernel-batch_driver'), '--input', extracted / (index + '.bc'), '--entry', 'control', '--btf', before, '--out', driven], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    after = tmp_path / 'after.o'
    run_recorded([toolchain.path('test-whole_kernel-bpf_codegen'), driven, '-o', after], env=env, commands=commands, record=output / 'build.json', record_output=True, text=True)
    loader = tmp_path / 'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands=commands, record=output / 'build.json', record_output=True, text=True)
    guest(tmp_path / 'guest', output, image.resolve(),
          {'loader': loader, 'before.o': before, 'after.o': after},
          '/loader --execute /before.o /after.o > /output/results.csv 2> /output/loader.log\n',
          'run', memory_mib=2048, timeout_seconds=240, retire_staging=True)
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (output / 'run/results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 2
    assert rows[0]['loaded'] == '0', rows
    assert rows[1]['loaded'] == '1' and rows[1]['run_error'] == '0' and rows[1]['return_value'] == '7', rows
