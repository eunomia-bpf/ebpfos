"""L8: actual mm mappings, ext4/overlay sharing, inherited work and rollback."""
import csv
import gzip
import io
import os
from pathlib import Path

import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['native', 'views'])
def test_ptview(request, tmp_path, mode):
    supplied = os.environ.get('EBPFOS_PTVIEW_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_PTVIEW_INPUTS to prepared L8 inputs')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / name for name in ('controller', 'fixture.ko', 'lower.img')}
    native = mode == 'native'
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /lower /upper /merged /sys/fs/cgroup
/bin/busybox losetup /dev/loop0 /lower.img
/bin/busybox mount -t ext4 /dev/loop0 /lower > /output/lower.stdout 2> /output/lower.stderr
rc=$?; echo "$rc" > /output/lower.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/bin/busybox mkdir -p /lower/upper
/bin/busybox mount -o bind /lower/upper /upper
/bin/busybox mkdir -p /upper/a /upper/b /upper/wa /upper/wb
''' + f'/bin/busybox insmod /fixture.ko native_only={int(native)}' + ''' > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
''' + ('L8_NATIVE_ONLY=1 ' if native else '') + '''/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod ptview_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt + 1)); /bin/busybox sleep 0.1
done
echo "$attempt" > /output/rmmod-retries
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    guest(tmp_path, output, image, files, launch, mode, memory_mib=2048,
          extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'),
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / mode / (name + '.gz')).read_bytes()).decode()

    for phase in ('lower', 'insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    for name in (['checks.csv'] if native else ['checks.csv', 'checks-0.csv', 'checks-1.csv']):
        rows = list(csv.DictReader(io.StringIO(read(name))))
        assert rows and all(row['passed'] == '1' for row in rows), name
    costs = list(csv.DictReader(io.StringIO(read('cost-0.csv'))))
    assert len(costs) == 24
    if not native:
        costs += list(csv.DictReader(io.StringIO(read('cost-1.csv'))))
        pages = list(csv.DictReader(io.StringIO(read('shared-pages.csv'))))
        assert len(pages) == 2
        assert pages[0]['page0_pfn'] == pages[1]['page0_pfn'] != '0'
        assert pages[0]['page1_pfn'] == pages[1]['page1_pfn'] != '0'
    assert all(int(row['iterations']) == 10000 for row in costs)
