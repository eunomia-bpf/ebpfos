"""L9: shared real objects, automatic selection, deferred origin and rollback."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import case_arguments, guest


def options(request):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path)
    parser.add_argument('--qmp')
    parser.add_argument('--boot-args', default='')
    return parser.parse_args(case_arguments(request.config.getoption('--guest-config'),
                                            request.node.nodeid) or [])


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['native', 'storage', 'mapping', 'data', 'views', 'source_seek', 'source_callers', 'source_dispatch', 'source_scopes', 'source_work_scopes'])
def test_autobind(request, tmp_path, mode, *, qmp=None, autobind_boot_args=''):
    independent=mode in ('source_scopes','source_work_scopes')
    dispatch=independent or mode=='source_dispatch'
    source_mode=dispatch or mode in ('source_seek','source_callers')
    args = options(request)
    supplied = args.inputs
    if not supplied:
        pytest.skip('add matched L9 inputs to --guest-config for this test mode')
    inputs = Path(supplied)
    if source_mode:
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
        'source_seek': 'L9_SOURCE_SEEK=1 ', 'source_callers': 'L9_SOURCE_DIRECTORY=1 L9_SOURCE_SEEK=1 ',
        'source_dispatch': 'L9_SOURCE_DISPATCH=1 L9_SOURCE_DIRECTORY=1 L9_SOURCE_SEEK=1 ',
        'source_scopes': 'L9_SOURCE_SCOPES=1 L9_SOURCE_DISPATCH=1 L9_SOURCE_DIRECTORY=1 L9_SOURCE_SEEK=1 ',
        'source_work_scopes': 'L9_SOURCE_WORK=1 L9_SOURCE_SCOPES=1 L9_SOURCE_DISPATCH=1 L9_SOURCE_DIRECTORY=1 L9_SOURCE_SEEK=1 '}.get(mode, '')) + '''/controller > /output/controller.stdout 2> /output/controller.stderr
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
    if source_mode:
        files['image-link']=inputs/'image-link'
        for path in (inputs/'image').iterdir():
            if path.is_file():files['image/'+path.name]=path
        launch='echo 1 > /proc/sys/net/core/bpf_jit_kallsyms\n'+launch
    qmp = qmp or args.qmp
    if qmp:
        extra += ('-qmp', 'unix:' + qmp + ',server=on,wait=off')
    guest(tmp_path, output, image,
          files,
          launch, mode, memory_mib=2048,
          extra_qemu_args=extra,
          kernel_args='pti=off mitigations=off loglevel=6 ' + (autobind_boot_args or args.boot_args),
          timeout_seconds=180, retire_staging=True, require_tsc=False)

    def read(name):
        return gzip.decompress((output / mode / (name + '.gz')).read_bytes()).decode()

    for phase in ('mount', 'insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    if source_mode:
        for name in ('checks.csv','seek-selected.csv'):
            rows=list(csv.DictReader(io.StringIO(read(name))))
            assert rows and all(row['passed']=='1' for row in rows),name
        assert {'seek_jit_callable','seek_native_callable','seek_peer_result',
                'container_namespaces','seek_native_text_shared'} <= {r['check'] for r in rows}
        receipt=json.loads(read('seek-image.json'))
        assert all(f['tier'] in ('verified','trusted') for f in receipt['functions'])
        if dispatch or mode=='source_callers':
            assert {'directory_jit_callable','directory_native_callable','directory_seek_set'} <= {r['check'] for r in rows}
            assert {'ext4_llseek','ext4_dir_llseek'} <= {f['function'] for f in receipt['functions']}
        if dispatch:
            assert {'socket_jit_callable','socket_native_callable','class_jit_callable','class_native_callable',
                    'source_sendmsg','source_sched_yield','socket_native_text_shared',
                    'class_native_text_shared'} <= {r['check'] for r in rows}
            assert {'unix_stream_sendmsg','yield_task_fair'} <= {f['function'] for f in receipt['functions']}
        if independent:
            assert 'first_scope_survives_peer' in {r['check'] for r in rows}
            peer=list(csv.DictReader(io.StringIO(read('peer-selected.csv'))))
            assert peer and all(r['passed']=='1' for r in peer)
            assert {'independent_source_body','socket_jit_callable','class_jit_callable',
                    'seek_jit_callable','directory_jit_callable'} <= {r['check'] for r in peer}
            peer_receipt=json.loads(read('peer-image.json'))
            assert {f['function'] for f in receipt['functions']} == {f['function'] for f in peer_receipt['functions']}
            assert all(f['tier'] in ('verified','trusted') for f in peer_receipt['functions'])
            if mode=='source_work_scopes':
                assert 'work_on_cpu_key' in {f['function'] for f in receipt['functions']}
                assert {'work_jit_callback','work_native_callback','source_work_on_cpu'} <= {r['check'] for r in rows}
                assert {'work_jit_callback','source_work_on_cpu'} <= {r['check'] for r in peer}
        return
    for name in ('checks.csv', 'container-0.csv', 'container-1.csv'):
        rows = list(csv.DictReader(io.StringIO(read(name))))
        assert rows and all(row['passed'] == '1' for row in rows), name
