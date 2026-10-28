"""One real image-link owner across multiple objects, with guaranteed restore."""
import gzip
import os
from pathlib import Path

import pytest

from tools.kvm_guest import guest


@pytest.mark.guest
def test_image_link(request, tmp_path):
    supplied = os.environ.get('EBPFOS_IMAGE_LINK_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_IMAGE_LINK_INPUTS to prepared image-link inputs')
    inputs = Path(supplied)
    output = request.config.getoption('--guest-results')
    output.mkdir(parents=True, exist_ok=True)
    files = {'image-link': inputs/'image-link', 'fixture.ko': inputs/'fixture.ko',
             'true': Path('/bin/busybox')}
    for name in ('trusted', 'mixed', 'bad-frames', 'bad-target'):
        for path in (inputs/name).iterdir():
            files[name+'/'+path.name] = path
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko
/bin/busybox cat /proc/entry_link_probe > /output/native.txt
/image-link --module entry_link_fixture /trusted/image.tsv -- /bin/busybox sh -c '/bin/busybox cat /proc/entry_link_probe > /output/trusted.txt' > /output/trusted.log 2> /output/trusted.err
echo $? > /output/trusted.rc
/bin/busybox cat /proc/entry_link_probe > /output/restored.txt
/image-link --module entry_link_fixture /mixed/image.tsv -- /bin/busybox sh -c '/bin/busybox cat /proc/entry_link_probe > /output/mixed.txt; exit 7' > /output/mixed.log 2> /output/mixed.err
echo $? > /output/mixed.rc
/bin/busybox cat /proc/entry_link_probe > /output/restored-failed-workload.txt
for attempt in bad-frames bad-target; do
 /image-link --module entry_link_fixture /$attempt/image.tsv -- /bin/busybox touch /output/$attempt-workload > /output/$attempt.log 2> /output/$attempt.err
 echo $? > /output/$attempt.rc
 /bin/busybox cat /proc/entry_link_probe > /output/$attempt.txt
done
/image-link --module entry_link_fixture /trusted/image.tsv -- /true > /output/single.log 2> /output/single.err
echo $? > /output/single.rc
attempt=0
while ! /bin/busybox rmmod entry_link_fixture 2> /output/rmmod.err; do
 attempt=$((attempt+1))
 if [ "$attempt" -ge 100 ]; then exit 1; fi
 /bin/busybox usleep 100000
done
'''
    guest(tmp_path, output, request.config.getoption('--kernel-image'), files,
          launch, 'image-link', memory_mib=2048, timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'image-link'/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    assert read('trusted.rc').strip() == '0', read('trusted.err')
    assert read('mixed.rc').strip() == '7', read('mixed.err')
    assert read('single.rc').strip() == '0', read('single.err')
    assert read('trusted.txt') == read('mixed.txt') == '318,411,1\n'
    for name in ('native', 'restored', 'restored-failed-workload', 'bad-frames', 'bad-target'):
        assert read(name+'.txt') == '8,11,1\n'
    for name in ('trusted', 'mixed', 'single'):
        log = read(name+'.log')
        assert 'linked\t2\n' in log and 'restored\t2\n' in log
    assert read('trusted.log').count('\ttrusted\t') == 2
    assert read('mixed.log').count('\tverified\t') == 1
    assert read('mixed.log').count('\ttrusted\t') == 1
    for name in ('bad-frames', 'bad-target'):
        assert read(name+'.rc').strip() != '0'
        assert 'linked\t' not in read(name+'.log')
        assert not (output/'image-link'/(name+'-workload.gz')).exists()
