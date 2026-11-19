"""F8 context calls use the same admission checker for Native and eBPF code."""
import copy
import ctypes
import subprocess
from pathlib import Path

import pytest
from verifier.runtime.link.context_contract import admit, certificate, Program, Error

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(scope='module')
def library(tmp_path_factory):
    work = tmp_path_factory.mktemp('context-contract')
    out = work / 'context.so'
    stub = work / 'publication.c'
    stub.write_text('''#include "context_admission.h"
static int publications;
int rt_test_publications(void) { return publications; }
int rt_entry_link_create(int b, const uint32_t *t, const int *p, uint32_t n)
{ (void)b;(void)t;(void)p;(void)n;publications++;return 42; }
int rt_kernel_rule_link(int b, const struct bpf_kernel_rule_version *v, uint32_t n, int cgroup)
{ (void)b;(void)v;(void)n;(void)cgroup;publications++;return 42; }
''')
    subprocess.run(['clang-18', '-D__EXPORTED_HEADERS__', '-std=gnu11', '-shared', '-fPIC',
                    '-Wall', '-Wextra', '-Werror', '-I', ROOT / 'kernel/include/uapi',
                    '-I', ROOT / 'verifier/runtime/link', '-I', ROOT / 'runtime/link',
                    ROOT / 'verifier/runtime/link/context_contract.c',
                    ROOT / 'verifier/runtime/link/context_admission.c', stub, '-o', out], check=True)
    return ctypes.CDLL(str(out), use_errno=True)


def state(kind='task', *, held=None, irq=False, sleepable=True, stack=()):
    return dict(kind=kind, held=held or {}, irq_disabled=irq, sleepable=sleepable, irq_stack=list(stack))


def program(steps, *, before=None, after=None, kind='task'):
    before = before or state(kind, held={'owner': 1})
    after = after or copy.deepcopy(before)
    return dict(resources=[
        dict(name='owner', object='file', kind='reference'),
        dict(name='borrow', object='file', kind='reference'),
        dict(name='lock', object='lock', kind='spin'),
        dict(name='mutex', object='mutex', kind='mutex'),
        dict(name='rcu', object='rcu', kind='rcu'),
        dict(name='flags', object='flags', kind='irq_save'),
        dict(name='inner_flags', object='inner_flags', kind='irq_save')],
        functions=[dict(name='entry', before=before, after=after,
                        blocks=[dict(before=before, steps=steps, successors=[])])],
        entries=[dict(function=0, before=before, after=after)])


def op(operation, resource=None, **kw):
    return dict(operation=operation, **({'resource': resource} if resource else {}), **kw)


@pytest.mark.parametrize('kind', ['task', 'softirq', 'hardirq', 'nmi', 'boot'])
def test_balanced_resource_calls_in_every_entry_context(library, kind):
    s = state(kind, held={'owner': 1}, irq=kind in ('hardirq', 'nmi'), sleepable=kind == 'task')
    steps = [op('get_ref', 'borrow', parent='owner'), op('save_irq', 'flags'),
             op('acquire', 'lock'), op('acquire', 'rcu'), op('use', 'borrow'),
             op('release', 'rcu'), op('release', 'lock'), op('restore_irq', 'flags'),
             op('release', 'borrow')]
    admit(library, program(steps, before=s))


@pytest.mark.parametrize('kind', ['softirq', 'hardirq', 'nmi'])
def test_sleep_and_blocking_lock_require_task_or_ready_boot(library, kind):
    for action in (op('sleep'), op('acquire', 'mutex')):
        with pytest.raises(OSError, match='atomic context'):
            admit(library, program([action], kind=kind))
    admit(library, program([op('sleep')], kind='task'))
    admit(library, program([op('sleep')], kind='boot'))
    with pytest.raises(OSError, match='atomic context'):
        admit(library, program([op('sleep')], before=state('boot', sleepable=False)))


@pytest.mark.parametrize('held,irq', [({'lock': 1}, False), ({'rcu': 1}, False), ({}, True)])
def test_task_cannot_sleep_with_atomic_obligations(library, held, irq):
    with pytest.raises(OSError, match='sleep in atomic context'):
        admit(library, program([op('sleep')], before=state(held=held, irq=irq)))


def test_reference_lifetime_and_nested_irq_tokens(library):
    for actions, reason in [
        ([op('release', 'borrow')], 'without ownership'),
        ([op('get_ref', 'borrow', parent='owner')], 'return obligations'),
        ([op('get_ref', 'borrow', parent='owner')], 'live parent'),
        ([op('save_irq', 'flags'), op('save_irq', 'inner_flags'), op('restore_irq', 'flags')], 'restore order')]:
        before = state(held={} if reason == 'live parent' else {'owner': 1})
        with pytest.raises(OSError, match=reason):
            admit(library, program(actions, before=before))
    admit(library, program([op('save_irq', 'flags'), op('save_irq', 'inner_flags'),
                            op('restore_irq', 'inner_flags'), op('restore_irq', 'flags')]))


@pytest.mark.parametrize('kind,irq', [('task', False), ('task', True),
    ('softirq', False), ('softirq', True), ('hardirq', True), ('nmi', True), ('boot', False), ('boot', True)])
def test_irq_assertions_check_the_current_state_without_changing_it(library, kind, irq):
    for disabled in [False, True]:
        action = op('require_irqs_disabled' if disabled else 'require_irqs_enabled')
        data = program([action], before=state(kind, irq=irq, sleepable=kind == 'task'))
        if irq == disabled:
            admit(library, data)
        else:
            with pytest.raises(OSError, match='interrupts must be'):
                admit(library, data)
    admit(library, program([op('save_irq', 'flags'), op('require_irqs_disabled'),
                            op('restore_irq', 'flags'),
                            op('require_irqs_disabled' if irq else 'require_irqs_enabled')],
                           before=state(kind, irq=irq, sleepable=kind == 'task')))
    with pytest.raises(OSError, match='interrupts must be'):
        admit(library, program([op('enable_irq' if irq else 'disable_irq'),
                                op('require_irqs_disabled' if irq else 'require_irqs_enabled'),
                                op('disable_irq' if irq else 'enable_irq')], before=state(kind, irq=irq, sleepable=kind == 'task')))


