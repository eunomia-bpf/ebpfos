"""Focused L6 rule decisions and real NET_RX callbacks; no image-wide claim."""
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
    parser.add_argument('--held', action='store_true')
    parser.add_argument('--tracing', action='store_true')
    parser.add_argument('--workers', action='store_true')
    parser.add_argument('--composites', action='store_true')
    parser.add_argument('--data-baseline', action='store_true')
    parser.add_argument('--route', choices=('stock', 'current', 'plt'))
    return parser.parse_args(case_arguments(request.config.getoption('--guest-config'), __file__) or [])


@pytest.mark.guest
def test_process_scope_program(request, tmp_path):
    """One process's main/thread syscalls change, its peer and withdrawal agree."""
    from tools import toolchain
    tree = request.config.getoption('--runtime-tree')
    if not tree:
        pytest.skip('provide --runtime-tree for the shared persistent tree')
    output = request.config.getoption('--guest-results')
    checker = toolchain.path('process-rule-check')
    guest(tmp_path, output, Path(tree)/'inputs/native.bzImage', {'check': checker},
          '/check > /output/check.stdout 2> /output/check.stderr\necho $? > /output/check.rc\n',
          'process-rule', memory_mib=2048, timeout_seconds=60, retire_staging=True)
    raw = output/'process-rule'
    assert gzip.decompress((raw/'check.rc.gz').read_bytes()).strip() == b'0', (
        gzip.decompress((raw/'check.stderr.gz').read_bytes()).decode())
    assert b'peer isolation, thread inheritance and withdrawal passed' in gzip.decompress(
        (raw/'check.stdout.gz').read_bytes())


