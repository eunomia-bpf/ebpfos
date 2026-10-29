"""L7: real overlay files and accepted sockets in separate containers."""
import csv
import gzip
import io
import os
from pathlib import Path

import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
def test_container_handle_choices(request, tmp_path):
    supplied = os.environ.get('EBPFOS_HANDLE_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_HANDLE_INPUTS to prepared L7 inputs')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / name for name in ('controller', 'handle_binding_fixture.ko')}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/cgroup /storage /view
/bin/busybox insmod /handle_binding_fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod handle_binding_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1))
 /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    guest(tmp_path, output, image, files, launch, 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'run' / (name + '.gz')).read_bytes()).decode()

    for phase in ('insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert checks and all(row['passed'] == '1' for row in checks)
    assert {'shared_lower_inode', 'shared_listener_sock', 'accept_handle_choice',
            'socket_creation_choice', 'overlay_handle_choice', 'remove_rule',
            'separate_mount_namespaces', 'separate_net_namespaces',
            'separate_pid_namespaces', 'overlay_read_output', 'socket_echo',
            'same_underlying_sock', 'shared_sock_handle_choice', 'shared_sock_output',
            'retained_file_choice', 'inherited_listener_choice'} <= {r['check'] for r in checks}
    (output / 'checks.csv').write_text(read('checks.csv'))