def test_native_call_contracts_preserve_the_callers_resources(library):
    p = program([op('call', callee=1)])
    initial = p['functions'][0]['before']
    p['functions'].append(dict(name='native_leaf', before=initial, after=initial, external=True))
    admit(library, p)
    p['functions'][1]['after'] = state(held={})
    with pytest.raises(OSError, match='return obligations'):
        admit(library, p)
    p['functions'][1]['before'] = state(held={})
    with pytest.raises(OSError, match='callee entry obligations'):
        admit(library, p)


def test_transitive_sleep_and_cfg_join_are_checked(library):
    p = program([op('call', callee=1)], kind='softirq')
    initial = p['functions'][0]['before']
    p['functions'].append(dict(name='native_wait', before=initial, after=initial,
                               external=True, may_sleep=True))
    with pytest.raises(OSError, match='sleep in atomic context'):
        admit(library, p)
    p = program([op('acquire', 'rcu')])
    block = p['functions'][0]['blocks'][0]
    block['successors'] = [1]
    p['functions'][0]['blocks'].append(dict(before=p['functions'][0]['before'], steps=[], successors=[]))
    with pytest.raises(OSError, match='control-flow join'):
        admit(library, p)
    # A balanced loop has a finite certificate; no loop bound is imposed.
    block['steps'] = [op('acquire', 'rcu'), op('release', 'rcu')]
    block['successors'] = [0, 1]
    admit(library, p)


def test_lock_aliases_cannot_hide_reentrant_acquisition(library):
    p = program([])
    p['resources'][3]['object'] = 'lock'
    with pytest.raises(OSError, match='lock aliases'):
        admit(library, p)


def test_admission_stops_before_publication(library):
    check = library.rt_entry_link_context
    check.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_int),
                      ctypes.c_uint32, ctypes.POINTER(Program), ctypes.POINTER(Error)]
    before = library.rt_test_publications()
    error = Error()
    good = certificate(program([op('sleep')]))
    assert check(1, None, None, 1, ctypes.byref(good), ctypes.byref(error)) == 42
    bad = certificate(program([op('sleep')], kind='softirq'))
    assert check(1, None, None, 1, ctypes.byref(bad), ctypes.byref(error)) == -1
    assert error.reason == b'sleep in atomic context'
    assert library.rt_test_publications() == before + 1


def test_v_uses_the_same_checker_after_loading(library):
    from types import SimpleNamespace
    from runtime.link.component_version import _admit_context
    loaded = SimpleNamespace(lib=library, programs=lambda: [dict(fd=7)])
    _admit_context([loaded], program([]))
    with pytest.raises(OSError, match='sleep in atomic context'):
        _admit_context([loaded], program([op('sleep')], kind='hardirq'))
    unloaded = SimpleNamespace(lib=library, programs=lambda: [dict(fd=-1)])
    with pytest.raises(OSError, match='load programs before context admission'):
        _admit_context([unloaded], program([]))


def test_irq_shared_lock_excludes_even_temporary_irq_enable(library):
    steps = [op('save_irq', 'flags'), op('acquire', 'lock'),
             op('enable_irq'), op('disable_irq'),
             op('release', 'lock'), op('restore_irq', 'flags')]
    p = program(steps)
    # Ordinary spin locks need not exclude a local interrupt handler.
    admit(library, p)
    p['resources'][2]['kind'] = 'spin_irq'
    with pytest.raises(OSError, match='IRQ-shared lock requires disabled interrupts'):
        admit(library, p)
    p['functions'][0]['blocks'][0]['steps'] = [steps[0], steps[1], *steps[4:]]
    admit(library, p)
    p['functions'][0]['blocks'][0]['steps'] = [op('acquire', 'lock'), op('release', 'lock')]
    with pytest.raises(OSError, match='IRQ-shared lock requires disabled interrupts'):
        admit(library, p)


def test_opaque_native_effect_cannot_enable_irq_under_shared_lock(library):
    initial = state(held={'lock': 1}, irq=True)
    p = program([op('call', callee=1)], before=initial)
    p['resources'][2]['kind'] = 'spin_irq'
    p['functions'].append(dict(name='native_enable', before=initial,
        after=state(held={'lock': 1}, irq=False), external=True))
    with pytest.raises(OSError, match='invalid function context contract'):
        admit(library, p)


@pytest.mark.parametrize('token,restore', [
    ('lock', op('acquire', 'lock')), ('rcu', op('acquire', 'rcu')),
    ('borrow', op('get_ref', 'borrow', parent='owner'))])
def test_inherited_token_cannot_be_released_and_recreated(library, token, restore):
    before = state(held={'owner': 1, token: 1})
    with pytest.raises(OSError, match='inherited token released'):
        admit(library, program([op('release', token), restore], before=before))


def test_inherited_rcu_scope_cannot_be_dropped_across_native_calls(library):
    before = state(held={'rcu': 1})
    empty = state()
    p = program([op('call', callee=1), op('call', callee=2)], before=before)
    p['functions'] += [dict(name='native_rcu_exit', before=before, after=empty, external=True),
                       dict(name='native_rcu_enter', before=empty, after=before, external=True)]
    with pytest.raises(OSError, match='inherited token released'):
        admit(library, p)
