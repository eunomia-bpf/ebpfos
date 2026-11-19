"""Check range reads and preservation at scalar, nested and opaque writes."""
import csv
import gzip
import io
from pathlib import Path

import pytest

from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.common import run_logged

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
def test_field_range_rule(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output = output / 'field-range'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    includes = ['-I' + str(library.parent.parent / 'uapi'),
                '-I' + str(ROOT / 'kernel/tools/lib'), '-I/usr/include/x86_64-linux-gnu']
    commands = []

    def build(arguments):
        run_logged(arguments, commands=commands, record=output/'build.json',
                   record_output=True, text=True)

    loader = tmp_path / 'loader'
    build(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c',
           library, '-lelf', '-lz', '-lzstd', '-o', loader])
    files = {'loader': loader}
    for case in range(14):
        obj = tmp_path / f'case-{case}.o'
        build(['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE=' + str(case),
               *includes, '-c', ROOT / 'runtime/measure/field_range.bpf.c', '-o', obj])
        files[obj.name] = obj
    launch = '/loader --execute ' + ' '.join(f'/case-{i}.o' for i in range(14))
    launch += ' > /output/results.csv 2> /output/loader.log\n'
    guest(tmp_path / 'guest', output, image.resolve(), files, launch, 'run',
          memory_mib=2048, timeout_seconds=240, retire_staging=True)
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (output / 'run/results.csv.gz').read_bytes()).decode())))
    expected = {0: 7, 7: 7, 8: None, 11: 0, 13: 7}
    assert len(rows) == 14
    for case, row in enumerate(rows):
        assert (row['loaded'] == '1') == (case in expected), row
        if case in expected:
            assert row['run_error'] == '0', row
            value = int(row['return_value'])
            assert 0 <= value <= 7 and (expected[case] is None or value == expected[case]), row
