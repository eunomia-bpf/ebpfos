"""L9: shared real objects, automatic selection, deferred origin and rollback."""
import csv
import gzip
import io
import os
from pathlib import Path

import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['native', 'storage', 'mapping', 'data', 'views'])
def test_autobind(request, tmp_path, mode):
    supplied = os.environ.get('EBPFOS_AUTOBIND_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_AUTOBIND_INPUTS to matched L9 inputs')
    inputs = Path(supplied)
    output, image = (request.config.getoption(n) for n in ('--guest-results', '--kernel-image'))
    assert output and image
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /lower /sys/fs/cgroup
/bin/busybox losetup /dev/loop0 /lower.img
/bin/busybox mount -t ext4 /dev/loop0 /lower > /output/mount.stdout 2> /output/mount.stderr
rc=$?; echo "$rc" > /output/mount.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
''' + ({'native': 'L9_NATIVE_ONLY=1 ', 'storage': 'L9_STORAGE_ONLY=1 ',
        'mapping': 'L9_MAPPING_ONLY=1 ', 'data': 'L9_DATA_ONLY=1 '}.get(mode, '')) + '''/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod autobind_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt + 1)); /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    extra = ('-cpu', 'host,pcid=off,la57=off')
    qmp = os.environ.get('EBPFOS_AUTOBIND_QMP')
    if qmp:
        extra += ('-qmp', 'unix:' + qmp + ',server=on,wait=off')
    guest(tmp_path, output, image,
          {name: inputs / name for name in ('controller', 'fixture.ko', 'lower.img')},
          launch, mode, memory_mib=2048,
          extra_qemu_args=extra,
          kernel_args='pti=off mitigations=off loglevel=6 ' + os.environ.get('EBPFOS_AUTOBIND_BOOT_ARGS', ''),
          timeout_seconds=180, retire_staging=True, require_tsc=False)

    def read(name):
        return gzip.decompress((output / mode / (name + '.gz')).read_bytes()).decode()

    for phase in ('mount', 'insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    for name in ('checks.csv', 'container-0.csv', 'container-1.csv'):
        rows = list(csv.DictReader(io.StringIO(read(name))))
        assert rows and all(row['passed'] == '1' for row in rows), name