@pytest.mark.guest
def test_kernel_rule_decisions(request, tmp_path):
    supplied = options(request).inputs
    if not supplied:
        pytest.skip('add prepared L6 inputs to --guest-config for this test file')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = {name: inputs / name for name in ('controller', 'bpftool', 'fixture.ko', 'rule.o')}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/bpf /sys/fs/cgroup
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod kernel_rule_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1))
 /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    (output / 'config.json').write_text(json.dumps(dict(
        image=str(image), files={k: str(v) for k, v in files.items()},
        scope='verified pure rules; staged native versions; explicit owner boundary',
        launch=launch.splitlines()), indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'run' / (name + '.gz')).read_bytes()).decode()

    for phase in ('insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert checks and all(row['passed'] == '1' for row in checks)
    names = {row['check'] for row in checks}
    assert {'cgroup_canary', 'queued_work_survives_removal', 'rollback_existing_object',
            'sample_async_inherits', 'orphan_softirq_resolves_own_context',
            'atomic_rule_update', 'busy_object_boundary_refused',
            'inner_inherits_removed_rule_decision',
            'external_rule_create_refused', 'external_rule_update_refused',
            'rule_kfunc_refused', 'same_table_rule_refused',
            'disjoint_table_rule', 'joined_first_table', 'joined_second_table',
            'context_from_first_use',
            'task_cgroup_canary', 'task_child_inherits_rule', 'task_rule_rollback',
            'task_last_close_rollback',
            'task_async_keeps_operation', 'task_move_native', 'task_move_canary',
            'task_sleeping_operation_keeps_version',
            'context_subtree_grandchild', 'context_subtree_reparent',
            'context_subtree_async', 'context_cgroup_descendant',
            'context_cgroup_async', 'context_cgroup_orphan_native',
            'context_fake_pointer_refused',
            'callback_work_after_remove', 'callback_timer_after_remove',
            'callback_work_rollback', 'callback_timer_rollback',
            'callback_sample_work', 'callback_sample_timer',
            'legacy_removed', 'legacy_replacement_syscall',
            'legacy_replacement_rollback',
            'shared_slot_canary', 'shared_slot_retains_old', 'shared_slot_rollback',
            'cgroup_operations_current', 'cgroup_operations_reserve',
            'peer_operations_current', 'peer_operations_reserve',
            'client_rule_info', 'client_rule_stale', 'client_rule_update',
            'client_rule_epoch', 'client_rule_removed',
            'cascade_cgroup_inherits', 'cascade_sample_inherits',
            'cascade_cgroup_orphan', 'cascade_sample_orphan',
            'cascade_cgroup_rollback', 'cascade_sample_rollback',
            'task_existing_operations_api', 'task_reserved_operations_api',
            'task_existing_operations_updated', 'task_reserved_operations_updated',
            'context_write_refused', 'context_overread_refused'} <= names
    links = json.loads(read('links.json'))
    rules = [link for link in links if link['type'] == 'kernel_rule']
    assert len(rules) == 1 and rules[0]['versions'] == 1 and rules[0]['epoch']
    assert not rules[0]['detached']
    cost = list(csv.DictReader(io.StringIO(read('cost.csv'))))
    assert len(cost) == 32 and all(int(row['iterations']) == 100_000 for row in cost)
    assert all(int(row['bound_fields']) == 2 for row in cost)
    assert {row['order'] for row in cost} == {'0', '1'}
    for name in ('checks.csv', 'sampling.csv', 'cost.csv', 'links.json'):
        (output / name).write_text(read(name))


@pytest.mark.guest
def test_shared_pointer_operation_consistency(request, tmp_path):
    """A shared object must honor both independently selected task decisions."""
    supplied = options(request).inputs
    if not supplied:
        pytest.skip('add prepared L6 inputs to --guest-config for this test file')
    inputs = Path(supplied)
    output = request.config.getoption('--guest-results')
    image = request.config.getoption('--kernel-image')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = {name: inputs / name for name in ('controller', 'bpftool', 'fixture.ko', 'rule.o')}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/bpf /sys/fs/cgroup
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
L6_SHARED_POINTER_COUNTEREXAMPLE=1 /controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
exit "$rc"
'''
    guest(tmp_path, output, image, files, launch, 'shared-pointer', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'shared-pointer' / (name + '.gz')).read_bytes()).decode()

    (output / 'shared-pointer-checks.csv').write_text(read('checks.csv'))
    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert all(row['passed'] == '1' for row in checks)
    assert {'shared_pointer_within_outer_inherits',
            'shared_pointer_parent_restored', 'shared_pointer_parallel_versions',
            'shared_pointer_same_epoch'} <= {row['check'] for row in checks}


@pytest.mark.function_check
@pytest.mark.guest
def test_task_entry_versions(request, tmp_path):
    """Four thread decisions, resume boundaries, and default non-task calls."""
    args = options(request)
    supplied = args.inputs
    if not supplied:
        pytest.skip('add prepared rule inputs to --guest-config for this test file')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    held = args.held
    tracing = args.tracing
    workers = args.workers
    composites = args.composites
    names = ('controller', 'fixture.ko', 'body-hold.o', 'body-18.o') if held else (
        'controller', 'fixture.ko', 'body-101.o', 'body-201.o')
    if tracing:
        names = ('controller', 'fixture.ko', 'body-18.o')
    if workers:
        names = ('controller', 'fixture.ko', 'body-101.o')
    if composites:
        names = ('controller', 'fixture.ko', 'body-101.o', 'body-201.o', 'body-other.o')
    files = {name: inputs / name for name in names}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
L6_PLT_POC=1 /controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod kernel_rule_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1))
 /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    if held:
        launch = launch.replace('L6_PLT_POC=1', 'L6_PLT_RETIRE=1')
    if tracing:
        launch = launch.replace('L6_PLT_POC=1', 'L6_PLT_TRACING=1')
    if workers:
        launch = launch.replace('L6_PLT_POC=1', 'L6_PLT_WORKERS=1')
    if composites:
        launch = launch.replace('L6_PLT_POC=1', 'L6_PLT_COMPOSITES=1'+(' L6_PLT_DATA_BASELINE=1' if args.data_baseline else ''))
    guest(tmp_path, output, image, files, launch, 'task-entries', memory_mib=2048,
          timeout_seconds=1200, retire_staging=True, cpus=5 if held else 4,
          extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'), kernel_args='pti=off')

    def read(name):
        return gzip.decompress((output / 'task-entries' / (name + '.gz')).read_bytes()).decode()

    for phase in ('insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert checks and all(row['passed'] == '1' for row in checks)
    if composites:
        rows = list(csv.DictReader(io.StringIO(read('composites.csv'))))
        assert len(rows) == 259
        threads = list(csv.DictReader(io.StringIO(read('composite-threads.csv'))))
        assert len(threads) == len({row['tid'] for row in threads}) == 4
        assert all(row['strict_pairs'] == '1000000' and int(row['load_pairs']) > 0
                   and row['wrong'] == '0' for row in threads)
        if not args.data_baseline:
            data_changes = [row for row in rows if row['operation'] not in ('new_body','restore_composite')]
            assert all(row['first_reused'] == row['second_reused'] == '1' for row in data_changes)
            new_body = next(row for row in rows if row['operation'] == 'new_body')
            assert new_body['second_reused'] == '1'
        assert not any(marker in read('dmesg') for marker in
                       ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))
        return
    if workers:
        rows = list(csv.DictReader(io.StringIO(read('workers.csv'))))
        assert len(rows) == 30
        assert {row['phase'] for row in rows} == {
            'no_rule', 'selected', 'rollback', 'reselected', 'detached_inherited_workers'}
        assert {row['case'] for row in rows} == {
            'inline', 'fput_task_work', 'io_worker', 'sqpoll',
            'uring_task_work', 'uring_local_work'}
        assert all(row['calls'] == '1000000' and row['other_calls'] == '0' for row in rows)
        assert not any(marker in read('dmesg') for marker in
                       ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))
        return
    if tracing:
        native = [line.split() for line in read('kprobe-native-profile.txt').splitlines() if 'plt_poc' in line]
        assert len(native) == 1 and int(native[0][1]) == 100
        for phase in ('native', 'stubbed'):
            status = list(csv.DictReader(io.StringIO(read('kprobe-'+phase+'-status.csv'))))
            assert len(status) == 9
            read('kprobe-'+phase+'.txt')
        assert sum('l6_plt_target <-' in line for line in read('ftrace-native.txt').splitlines()) == 100
        assert not any(marker in read('dmesg') for marker in ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))
        return
    if held:
        rows = list(csv.DictReader(io.StringIO(read('held-retirement.csv'))))
        assert len(rows) == 64 and {row['mode'] for row in rows} == {'in_link', 'retirement'}
        assert {row['operation'] for row in rows} == {'switch', 'rollback'}
        assert all(row['held_callers'] == '4'
            and row['alive_before_release'] == row['reclaimed'] == '1'
            and row['expired'] == row['first_return_wrong'] == '0' for row in rows)
        assert not any(marker in read('dmesg') for marker in
                       ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))
        return
    threads = list(csv.DictReader(io.StringIO(read('threads.csv'))))
    assert len(threads) == 4 and len({row['tid'] for row in threads}) == 4
    assert all(int(row['strict_calls']) == 1_000_000 and int(row['load_calls']) >= 1_000_000
               and row['wrong'] == '0' for row in threads)
    contexts = list(csv.DictReader(io.StringIO(read('thread-contexts.csv'))))
    assert {row['context'] for row in contexts} == {'softirq', 'kthread'}
    assert all(row['calls'] == row['context_matches'] == '1000000' and row['wrong'] == '0'
               and int(row['initiating_token']) > 0 for row in contexts)
    updates = list(csv.DictReader(io.StringIO(read('thread-updates.csv'))))
    assert len(updates) == 64 and {row['operation'] for row in updates} == {'switch', 'rollback'}
    assert all(row['threads_acknowledged'] == '4' for row in updates)
    retirement = list(csv.DictReader(io.StringIO(read('thread-retirement.csv'))))
    assert len(retirement) == 2 and all(row['reclaimed'] == '1' for row in retirement)
    assert not any(marker in read('dmesg') for marker in ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))


@pytest.mark.function_check
@pytest.mark.guest
def test_task_entry_no_rule_cost(request, tmp_path):
    """The same no-rule syscall, fork and function controls on all three kernels."""
    supplied = options(request).inputs
    if not supplied:
        pytest.skip('add prepared cost inputs to --guest-config for this test file')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    files = {name: inputs / name for name in ('controller', 'fixture.ko')}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
L6_PLT_COST=1 /controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
if [ "$rc" != 0 ]; then exit "$rc"; fi
/bin/busybox rmmod kernel_rule_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
rc=$?
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    guest(tmp_path, output, image, files, launch, 'no-rule-cost', memory_mib=2048,
          retire_staging=True, extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'),
          kernel_args='pti=off')

    def read(name):
        return gzip.decompress((output / 'no-rule-cost' / (name + '.gz')).read_bytes()).decode()

    for phase in ('insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert checks and all(row['passed'] == '1' for row in checks)
    cost = list(csv.DictReader(io.StringIO(read('cost.csv'))))
    assert len(cost) == 22 and all(row['iterations'] == '1000000' for row in cost)
    assert {row['case'] for row in cost} == {'null_syscall', 'fork_first_syscall',
                                           'source_function', 'unrelated_function'}
    memory = list(csv.DictReader(io.StringIO(read('memory.csv'))))
    assert [row['mode'] for row in memory] == ['no_rule', 'after_no_rule']
    assert all(row['private_root'] == '0' and int(row['target_pfn']) > 0 for row in memory)
    if 'counter_scope' in cost[0]:
        assert all(row['counter_scope'] == ('all_guest_cpus' if row['case'] in
                   ('null_syscall', 'fork_first_syscall') else 'calling_task') for row in cost)
        cpus = list(csv.DictReader(io.StringIO(read('counter-cpus.csv'))))
        assert cpus and len({row['cpu'] for row in cpus}) == len(cpus)
        assert all(int(row['online_cpus']) == len(cpus) == int(row['counters']) for row in cpus)
    process_file = output / 'no-rule-cost' / 'process.csv.gz'
    if process_file.exists():
        process = list(csv.DictReader(io.StringIO(read('process.csv'))))
        assert [row['mode'] for row in process] == ['before_fork', 'after_fork']
        assert all(int(row['page_bytes']) > 0 and int(row['data_pages']) > 0 for row in process)
    assert not any(marker in read('dmesg') for marker in ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))


@pytest.mark.function_check
@pytest.mark.guest
def test_task_entry_dispatch_cost(request, tmp_path):
    """Same-body direct controls isolate task dispatch at 2/4/16 versions."""
    args = options(request)
    supplied = args.inputs
    if not supplied:
        pytest.skip('add prepared dispatch inputs to --guest-config for this test file')
    inputs = Path(supplied)
    route = args.route
    assert route in ('stock', 'current', 'plt')
    output = request.config.getoption('--guest-results')
    image = request.config.getoption('--kernel-image')
    assert output and image
    files = {name: inputs / name for name in ('controller', 'fixture.ko')}
    if route != 'stock':
        files.update({f'body-{value}.o': inputs / f'body-{value}.o'
                      for value in range(18, 33)})
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
L6_PLT_DISPATCH_COST=ROUTE /controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
if [ "$rc" != 0 ]; then exit "$rc"; fi
wait_seconds=0
while :; do
 /bin/busybox rmmod kernel_rule_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 echo "$wait_seconds,$rc" >> /output/module-retirement.csv
 if [ "$rc" = 0 ] || [ "$wait_seconds" = 30 ]; then break; fi
 /bin/busybox sleep 1
 wait_seconds=$((wait_seconds + 1))
done
/bin/busybox dmesg > /output/dmesg
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''.replace('ROUTE', route)
    guest(tmp_path, output, image, files, launch, 'dispatch-cost', memory_mib=2048,
          retire_staging=True, extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'),
          kernel_args='pti=off')

    def read(name):
        return gzip.decompress((output / 'dispatch-cost' / (name + '.gz')).read_bytes()).decode()

    for phase in ('insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert checks and all(row['passed'] == '1' for row in checks)
    cost = list(csv.DictReader(io.StringIO(read('cost.csv'))))
    assert {int(row['versions']) for row in cost} == {2, 4, 16}
    assert all(row['iterations'] == '1000000' for row in cost)
    assert len(cost) == (48 if route == 'stock' else 304)
    if route != 'stock':
        bodies = list(csv.DictReader(io.StringIO(read('body-programs.csv'))))
        assert len(bodies) == 19
        for versions in (2, 4, 16):
            group = [row for row in bodies if int(row['versions']) == versions]
            assert len(group) == versions-1 and len({row['id'] for row in group}) == len(group)
        updates = list(csv.DictReader(io.StringIO(read('updates.csv'))))
        for versions in (2, 4, 16):
            for operation in ('switch', 'rollback'):
                group = [row for row in updates if int(row['versions']) == versions
                         and row['operation'] == operation]
                assert len(group) == 32
                assert all(0 < int(row['nanoseconds']) <= int(row['settled_nanoseconds'])
                           for row in group)
    assert not any(marker in read('dmesg') for marker in ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))
