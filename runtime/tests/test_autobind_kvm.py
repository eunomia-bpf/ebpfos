"""L9: shared real objects, automatic selection, deferred origin and rollback."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['native', 'storage', 'mapping', 'data', 'views', 'source_seek'])
def test_autobind(request, tmp_path, mode):
    supplied = os.environ.get('RT_LINUX_EXT4_INPUTS' if mode=='source_seek' else 'EBPFOS_AUTOBIND_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_AUTOBIND_INPUTS to matched L9 inputs')
    inputs = Path(supplied)
    if mode=='source_seek':
        memory=subprocess.check_output(['free','-g'],text=True)
        assert int(memory.splitlines()[1].split()[-1])>=6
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
        'mapping': 'L9_MAPPING_ONLY=1 ', 'data': 'L9_DATA_ONLY=1 ',
        'source_seek': 'L9_SOURCE_SEEK=1 '}.get(mode, '')) + '''/controller > /output/controller.stdout 2> /output/controller.stderr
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
    files={name:inputs/name for name in ('controller','fixture.ko','lower.img')}
    if mode=='source_seek':
        files['image-link']=inputs/'image-link'
        for path in (inputs/'image').iterdir():
            if path.is_file():files['image/'+path.name]=path
        launch=launch.replace('L9_SOURCE_SEEK=1 /controller',
            'echo 1 > /proc/sys/net/core/bpf_jit_kallsyms\nL9_SOURCE_SEEK=1 /controller')
    qmp = os.environ.get('EBPFOS_AUTOBIND_QMP')
    if qmp:
        extra += ('-qmp', 'unix:' + qmp + ',server=on,wait=off')
    guest(tmp_path, output, image,
          files,
          launch, mode, memory_mib=2048,
          extra_qemu_args=extra,
          kernel_args='pti=off mitigations=off loglevel=6 ' + os.environ.get('EBPFOS_AUTOBIND_BOOT_ARGS', ''),
          timeout_seconds=180, retire_staging=True, require_tsc=False)

    def read(name):
        return gzip.decompress((output / mode / (name + '.gz')).read_bytes()).decode()

    for phase in ('mount', 'insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    if mode=='source_seek':
        for name in ('checks.csv','seek-selected.csv'):
            rows=list(csv.DictReader(io.StringIO(read(name))))
            assert rows and all(row['passed']=='1' for row in rows),name
        assert {'seek_jit_callable','seek_native_callable','seek_peer_result',
                'container_namespaces','seek_native_text_shared'} <= {r['check'] for r in rows}
        receipt=json.loads(read('seek-image.json'))
        assert all(f['tier'] in ('verified','trusted') for f in receipt['functions'])
        return
    for name in ('checks.csv', 'container-0.csv', 'container-1.csv'):
        rows = list(csv.DictReader(io.StringIO(read(name))))
        assert rows and all(row['passed'] == '1' for row in rows), name
