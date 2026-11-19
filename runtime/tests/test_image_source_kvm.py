"""Trusted native entry calls execute an unmodified Linux function's BPF body."""
import argparse
import csv
import gzip
import io
from pathlib import Path

import pytest

from tools.kvm_guest import case_arguments, guest


def options(request):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path)
    parser.add_argument('--module', type=Path)
    parser.add_argument('--callback', action='store_true')
    parser.add_argument('--target')
    parser.add_argument('--expect-trusted-callx', choices=('0', '1'), default='1')
    return parser.parse_args(case_arguments(request.config.getoption('--guest-config'), __file__) or [])


@pytest.mark.guest
def test_image_source(request, tmp_path):
    args = options(request)
    inputs = args.inputs
    if inputs is None:
        pytest.skip('add prepared Linux-source image inputs to --guest-config for this test file')
    output = request.config.getoption('--guest-results')
    output.mkdir(parents=True, exist_ok=True)
    module = args.module or inputs/'module/image_source_fixture.ko'
    files = {'image-link': inputs/'image-link', 'probe.ko': module}
    callback = args.callback
    target = args.target or ('image_source_bsearch' if callback else 'seq_putc')
    decimal = target == 'seq_put_decimal_ull_width'
    for path in (inputs/('image' if decimal else 'callback' if callback else 'core')).iterdir():
        if path.is_file():
            files['image/'+path.name] = path
    launch = '''set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /probe.ko @PARAMETERS@
/bin/busybox cat @PROC@ > /output/native.csv
set +e
/image-link @MODULE@ /image/image.tsv -- /bin/busybox sh -c '/bin/busybox cat @PROC@ > /output/linked.csv' > /output/owner.stdout 2> /output/owner.stderr
echo $? > /output/owner.rc
set -e
/bin/busybox cat @PROC@ > /output/restored.csv
attempt=0
while ! /bin/busybox rmmod image_source_fixture 2> /output/rmmod.stderr; do
 attempt=$((attempt+1))
 if [ "$attempt" -ge 100 ]; then exit 1; fi
 /bin/busybox usleep 100000
done
'''.replace('@PARAMETERS@', 'decimal_address=0x$(/bin/busybox awk \'$3=="seq_put_decimal_ull_width" {print $1}\' /proc/kallsyms)' if decimal else '').replace(
        '@PROC@', '/proc/wk_source_decimal' if decimal else '/proc/wk_source_probe' if callback else '/proc/wk_source_seq').replace(
        '@MODULE@', '--module image_source_fixture' if callback else '')
    guest(tmp_path, output, request.config.getoption('--kernel-image'), files, launch,
          'source', memory_mib=2048, timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'source'/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    native = next(csv.reader(io.StringIO(read('native.csv'))))
    restored = next(csv.reader(io.StringIO(read('restored.csv'))))
    assert native[:3] == restored[:3]
    assert native[1] == restored[1] == '0'
    assert native[4] == restored[4]
    if args.expect_trusted_callx == '0':
        assert read('owner.rc').strip() != '0'
        assert 'linked\t' not in read('owner.stdout')
        return
    assert read('owner.rc').strip() == '0', read('owner.stderr')
    linked = next(csv.reader(io.StringIO(read('linked.csv'))))
    assert linked[:3] == native[:3]
    # Same outputs alone could come from native fallback. The caller imports
    # the actual kernel symbol; its entry must have changed and been restored.
    assert linked[4] != native[4]
    assert 'loaded\t'+target+'\ttrusted\t' in read('owner.stdout')
    assert 'linked\t1\n' in read('owner.stdout') and 'restored\t1\n' in read('owner.stdout')
