"""KVM control for the component library and its single RT command."""
import csv
import ctypes as C
import errno
import json
import os
from pathlib import Path
import subprocess
import sys

from runtime.link.api import Components, ComponentVersion, ComponentLink

ROOT = Path('/repo')
INPUTS = Path('/inputs')
CATALOG = INPUTS/'catalog.json.gz'
COMPONENT = 'operations:rt_component_operations'
CASES = [(-(1 << 40), -(1 << 39)), (-1, 0), (0, 7), (7, 9), ((1 << 40)-1, (1 << 39))]


class Observer:
    def __init__(self, version, tag, *, native_module=None):
        self.lib = C.CDLL('/libobserver.so')
        self.lib.component_observer_open.argtypes = [C.c_int, C.c_char_p, C.c_char_p, C.c_char_p, C.POINTER(C.c_void_p)]
        self.lib.component_observer_close.argtypes = [C.c_void_p]
        self.lib.component_observer_count.argtypes = [C.c_void_p, C.POINTER(C.c_uint64)]
        self.handles = []
        for row in version.programs():
            handle = C.c_void_p()
            target = row['member']
            fd = row['fd']
            if row.get('staged'):
                if not native_module:
                    raise ValueError('native observation requires its resident module')
                target, fd = native_module+':'+target, 0
            result = self.lib.component_observer_open(fd, target.encode(), b'/observer.o',
                ('/output/observer-'+tag+'-'+row['member']+'.log').encode(), C.byref(handle))
            if result < 0:
                self.close()
                raise OSError(-result, os.strerror(-result))
            self.handles.append(handle)

    def counts(self):
        values = []
        for handle in self.handles:
            value = C.c_uint64()
            result = self.lib.component_observer_count(handle, C.byref(value))
            if result < 0:
                raise OSError(-result, os.strerror(-result))
            values.append(value.value)
        return values

    def close(self):
        for handle in self.handles:
            self.lib.component_observer_close(handle)
        self.handles = []


def probe(a, b):
    parameters = Path('/sys/module/component_fixture/parameters')
    (parameters/'argument_a').write_text(str(a))
    (parameters/'argument_b').write_text(str(b))
    return tuple(map(int, Path('/proc/rt_component_probe').read_text().strip().split(',')))


