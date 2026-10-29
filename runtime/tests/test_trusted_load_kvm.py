"""W1: privileged preparation and execution without a verifier safety claim."""
import csv
from collections import Counter
import gzip
import io
import json
import os
from pathlib import Path

import pytest

from tools.kvm_guest import guest


@pytest.mark.guest
@pytest.mark.parametrize('recursion_only', [False, True], ids=['full', 'recursion'])
def test_trusted_load(request, tmp_path, recursion_only):
    inputs = os.environ.get('EBPFOS_TRUSTED_LOAD_INPUTS')
    if not inputs:
        pytest.skip('set EBPFOS_TRUSTED_LOAD_INPUTS to the compiled controller and static bpftool')
    inputs = Path(inputs)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    option = '--recursion-only' if recursion_only else ''
    launch = f'''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
echo $? > /output/insmod.rc
/trusted-load {option} > /output/controller.stdout 2> /output/controller.stderr
echo $? > /output/controller.rc
'''
    guest(tmp_path, output, image,
          {'trusted-load': inputs/'trusted-load', 'bpftool': inputs/'bpftool',
           'fixture.ko': inputs/'module/trusted_load_fixture.ko'},
          launch, 'trusted-load', memory_mib=2048, timeout_seconds=180,
          retire_staging=True)

    def read(name):
        return gzip.decompress((output/'trusted-load'/(name+'.gz')).read_bytes()).decode()

    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    rows = list(csv.DictReader(io.StringIO(read('trusted-load.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    assert 'recursive call' in read('w4_recursive_v.log')
    assert 'trusted kernel tier: safety proof skipped' in read('w4_recursive_t.log')
    programs = json.loads(read('tiers.json'))
    expected = {'verified': 1, 'trusted': 2} if recursion_only else {'verified': 1, 'trusted': 5, 'native': 1}
    assert Counter(row['tier'] for row in programs) == expected
