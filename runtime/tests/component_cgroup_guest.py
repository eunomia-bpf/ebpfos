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

    def command(*args, success=True):
        process = subprocess.run([sys.executable, '/repo/tools/rt.py', 'components', *map(str, args)],
                                 capture_output=True, text=True)
        with Path('/output/commands.jsonl').open('a') as stream:
            stream.write(json.dumps(dict(argv=list(map(str, args)), returncode=process.returncode,
                                        stdout=process.stdout, stderr=process.stderr))+'\n')
        check('command_status', (process.returncode == 0) == success)
        return json.loads(process.stdout) if success else json.loads(process.stderr)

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
        common = ['--catalog', CATALOG, '--component', NAME]
        command('load', *common, '--object', '/inputs/first.o', '--pin', '/sys/fs/bpf/cli_first')
        command('load', *common, '--object', '/inputs/second.o', '--pin', '/sys/fs/bpf/cli_second')
        with ComponentVersion(component, '/sys/fs/bpf/cli_first', pinned=True) as first, \
             ComponentVersion(component, '/sys/fs/bpf/cli_second', pinned=True) as second:
            one, two = Observer(first, 'command-first'), Observer(second, 'command-second')
            observers += [one, two]
            command('bind', *common, '--version-pin', '/sys/fs/bpf/cli_first', '--scope', 'cgroup',
                    '--cgroup', parent, '--pin', '/sys/fs/bpf/cli_link')
            observe('command_selected', a, [63001, 63002]);observe('command_inherited', b, [63001, 63002])
            observe('command_unselected_peer')
            command('update', *common, '--version-pin', '/sys/fs/bpf/cli_second', '--link-pin', '/sys/fs/bpf/cli_link',
                    '--expected-version-pin', '/sys/fs/bpf/cli_first')
            failed = command('update', *common, '--version-pin', '/sys/fs/bpf/cli_first', '--link-pin', '/sys/fs/bpf/cli_link',
                             '--expected-version-pin', '/sys/fs/bpf/cli_first', success=False)
            check('command_stale_errno', failed['errno'] == errno.EPERM)
            observe('command_updated_parent', a, [64001, 64002]);observe('command_updated_child', b, [64001, 64002])
            state = command('list', '--link-pin', '/sys/fs/bpf/cli_link')
            check('command_list_scope', state['cgroup_id'] == info['cgroup_id'] and state['revision'] == 2)
            command('unlink', '--link-pin', '/sys/fs/bpf/cli_link')
            observe('command_restored_parent', a);observe('command_restored_child', b)
            check('command_jit_calls', one.counts() == two.counts() == [2, 2])
            calls += [dict(phase='command_first', counts=one.counts()), dict(phase='command_second', counts=two.counts())]
            one.close();two.close()
        with ComponentVersion(component, '/sys/fs/bpf/api_first', pinned=True) as first:
            link = first.bind(scope='cgroup', cgroup=parent)
            observe('last_reference_active', a, [63001, 63002])
            link.close()
            observe('last_reference_restored', a)
        for pin in ['api_first', 'api_second', 'cli_first', 'cli_second']:
            command('unload', *common, '--version-pin', '/sys/fs/bpf/'+pin)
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
