"""F7 admission: real shared ext4 inode and sock across L6, L7 and L8."""
from collections import Counter
import csv
import errno
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import time

import pytest
from tools.kvm_guest import case_option, guest
from verifier.runtime.tests.contract_guest import prepare_contract, unload_command, check_unload

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.guest
def test_derived_state_families(request, tmp_path):
    """Check six native summaries against guest BTF before any publication."""
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results') / 'state-families'
    inputs, _ = prepare_contract(request, output, 'f7', 'state')
    guest(tmp_path, output, image, {'controller': inputs / 'controller'},
          '/controller --families > /output/stdout 2> /output/stderr\nexit $?\n', 'run',
          memory_mib=2048, timeout_seconds=180, retire_staging=True)
    run = output / 'run'
    assert gzip.decompress((run / 'launch.rc.gz').read_bytes()).strip() == b'0', (
        gzip.decompress((run / 'stderr.gz').read_bytes()))
    with gzip.open(run / 'checks.csv.gz', 'rt') as stream:
        rows = list(csv.DictReader(stream))
    assert all(row['passed'] == '1' for row in rows)
    for key in ('field_bit_offset', 'field_width', 'field_name'):
        assert sum(row['check'] == key for row in rows) == 6
    with gzip.open(run / 'families.csv.gz', 'rt') as stream:
        decisions = list(csv.DictReader(stream))
    variants = ('old', 'good', 'bad')
    assert [(r['inode'], r['sock']) for r in decisions] == [(i, j) for i in variants for j in variants]
    for row in decisions:
        if 'bad' not in (row['inode'], row['sock']):
            assert (row['result'], row['errno']) == ('0', '0')
            continue
        # The inode fragment precedes the socket when both are incompatible.
        expected = ('shared-inode', 'i_generation') if row['inode'] == 'bad' else ('shared-sock', 'sk_priority')
        assert (row['result'], int(row['errno'])) == ('-1', errno.EPROTO)
        assert (row['object'], row['field']) == expected
        assert row['reason'] == 'writer leaves peer invariant'


@pytest.mark.guest
def test_shared_state_contracts(request, tmp_path):
    inputs = case_option(request, '--inputs', type=Path)
    config = case_option(request, '--kernel-config', type=Path)
    results = case_option(request, '--results-csv', type=Path)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results').resolve()
    if inputs is None:
        tree = request.config.getoption('--runtime-tree')
        if tree is None or not (tree / 'inputs/workloads/e7/lower.img').is_file():
            pytest.skip('provide a runtime tree with the E7 ext4 fixture or prepared F7 inputs')
        disk = tree / 'inputs/workloads/e7/lower.img'
        output = output / 'shared-state'
        results = results or output / 'results.csv'
        inputs, config = prepare_contract(request, output, 'f7', 'state')
    else:
        disk = inputs / 'lower.img'
    unload_disabled = config and '# CONFIG_MODULE_UNLOAD is not set' in config.read_text().splitlines()
    output.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = {'controller': inputs / 'controller', 'fixture.ko': inputs / 'fixture.ko', 'lower.img': disk}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /lower /sys/fs/cgroup
/bin/busybox losetup /dev/loop0 /lower.img
/bin/busybox mount -t ext4 /dev/loop0 /lower > /output/ext4.stdout 2> /output/ext4.stderr
rc=$?; echo "$rc" > /output/ext4.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/bin/busybox mkdir -p /lower/data || exit 1
/bin/busybox touch /lower/data/shared || exit 1
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
if [ "$rc" != 0 ]; then exit "$rc"; fi
'''
    launch += unload_command('f7_fixture', unload_disabled)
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

        for phase in ('ext4', 'insmod', 'controller'):
            assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
        check_unload(read, unload_disabled)
        names = ['checks.csv'] + [f'checks-{mode}-{scope}.csv' for mode in range(3) for scope in range(2)]
        all_rows = []
        for name in names:
            rows = list(csv.DictReader(io.StringIO(read(name))))
            count += len(rows)
            assert rows and all(row['passed'] == '1' and row['actual'] == row['expected'] for row in rows), name
            counts = Counter(row['check'] for row in rows)
            if name == 'checks.csv':
                # Three table types in each of the old, compatible and incompatible versions.
                for check in ('map_create', 'map_populate', 'map_delete', 'map_reinsert'):
                    assert counts[check] == 9, check
                for check in ('map_lookup', 'map_first', 'map_restart'):
                    values = [int(row['actual']) for row in rows if row['check'] == check]
                    assert values == [-errno.ENOENT, 0, -errno.ENOENT, 0] * 9, check
                assert counts['map_end'] == 36
                assert counts['map_first_key'] == counts['map_restart_key'] == 18
                assert counts['normal_verified_rule'] == counts['rule_rollback'] == 1
                assert counts['native_program_loaded_before_state_check'] == 12
                assert counts['scope_exit'] == 6
            else:
                assert counts['inode_accepts_peer_state'] == counts['sock_accepts_peer_state'] == 128, name
                if name.startswith('checks-1-'):
                    assert counts['real_ext4_inode_handle_fsync'] == counts['real_socket_getsockopt'] == 640
                if name.startswith('checks-2-'):
                    assert counts['view_owner_boundary'] == counts['view_rollback'] == 1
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
        path = ROOT / (results or 'experiments/formal-f7/results.csv')
        path.parent.mkdir(parents=True, exist_ok=True)
        exists = path.exists()
        with path.open('a') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            if not exists:
                writer.writerow(['run', 'verdict', 'checks', 'modes', 'workload_method_steps', 'seconds', 'scope'])
            writer.writerow([os.path.relpath(output, ROOT), verdict, count, 'L6;L7;L8',
                             7680 if verdict == 'passed' else '', f'{time.monotonic() - started:.3f}',
                             'verified rule; Native methods; controlled owner and scalar contracts'])
