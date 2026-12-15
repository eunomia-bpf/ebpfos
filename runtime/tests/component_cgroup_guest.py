"""Exercise cgroup rule selection, replacement and removal with live workers."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier
import csv
import ctypes as C
import errno
import json
import os
from pathlib import Path
import subprocess
import sys

from runtime.link.api import Components, ComponentVersion, ComponentLink
from runtime.tests.component_guest import Observer

SCRIPT = Path(__file__)
CATALOG = Path('/inputs/catalog.json.gz')
NAME = 'operations:component_syscall_operations'
libc = C.CDLL(None)
libc.syscall.restype = C.c_long


def sample():
    return [libc.syscall(121, 0), libc.syscall(124, 0)]


@contextmanager
def selection(link, group, value):
    """Build a replacement predicate for the link's single prepared version."""
    program = link.lib.rt_cgroup_rule_program
    program.argtypes = [C.c_int, C.c_uint32, C.c_char_p, C.c_uint32]
    program.restype = C.c_int
    directory = os.open(group, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fd = program(directory, value, None, 0)
        if fd < 0:
            error = C.get_errno()
            raise OSError(error, os.strerror(error))
    finally:
        os.close(directory)
    try:
        yield fd
    finally:
        os.close(fd)


def concurrent_rules(policy, component, group, worker, move, observe, check):
    """Check the winning generation and dispatch after each pair of writers."""
    def race(left, right):
        ready = Barrier(2, timeout=10)

        def attempt(action):
            ready.wait()
            try:
                return action()
            except OSError as error:
                return error.errno

        # Alternate submission order without requiring a particular winner.
        actions = (right, left) if iteration % 2 else (left, right)
        jobs = [pool.submit(attempt, action) for action in actions]
        if iteration % 2:
            jobs.reverse()
        return [job.result() for job in jobs]

    def program_id(link, fd):
        identity, kind = C.c_uint32(), C.c_uint32()
        rc = link.lib.rt_component_program_info(fd, C.byref(identity), C.byref(kind))
        if rc or not identity.value:
            raise AssertionError((fd, rc, identity.value))
        return identity.value

    with ComponentVersion(component, '/inputs/first.o', policy=policy) as first, \
         ComponentVersion(component, '/inputs/second.o', policy=policy) as second, \
         ThreadPoolExecutor(max_workers=2) as pool:
        first.load()
        second.load()
        programs = first.programs() + second.programs()
        check('verified_entries', len(programs) == 4 and all(p['tier'] == 'verified' for p in programs))
        results = ([63001, 63002], [64001, 64002])
        for iteration in range(16):
            group.mkdir()
            owners = race(lambda: first.bind(scope='cgroup', cgroup=group),
                          lambda: second.bind(scope='cgroup', cgroup=group))
            check('exclusive_owner', owners.count(errno.EBUSY) == 1)
            winner = 1 - owners.index(errno.EBUSY)
            values = results[winner]
            with owners[winner] as link, selection(link, group, 0) as old, \
                 selection(link, group, 0) as empty, selection(link, group, 1) as active:
                move(worker, group)
                observe('owner', worker, values)
                link.update(old)
                before = link.info()
                observe('disabled', worker)
                updates = race(lambda: link.update(empty, expected=old),
                               lambda: link.update(active, expected=old))
                check('one_replacement', updates.count(errno.EPERM) == 1 and link in updates)
                chosen = (empty, active)[1 - updates.index(errno.EPERM)]
                current = link.info()
                check('winning_generation', current['epoch'] == before['epoch'] + 1
                      and current['program_id'] == program_id(link, chosen))
                observe('replacement', worker, values if chosen == active else None)
                move(worker, group.parent)

                # Either order is legal. Only an update published before removal
                # may advance the epoch or change the retained program.
                updated, removed = race(lambda: link.update(old, expected=chosen), group.rmdir)
                check('removal_order', removed is None and (updated is link or updated == errno.ENOLINK))
                final = link.info()
                check('retired_generation', final['detached']
                      and final['epoch'] == current['epoch'] + 1 + (updated is link)
                      and final['program_id'] == program_id(link, old if updated is link else chosen))
                group.mkdir()
                move(worker, group)
                observe('recreated', worker)
                # Keep the retired link open while the other version takes the
                # same path. Closing it must leave the new binding intact.
                other = 1 - winner
                with (first, second)[other].bind(scope='cgroup', cgroup=group) as fresh:
                    rebound = fresh.info()
                    observe('rebound', worker, results[other])
                    link.close()
                    check('rebound_unchanged', fresh.info() == rebound)
                    observe('retired_closed', worker, results[other])
                observe('rebound_closed', worker)

                # Keep the worker in the live cgroup. Both predicates select
                # it, so only explicit rollback can restore native dispatch.
                with (first, second)[winner].bind(scope='cgroup', cgroup=group) as owner, \
                     selection(owner, group, 1) as replacement:
                    initial = owner.info()
                    observe('before_unlink', worker, values)
                    changed, unlinked = race(lambda: owner.update(replacement), owner.unlink)
                    check('unlink_order', unlinked is None and (changed is owner or changed == errno.ENOLINK))
                    retained = program_id(owner, replacement) if changed is owner else initial['program_id']
                    check('unlink_generation', owner.info() == dict(
                        initial, detached=True, epoch=initial['epoch'] + 1 + (changed is owner),
                        program_id=retained))
                    observe('unlinked', worker)
                    with (first, second)[other].bind(scope='cgroup', cgroup=group):
                        observe('after_unlink_rebind', worker, results[other])
                    observe('after_unlink_close', worker)
                print(json.dumps(dict(iteration=iteration, owner=winner, active=chosen == active,
                                      updated_before_removal=updated is link,
                                      updated_before_unlink=changed is owner)), flush=True)
                move(worker, group.parent)
                group.rmdir()


def worker():
    for line in sys.stdin:
        operation = line.strip()
        if operation == 'quit':
            return
        if operation == 'exec':
            value = json.loads(subprocess.check_output([sys.executable, SCRIPT, 'once'], text=True))
        elif operation == 'fork':
            read, write = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(read)
                os.write(write, json.dumps(sample()).encode())
                os._exit(0)
            os.close(write)
            with os.fdopen(read) as stream:
                value = json.load(stream)
            _, status = os.waitpid(pid, 0)
            if status:
                raise RuntimeError('forked worker failed')
        else:
            value = sample()
        print(json.dumps(value), flush=True)


def main(mode):
    observations, checks, calls, workers, observers = [], [], [], [], []
    native = sample()

    def check(name, condition):
        checks.append(dict(check=name, passed=int(bool(condition))))
        if not condition:
            raise AssertionError(name)

    def start():
        process = subprocess.Popen([sys.executable, SCRIPT, 'worker'], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, text=True)
        workers.append(process)
        return process

    def move(process, group):
        (group/'cgroup.procs').write_text(str(process.pid))

    def observe(phase, process=None, expected=None, operation='sample'):
        if process:
            process.stdin.write(operation+'\n')
            process.stdin.flush()
            value = json.loads(process.stdout.readline())
        else:
            value = sample()
        observations.append(dict(phase=phase, worker=process.pid if process else os.getpid(),
                                 operation=operation, pgid=value[0], sid=value[1]))
        check(phase, value == (native if expected is None else expected))

    @contextmanager
    def refused(name, expected):
        try:
            yield
        except OSError as error:
            check(name, error.errno == expected)
            return
        raise AssertionError(name+' unexpectedly succeeded')

    def scoped_ownership(policy, component):
        sibling = root/'sibling'
        parent.mkdir()
        child.mkdir()
        sibling.mkdir()
        move(a, child)
        move(b, sibling)
        with ComponentVersion(component, '/inputs/first.o', policy=policy) as first, \
             ComponentVersion(component, '/inputs/second.o', policy=policy) as second:
            first.load()
            second.load()
            with second.bind(scope='cgroup', cgroup=sibling):
                for owner, conflict in [(parent, child), (child, parent)]:
                    with first.bind(scope='cgroup', cgroup=owner) as link, \
                         selection(link, owner, 0) as off, selection(link, owner, 1) as on:
                        initial = link.info()
                        link.update(off)
                        disabled = link.info()
                        check('off_epoch', disabled['epoch'] == initial['epoch'] + 1)
                        observe('off', a)
                        with refused('reserved_while_off', errno.EBUSY):
                            second.bind(scope='cgroup', cgroup=conflict).close()
                        check('reservation_unchanged', link.info() == disabled)
                        observe('peer_while_off', b, [64001, 64002])

                        link.update(on, expected=off)
                        enabled = link.info()
                        check('on_epoch', enabled['epoch'] == disabled['epoch'] + 1)
                        observe('on', a, [63001, 63002])
                        with refused('old_selector', errno.EPERM):
                            link.update(off, expected=off)
                        check('generation_unchanged', link.info() == enabled)
                        observe('peer_while_on', b, [64001, 64002])

                        link.update(off, expected=on)
                        check('off_again', link.info() == dict(disabled, epoch=disabled['epoch'] + 2))
                        observe('off_again', a)
                        # Matching compares the current program, even after two updates.
                        link.update(on, expected=off)
                        check('on_again', link.info() == dict(enabled, epoch=enabled['epoch'] + 2))
                        observe('on_again', a, [63001, 63002])
                        link.unlink()
                        check('unlinked_once', link.info() == dict(
                            enabled, detached=True, epoch=enabled['epoch'] + 3))
                        observe('withdrawn', a)
                        observe('peer_after_withdrawal', b, [64001, 64002])
                        with second.bind(scope='cgroup', cgroup=conflict):
                            observe('reservation_reused', a, [64001, 64002])
                        observe('released', a)
                observe('peer_after_release', b, [64001, 64002])

                # Keep only the pin during removal. The same path must not
                # reconnect the retired rule to the new cgroup.
                pin = '/sys/fs/bpf/inactive_rule'
                with second.bind(scope='cgroup', cgroup=child) as link:
                    with selection(link, child, 0) as off:
                        link.update(off)
                    disabled = link.info()
                    link.pin(pin)
                observe('pinned_off', a)
                move(a, parent)
                child.rmdir()
                with ComponentLink.open(pin) as retired:
                    os.unlink(pin)
                    check('retired_pin', retired.info() == dict(
                        disabled, detached=True, epoch=disabled['epoch'] + 1))
                    child.mkdir()
                    move(a, child)
                    observe('new_child_native', a)
                    observe('peer_after_removal', b, [64001, 64002])
                    with first.bind(scope='cgroup', cgroup=child) as fresh, \
                         selection(fresh, child, 1) as active:
                        current = fresh.info()
                        with refused('retired_update', errno.ENOLINK):
                            retired.update(active)
                        check('fresh_unchanged', fresh.info() == current)
                        observe('new_child_selected', a, [63001, 63002])
                        retired.close()
                        check('fresh_after_close', fresh.info() == current)
                        observe('new_child_still_selected', a, [63001, 63002])
                        observe('peer_after_close', b, [64001, 64002])
                    observe('new_child_released', a)
            observe('peer_restored', b)
        move(a, root)
        move(b, root)
        child.rmdir()
        parent.rmdir()
        sibling.rmdir()

    root = Path('/sys/fs/cgroup')
    parent, child = root/'component', root/'component/child'
    try:
        observe('native_peer')
        a, b = start(), start()
        observe('native_worker_a', a)
        observe('native_worker_b', b)
        if mode == 'oracle':
            observe('native_fork', a, operation='fork')
            observe('native_exec', a, operation='exec')
            return
        component = Components.open(CATALOG).get(NAME)
        check('discovered_members', component['members'] == ['__x64_sys_getpgid', '__x64_sys_getsid'])
        check('complete_entries', component['entry_points'] == component['members'])
        # The synthetic discovery table groups the two syscalls. Bind the
        # actual syscall roots so the worker probes traverse the selected set.
        component = dict(members=component['members'], entry_points=component['entry_points'],
                         entry_bindings=[dict(function=name, target=name) for name in component['entry_points']])
        if mode in ('safe', 'livepatch'):
            concurrent_rules(mode, component, parent, a, move, observe, check)
            scoped_ownership(mode, component)
            return
        parent.mkdir();child.mkdir()
        move(a, parent);move(b, child)
        with ComponentVersion(component, '/inputs/first.o') as first, \
             ComponentVersion(component, '/inputs/second.o') as second:
            first.load(logs='/output/first-verifier')
            second.load(logs='/output/second-verifier')
            one, two = Observer(first, 'cgroup-first'), Observer(second, 'cgroup-second')
            observers += [one, two]
            check('unlinked_jit_calls', one.counts() == two.counts() == [0, 0])
            with first.bind(scope='cgroup', cgroup=parent) as link:
                link.pin('/sys/fs/bpf/component_link')
                info = link.info()
                check('cgroup_link_info', info['type'] == 'kernel_rule' and info['versions'] == 1
                      and info['program_id'] > 0 and not info['detached'])
                with refused('owner_conflict', errno.EBUSY):
                    second.bind(scope='cgroup', cgroup=parent).close()
                with refused('child_conflict', errno.EBUSY):
                    second.bind(scope='cgroup', cgroup=child).close()
                check('owner_unchanged', link.info() == info)
                observe('selected_parent', a, [63001, 63002])
                observe('inherited_child', b, [63001, 63002])
                observe('unselected_peer')
                observe('selected_fork', a, [63001, 63002], 'fork')
                observe('selected_exec', a, [63001, 63002], 'exec')
                check('first_jit_calls', one.counts() == [4, 4])
                with selection(link, parent, 0) as empty, selection(link, parent, 1) as active:
                    link.update(empty)
                    disabled = link.info()
                    check('selection_disabled', disabled['epoch'] > info['epoch']
                          and disabled['program_id'] != info['program_id'])
                    observe('disabled_parent', a)
                    observe('disabled_child', b)
                    with refused('stale_update', errno.EPERM):
                        link.update(active, expected=active)
                    check('stale_unchanged', link.info() == disabled)
                    link.update(active, expected=empty)
                    restored = link.info()
                    check('selection_restored', restored['epoch'] > disabled['epoch']
                          and restored['program_id'] != disabled['program_id'])
                observe('updated_parent', a, [63001, 63002])
                observe('updated_child', b, [63001, 63002])
                sibling = root/'sibling'
                sibling.mkdir()
                move(b, sibling)
                with second.bind(scope='cgroup', cgroup=sibling):
                    observe('selected_sibling', b, [64001, 64002])
                    observe('parent_unchanged', a, [63001, 63002])
                observe('sibling_closed', b)
                move(b, child)
                sibling.rmdir()
                observe('back_in_child', b, [63001, 63002])
                move(a, root);observe('move_out', a)
                move(a, parent);observe('move_back', a, [63001, 63002])
                pinned = link.info()
            with ComponentLink.open('/sys/fs/bpf/component_link') as link:
                check('pin_reopen', link.info() == pinned)
                observe('creator_closed_pin_active', a, [63001, 63002])
                link.unlink(pin='/sys/fs/bpf/component_link')
            observe('detached_parent', a);observe('detached_child', b)
            calls += [dict(phase='api_first', counts=one.counts()), dict(phase='api_second', counts=two.counts())]
            check('api_jit_calls', one.counts() == [10, 10] and two.counts() == [1, 1])
            with second.bind(scope='cgroup', cgroup=child):
                with refused('ancestor_conflict', errno.EBUSY):
                    first.bind(scope='cgroup', cgroup=parent).close()
            one.close();two.close()
            first.pin('/sys/fs/bpf/api_first')
            second.pin('/sys/fs/bpf/api_second')
        with ComponentVersion(component, '/sys/fs/bpf/api_first', pinned=True) as first:
            link = first.bind(scope='cgroup', cgroup=parent)
            observe('last_reference_active', a, [63001, 63002])
            link.close()
            observe('last_reference_restored', a)
        for pin in ['api_first', 'api_second']:
            with ComponentVersion(component, '/sys/fs/bpf/'+pin, pinned=True) as version:
                version.unpin('/sys/fs/bpf/'+pin)
        check('pins_removed', not list(Path('/sys/fs/bpf').iterdir()))
        move(a, root);move(b, root)
        child.rmdir()
        # A new cgroup at the same path has a different identity.
        with ComponentVersion(component, '/inputs/first.o') as first:
            first.load()
            with first.bind(scope='cgroup', cgroup=parent) as link:
                with selection(link, parent, 0) as empty:
                    parent.rmdir()
                    removed = link.info()
                    check('removed_cgroup_detached', removed['detached'])
                    with refused('detached_update', errno.ENOLINK):
                        link.update(empty)
                    check('detached_unchanged', link.info() == removed)
                parent.mkdir()
                move(a, parent)
                observe('recreated_native', a)
                move(a, root)
                parent.rmdir()
    finally:
        for process in workers:
            if process.poll() is None:
                process.stdin.write('quit\n');process.stdin.flush()
            check('worker_exit', process.wait(timeout=10) == 0)
        for observer in observers:
            observer.close()
        for name, fields, rows in [('checks.csv', ['check','passed'], checks),
            ('observations.csv', ['phase','worker','operation','pgid','sid'], observations)]:
            with (Path('/output')/name).open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fields, lineterminator='\n');writer.writeheader();writer.writerows(rows)
        Path('/output/jit-hits.json').write_text(json.dumps(calls)+'\n')


if len(sys.argv) == 2 and sys.argv[1] == 'worker':
    worker()
elif len(sys.argv) == 2 and sys.argv[1] == 'once':
    print(json.dumps(sample()))
else:
    main(sys.argv[1])
