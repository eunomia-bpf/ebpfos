"""Trusted native varargs preserve the source call; ordinary proof still refuses."""
import csv
import gzip
import io
import os
from pathlib import Path

import pytest

from tools.kvm_guest import guest


@pytest.mark.guest
def test_trusted_native_varargs(request, tmp_path):
    inputs = os.environ.get('EBPFOS_AOT_VARARGS_INPUTS')
    if not inputs:
        pytest.skip('set EBPFOS_AOT_VARARGS_INPUTS to the matching fixture and controller')
    inputs = Path(inputs)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    guest(tmp_path, output, image,
          {'fixture.ko': inputs/'aot_varargs.ko', 'check': inputs/'varargs-check'},
          '''/bin/busybox insmod /fixture.ko > /output/module.stdout 2> /output/module.stderr
echo $? > /output/module.rc
/check > /output/check.stdout 2> /output/check.stderr
echo $? > /output/check.rc
''', 'aot-varargs', memory_mib=2048, timeout_seconds=120, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'aot-varargs'/(name+'.gz')).read_bytes()).decode()

    assert read('module.rc').strip() == '0', read('module.stderr')
    assert read('check.rc').strip() == '0', read('check.stderr')
    rows = list(csv.DictReader(io.StringIO(read('varargs.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    assert 'variable args is unsupported' in read('verified.log')
    assert 'trusted kernel tier: safety proof skipped' in read('trusted.log')
