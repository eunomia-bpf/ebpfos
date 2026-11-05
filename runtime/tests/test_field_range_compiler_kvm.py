"""Check whole-source range emission before adding its verifier consumer."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import build, libbpf
from tests.compiler.btf import btf_types
from tools.kvm_guest import guest
from tools.common import run_recorded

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
    commands = []

    def run(arguments, **options):
        result = subprocess.run(list(map(str, arguments)), capture_output=True, text=True, **options)
        commands.append(dict(argv=list(map(str, arguments)), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (output / 'build.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result

    units, driver = build('whole_kernel/batch_units.cpp'), build('whole_kernel/batch_driver.cpp')
    codegen = build('whole_kernel/bpf_codegen.cpp')
    files = {}
    for case in range(4):
        folder = tmp_path / str(case)
        folder.mkdir()
        source = ROOT / 'runtime/measure/field_range_source.bpf.c'
        flags = ['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE=' + str(case), *includes]
        run_recorded([*flags, '-c', source, '-o', folder / 'reference.o'], commands, output / 'build.json')
        run_recorded([*flags, '-emit-llvm', '-c', source, '-o', folder / 'source.bc'], commands, output / 'build.json')
        env = dict(os.environ, EBPFOS_TYPE_BTF=str(folder / 'reference.o'))
        run_recorded([units, '--input', folder / 'source.bc', '--out', folder / 'prepared', '--prepare', '--preserve-source-bodies'], commands, output / 'build.json', env=env)
        run_recorded([units, '--input', folder / 'prepared/linked.bc', '--out', folder / 'units', '--select-function=control', '--direct-call-closure'], commands, output / 'build.json', env=env)
        rows = list(csv.DictReader((folder / 'units/functions-0.tsv').open(), delimiter='\t'))
        index = next(row['id'] for row in rows if row['function'] == 'control')
        run_recorded([driver, '--input', folder / 'units' / (index + '.bc'), '--entry', 'control', '--btf', folder / 'reference.o', '--out', folder / 'driven.bc'], commands, output / 'build.json', env=env)
        obj = tmp_path / f'case-{case}.o'
        run_recorded([codegen, folder / 'driven.bc', '-o', obj], commands, output / 'build.json', env=env)
        tags = [t for t in btf_types(obj).values() if t['kind'] == 17 and t['name'].startswith('field:umax:')]
        assert [t['name'] for t in tags] == (['field:umax:7'] if case == 0 else ['field:umax:15'] if case == 1 else []), (case, tags)
        files[obj.name] = obj
    loader = tmp_path / 'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'build.json')
    files['loader'] = loader
    guest(tmp_path / 'guest', output, image.resolve(), files,
          '/loader --execute /case-0.o /case-1.o /case-2.o /case-3.o > /output/results.csv 2> /output/loader.log\n',
          'run', memory_mib=2048, timeout_seconds=240, retire_staging=True)
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (output / 'run/results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 4
    assert all(row['loaded'] == '1' and row['run_error'] == '0' and
               int(row['return_value']) == (8 if case in (1, 3) else 7) for case, row in enumerate(rows)), rows
