"""Exercise cgroup rule selection, replacement and removal with live workers."""
from contextlib import contextmanager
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
        parent.mkdir();child.mkdir()
        move(a, parent);move(b, child)
        component = Components.open(CATALOG).get(NAME)
        check('discovered_members', component['members'] == ['__x64_sys_getpgid', '__x64_sys_getsid'])
        check('complete_entries', component['entry_points'] == component['members'])
        # The synthetic discovery table groups the two syscalls. Bind the
        # actual syscall roots so the worker probes traverse the selected set.
        component = dict(members=component['members'], entry_points=component['entry_points'],
                         entry_bindings=[dict(function=name, target=name) for name in component['entry_points']])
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
