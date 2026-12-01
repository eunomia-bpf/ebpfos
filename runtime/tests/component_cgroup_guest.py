"""Real cgroup component-library and command controls, plus pipe workers."""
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

    def refused(name, function, expected):
        try:
            function()
        except OSError as error:
            check(name+'_errno_'+str(error.errno), error.errno == expected)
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
                check('cgroup_link_info', info['count'] == 2 and info['cgroup_id'] > 0 and info['revision'] == 1)
                refused('owner_conflict', lambda: second.bind(scope='cgroup', cgroup=parent), errno.EBUSY)
                observe('selected_parent', a, [63001, 63002])
                observe('inherited_child', b, [63001, 63002])
                observe('unselected_peer')
                observe('selected_fork', a, [63001, 63002], 'fork')
                observe('selected_exec', a, [63001, 63002], 'exec')
                check('first_jit_calls', one.counts() == [4, 4])
                link.update(second, expected=first)
                check('revision_two', link.info()['revision'] == 2)
                refused('stale_update', lambda: link.update(first, expected=first), errno.EPERM)
                observe('updated_parent', a, [64001, 64002])
                observe('updated_child', b, [64001, 64002])
                with first.bind(scope='cgroup', cgroup=child) as override:
                    observe('child_override', b, [63001, 63002])
                    observe('parent_unchanged', a, [64001, 64002])
                observe('child_override_closed', b, [64001, 64002])
                move(a, root);observe('move_out', a)
                move(a, parent);observe('move_back', a, [64001, 64002])
            with ComponentLink.open('/sys/fs/bpf/component_link') as link:
                check('pin_reopen', link.info()['cgroup_id'] == info['cgroup_id'])
                observe('creator_closed_pin_active', a, [64001, 64002])
                link.unlink(pin='/sys/fs/bpf/component_link')
            observe('detached_parent', a);observe('detached_child', b)
            calls += [dict(phase='api_first', counts=one.counts()), dict(phase='api_second', counts=two.counts())]
            check('api_jit_calls', one.counts() == [5, 5] and two.counts() == [6, 6])
            # Close diagnostic links before measuring command generations.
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
        # An empty removed cgroup detaches its surviving pinned link.
        with ComponentVersion(component, '/inputs/first.o') as first:
            first.load()
            with first.bind(scope='cgroup', cgroup=parent) as link:
                parent.rmdir()
                check('removed_cgroup_detached', link.info()['detached'])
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