def main(mode):
    catalog = Components.open(CATALOG)
    component = catalog.get(COMPONENT)
    observations = []
    checks = []
    hits = []
    observers = []

    def check(name, condition):
        checks.append(dict(check=name, passed=int(bool(condition))))
        if not condition:
            raise AssertionError(name)

    def observe(phase, delta):
        for a, b in CASES:
            x, y = probe(a, b)
            observations.append(dict(phase=phase, a=a, b=b, first=x, second=y))
            check(phase+'_body', (x, y) == (a+delta[0], b+delta[1]))

    def refused(name, function):
        try:
            function()
        except OSError as error:
            checks.append(dict(check=name+'_errno_'+str(error.errno), passed=1))
            return error.errno
        raise AssertionError(name+' unexpectedly succeeded')

    def command(*args, success=True):
        process = subprocess.run([sys.executable, ROOT/'tools/rt.py', 'components', *map(str, args)],
                                 capture_output=True, text=True)
        with Path('/output/commands.jsonl').open('a') as stream:
            stream.write(json.dumps(dict(argv=list(map(str, args)), returncode=process.returncode,
                                        stdout=process.stdout, stderr=process.stderr))+'\n')
        check('command_status', (process.returncode == 0) == success)
        return json.loads(process.stdout) if success else None

    try:
        observe('native', (1, 2))
        if mode == 'oracle':
            return
        check('discovered_members', component['members'] == ['rt_component_a', 'rt_component_b'])
        check('no_outside_calls', not component['imports'] and not component['inline_callers'])
        refused('incomplete_object', lambda: ComponentVersion(component, INPUTS/'missing.o'))
        with ComponentVersion(component, INPUTS/'same.o') as same, \
             ComponentVersion(component, INPUTS/'second.o') as changed, \
             ComponentVersion(component, INPUTS/'bad.o') as bad:
            same.load(logs='/output/api-same-logs').pin('/sys/fs/bpf/api_same')
            changed.load(logs='/output/api-changed-logs')
            bad.load(logs='/output/api-bad-logs')
            first_observer, second_observer = Observer(same, 'api-first'), Observer(changed, 'api-second')
            observers += [first_observer, second_observer]
            check('jit_not_yet_called', first_observer.counts() == second_observer.counts() == [0, 0])
            with ComponentVersion(component, '/sys/fs/bpf/api_same', pinned=True) as reopened:
                check('program_reopen', [p['id'] for p in same.programs()] == [p['id'] for p in reopened.programs()])
            observe('unlinked_load', (1, 2))
            with same.bind(scope='global', module='component_fixture') as link:
                link.pin('/sys/fs/bpf/api_link')
                before = link.info()
                check('component_link', before['count'] == 2 and not before['detached'])
                observe('api_same', (1, 2))
                check('first_jit_calls', first_observer.counts() == [len(CASES), len(CASES)])
                link.update(changed, expected=same)
                active = link.info()
                check('all_programs_updated', active['count'] == 2 and
                      [p['program_id'] for p in active['members']] == [p['id'] for p in changed.programs()])
                observe('api_second', (1, 2))
                check('second_jit_calls', second_observer.counts() == [len(CASES), len(CASES)])
                check('old_jit_not_reentered', first_observer.counts() == [len(CASES), len(CASES)])
                refused('stale_update', lambda: link.update(same, expected=same))
                check('stale_unchanged', link.info() == active)
                refused('wrong_abi', lambda: link.update(bad, expected=changed))
                check('abi_unchanged', link.info() == active)
                observe('api_after_refusal', (1, 2))
                with ComponentLink.open('/sys/fs/bpf/api_link') as opened:
                    check('link_reopen', opened.info() == active)
                    refused('owner_conflict', lambda: same.link(module='component_fixture'))
                    link.unlink(pin='/sys/fs/bpf/api_link')
                    check('detached', opened.info()['detached'])
                observe('api_restored', (1, 2))
                hits += [dict(phase='api_first', counts=first_observer.counts()),
                         dict(phase='api_second', counts=second_observer.counts())]
            first_observer.close();second_observer.close()
            same.unpin('/sys/fs/bpf/api_same')
        base = ['--catalog', CATALOG, '--component', COMPONENT]
        command('load', *base, '--object', INPUTS/'same.o', '--pin', '/sys/fs/bpf/cli_same', '--logs', '/output/cli-same-logs')
        command('load', *base, '--object', INPUTS/'second.o', '--pin', '/sys/fs/bpf/cli_changed', '--logs', '/output/cli-changed-logs')
        listed = command('list', *base, '--version-pin', '/sys/fs/bpf/cli_same')
        check('command_version_members', len(listed['programs']) == 2)
        with ComponentVersion(component, '/sys/fs/bpf/cli_same', pinned=True) as first, \
             ComponentVersion(component, '/sys/fs/bpf/cli_changed', pinned=True) as second:
            first_observer, second_observer = Observer(first, 'cli-first'), Observer(second, 'cli-second')
            observers += [first_observer, second_observer]
        command('bind', *base, '--version-pin', '/sys/fs/bpf/cli_same', '--pin', '/sys/fs/bpf/cli_link',
                '--scope', 'global', '--module', 'component_fixture')
        observe('cli_same', (1, 2))
        check('command_first_jit', first_observer.counts() == [len(CASES), len(CASES)])
        command('update', *base, '--version-pin', '/sys/fs/bpf/cli_changed', '--link-pin', '/sys/fs/bpf/cli_link',
                '--expected-version-pin', '/sys/fs/bpf/cli_same')
        observe('cli_second', (1, 2))
        check('command_second_jit', second_observer.counts() == [len(CASES), len(CASES)])
        check('command_old_jit_stopped', first_observer.counts() == [len(CASES), len(CASES)])
        command('update', *base, '--version-pin', '/sys/fs/bpf/cli_same', '--link-pin', '/sys/fs/bpf/cli_link',
                '--expected-version-pin', '/sys/fs/bpf/cli_same', success=False)
        observe('cli_after_refusal', (1, 2))
        check('command_link_members', command('list', '--link-pin', '/sys/fs/bpf/cli_link')['count'] == 2)
        command('unlink', '--link-pin', '/sys/fs/bpf/cli_link')
        observe('cli_restored', (1, 2))
        # Final close, without an explicit detach, has standard bpf_link rollback.
        with ComponentVersion(component, '/sys/fs/bpf/cli_changed', pinned=True) as changed:
            with changed.link(module='component_fixture'):
                observe('final_close_active', (1, 2))
            observe('final_close_restored', (1, 2))
        hits += [dict(phase='cli_first', counts=first_observer.counts()),
                 dict(phase='cli_second', counts=second_observer.counts())]
        first_observer.close();second_observer.close()
        for name in ['cli_same', 'cli_changed']:
            command('unload', *base, '--version-pin', '/sys/fs/bpf/'+name)
        check('pins_removed', not list(Path('/sys/fs/bpf').iterdir()))
    finally:
        for observer in observers:
            observer.close()
        Path('/output/jit-hits.json').write_text(json.dumps(hits)+'\n')
        for filename, rows, fields in [('checks.csv', checks, ['check', 'passed']),
                                       ('observations.csv', observations, ['phase', 'a', 'b', 'first', 'second'])]:
            with (Path('/output')/filename).open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fields, lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)


if __name__ == '__main__':
    main(sys.argv[1])
