"""Exercise the upstream owned-scalar rule and its unchanged typed accesses."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import libbpf
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_owned_scalar_rule(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output = output / 'owned-scalar'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    commands = []

    def build(arguments):
        arguments = list(map(str, arguments))
        result = subprocess.run(arguments, capture_output=True, text=True)
        commands.append(dict(argv=arguments, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (output / 'build.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()

    loader = tmp_path / 'loader'
    build(['cc', '-O2', '-static', '-I' + str(library.parent.parent / 'uapi'),
           '-I' + str(ROOT / 'kernel/tools/lib'),
           ROOT / 'runtime/measure/owned_scalar_load.c', library,
           '-lelf', '-lz', '-lzstd', '-o', loader])
    files = {'loader': loader}
    for case in range(25):
        obj = tmp_path / f'case-{case}.o'
        build(['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE=' + str(case),
               '-I/usr/include/x86_64-linux-gnu',
               '-I' + str(ROOT / 'kernel/tools/lib'), '-c',
               ROOT / 'runtime/measure/owned_scalar.bpf.c', '-o', obj])
        files[obj.name] = obj
    launch = '/loader --execute ' + ' '.join(f'/case-{i}.o' for i in range(25))
    launch += ' > /output/results.csv 2> /output/loader.log\n'
    guest(tmp_path / 'guest', output, image.resolve(), files, launch, 'run',
          memory_mib=2048, timeout_seconds=240, retire_staging=True)
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (output / 'run/results.csv.gz').read_bytes()).decode())))
    # NORULE removed the pointer-store refusal; case 16 is a positive control.
    expected = {0: 7, 1: 7, 2: 7, 7: 0, 9: 7, 10: 0, 15: 0, 16: 0, 19: 7}
    assert len(rows) == 25
    for case, row in enumerate(rows):
        assert row['case'] == f'/case-{case}.o'
        assert (row['loaded'] == '1') == (case in expected), row
        if case in expected:
            assert int(row['run_error']) == 0, row
            assert int(row['return_value']) == expected[case], row
