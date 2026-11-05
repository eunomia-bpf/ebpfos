"""Verify F's default type permission without executing any task-field writer."""
from tools import toolchain
import csv
import gzip
import io
import json
from pathlib import Path
import sys
import subprocess

import pytest

from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.eval.whole_image.runtime_scopes import record_runtime_scopes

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
        result = subprocess.run(list(map(str, arguments)), capture_output=True, text=True)
        commands.append(dict(argv=list(map(str, arguments)), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (output / 'build.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()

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
    guest(tmp_path / 'guest', output, image.resolve(), files,
          '/loader > /output/results.csv 2> /output/loader.log\necho $? > /output/result\n',
          'run', memory_mib=2048, timeout_seconds=240, retire_staging=True)
    assert gzip.decompress((output / 'run/result.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (output / 'run/results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 9
    assert all(row['loaded'] == row['expected'] for row in rows)

    for case, owner in [('new_scalar_field', 'entry'), ('callee_authority', 'writer')]:
        log = gzip.decompress((output / 'run' / (case + '.verifier.gz')).read_bytes()).decode()
        record = dict(function='entry', verifier_scope_options=[])
        record_runtime_scopes(record, log)
        assert record['function_verifier_scope_options'].get(owner) == ['F']
        assert record['scope_runtime_options'] == (['F'] if owner == 'entry' else [])
        assert not record['scope_runtime_unmapped']
