"""A canary child uses the cgroup link; its peer keeps native syscalls."""
import gzip
import os
from pathlib import Path

import pytest

from tools.kvm_guest import guest


@pytest.mark.guest
def test_image_canary(request, tmp_path):
    supplied = os.environ.get('EBPFOS_IMAGE_LINK_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_IMAGE_LINK_INPUTS to prepared image-link inputs')
    inputs = Path(supplied)
    files = {'image-link': inputs/'image-link', 'probe': inputs/'canary-probe'}
    for path in (inputs/'canary').iterdir():
        files['image/'+path.name] = path
    launch = '''set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/canary
/probe native > /output/native-before.txt
/image-link --cgroup /sys/fs/cgroup/canary /image/image.tsv -- /bin/busybox sh -c '/probe canary > /output/canary.txt || exit 2; /bin/busybox touch /output/ready; while [ ! -f /output/release ]; do /bin/busybox usleep 10000; done; exit 7' > /output/owner.stdout 2> /output/owner.stderr &
owner=$!
attempt=0
while [ ! -f /output/ready ]; do
 attempt=$((attempt+1))
 if [ "$attempt" -ge 200 ]; then exit 1; fi
 /bin/busybox usleep 50000
done
/probe native > /output/native-during.txt
/bin/busybox touch /output/release
set +e
wait "$owner"
echo $? > /output/owner.rc
set -e
/probe native > /output/native-after.txt
(/bin/busybox sh -c 'echo 0 > /sys/fs/cgroup/canary/cgroup.procs; exec /probe native') > /output/canary-restored.txt
'''
    output = request.config.getoption('--guest-results')
    output.mkdir(parents=True, exist_ok=True)
    guest(tmp_path, output, request.config.getoption('--kernel-image'), files, launch,
          'canary', memory_mib=2048, timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'canary'/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0', read('owner.stderr')
    assert read('owner.rc').strip() == '7'
    assert read('canary.txt') == '63001,63002\n'
    assert read('native-before.txt') == read('native-during.txt') == read('native-after.txt') == read('canary-restored.txt')
    assert 'linked\t2\n' in read('owner.stdout')
    assert 'restored\t2\n' in read('owner.stdout')
