"""Compile ownership from source, then verify and execute with its emitted tag."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import build, libbpf
from tools.kvm_guest import guest
from tools.common import run_recorded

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

    def run(arguments, **options):
        result = subprocess.run(list(map(str, arguments)), capture_output=True, text=True, **options)
        commands.append(dict(argv=list(map(str, arguments)), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (output / 'build.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result

    source = ROOT / 'runtime/measure/owned_type_source.bpf.c'
    before = tmp_path / 'before.o'
    bitcode = tmp_path / 'source.bc'
    run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-c', source, '-o', before], commands, output / 'build.json')
    run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-emit-llvm', '-c', source, '-o', bitcode], commands, output / 'build.json')
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(before))
    prepared = tmp_path / 'prepared'
    units = build('whole_kernel/batch_units.cpp')
    run_recorded([units, '--input', bitcode, '--out', prepared, '--prepare', '--preserve-source-bodies'], commands, output / 'build.json', env=env)
    extracted = tmp_path / 'units'
    run_recorded([units, '--input', prepared / 'linked.bc', '--out', extracted, '--select-function=control', '--direct-call-closure'], commands, output / 'build.json', env=env)
    inventory = list(csv.DictReader((extracted / 'functions-0.tsv').open(), delimiter='\t'))
    index = next(row['id'] for row in inventory if row['function'] == 'control')
    driven = tmp_path / 'driven.bc'
    run_recorded([build('whole_kernel/batch_driver.cpp'), '--input', extracted / (index + '.bc'), '--entry', 'control', '--btf', before, '--out', driven], commands, output / 'build.json', env=env)
    after = tmp_path / 'after.o'
    run_recorded([build('whole_kernel/bpf_codegen.cpp'), driven, '-o', after], commands, output / 'build.json', env=env)
    loader = tmp_path / 'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json')
    guest(tmp_path / 'guest', output, image.resolve(),
          {'loader': loader, 'before.o': before, 'after.o': after},
          '/loader --execute /before.o /after.o > /output/results.csv 2> /output/loader.log\n',
          'run', memory_mib=2048, timeout_seconds=240, retire_staging=True)
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (output / 'run/results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 2
    assert rows[0]['loaded'] == '0', rows
    assert rows[1]['loaded'] == '1' and rows[1]['run_error'] == '0' and rows[1]['return_value'] == '7', rows
