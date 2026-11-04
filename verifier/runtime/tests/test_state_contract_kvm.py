"""F7 admission: real shared ext4 inode and sock across L6, L7 and L8."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import time

import pytest
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.guest
def test_shared_state_contracts(request, tmp_path):
    supplied = os.environ.get('EBPFOS_STATE_CONTRACT_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_STATE_CONTRACT_INPUTS to prepared F7 inputs')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = {name: inputs / name for name in ('controller', 'fixture.ko', 'lower.img')}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /lower /sys/fs/cgroup
/bin/busybox losetup /dev/loop0 /lower.img
/bin/busybox mount -t ext4 /dev/loop0 /lower > /output/ext4.stdout 2> /output/ext4.stderr
rc=$?; echo "$rc" > /output/ext4.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod f7_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt + 1)); /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    (output / 'config.json').write_text(json.dumps(dict(image=str(image),
        files={name: str(path) for name, path in files.items()},
        scope='Native source mutators; verified selection rule; original owner lock/lifetime premises',
        launch=launch.splitlines()), indent=2) + '\n')
    started = time.monotonic()
    verdict, count = 'failed', 0
    try:
        guest(tmp_path, output, image, files, launch, 'run', memory_mib=2048,
              extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'),
              timeout_seconds=180, retire_staging=True)

        def read(name):
            return gzip.decompress((output / 'run' / (name + '.gz')).read_bytes()).decode()

        for phase in ('ext4', 'insmod', 'controller', 'rmmod'):
            assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
        names = ['checks.csv'] + [f'checks-{mode}-{scope}.csv' for mode in range(3) for scope in range(2)]
        all_rows = []
        for name in names:
            rows = list(csv.DictReader(io.StringIO(read(name))))
            count += len(rows)
            assert rows and all(row['passed'] == '1' for row in rows), name
            all_rows.extend(rows)
        assert {'identical_real_ext4_inode', 'identical_real_linux_sock',
                'compatible_rule_admitted', 'incompatible_inode_refused',
                'compatible_split_domains_admitted', 'incompatible_split_inode_refused',
                'incompatible_split_sock_refused',
                'compatible_inode_accepts_more_inputs', 'compatible_sock_accepts_more_inputs',
                'incompatible_sock_refused', 'failed_admission_keeps_epoch',
                'failed_admission_keeps_inode', 'failed_admission_keeps_sock',
                'original_accepts_retained_inode', 'original_accepts_retained_sock',
                'view_owner_boundary', 'view_rollback',
                'concurrent_inode_peer_invariant', 'concurrent_sock_peer_invariant',
                'inode_observes_peer_writes', 'sock_observes_peer_writes',
                'inode_accepts_peer_state', 'sock_accepts_peer_state'} <= {r['check'] for r in all_rows}
        verdict = 'passed'
    finally:
        count = sum(len(list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode()))))
                    for path in (output / 'run').glob('checks*.csv.gz'))
        path = ROOT / 'experiments/formal-f7/results.csv'
        path.parent.mkdir(parents=True, exist_ok=True)
        exists = path.exists()
        with path.open('a') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            if not exists:
                writer.writerow(['run', 'verdict', 'checks', 'modes', 'workload_method_steps', 'seconds', 'scope'])
            writer.writerow([str(output.relative_to(ROOT)), verdict, count, 'L6;L7;L8',
                             7680 if verdict == 'passed' else '', f'{time.monotonic() - started:.3f}',
                             'verified rule; Native methods; controlled owner and scalar contracts'])
