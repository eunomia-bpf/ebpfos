"""KVM control for the component library and its single RT command."""
import csv
import ctypes as C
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
