"""Safe-policy admission profiles: B1/B2/B3 static checks on a real guest."""
import gzip
import json
from pathlib import Path
import struct
import subprocess

import pytest

from runtime.tests.fixtures.safety_policy import (
    build_driver, build_fixtures, check_loop_progress, component_files, load_objects, load_profiles,
    loop_declarations, profile_inputs, run_profiles,
)
from tests.toolchain import ROOT
from runtime.tests.test_safety_policy import boundary_driver, toolchain_path
from tools import toolchain
from tools.aot.elf import ELF, btf_dump
from tools.kvm_guest import guest

POINTER_READS = {
    'optional': (30, '0', '0'),
    'optional_claimed': (31, '0', '0'),
    'optional_tagged': (32, '0', '1'),
    'optional_checked': (33, '1', '1'),
    'task': (34, '0', '0'),
    'task_claimed': (35, '0', '0'),
    'task_tagged': (36, '0', '1'),
    'task_checked': (37, '1', '1'),
    'parent_read': (28, '1', '1'),
    'parent_read_tagged': (29, '1', '1'),
}


# Keep unconditional and conditional lock leaks together. This group can run
# unchanged across kernels with different boot-time write grants.
REGRESSIONS = {
    'b1_wrapper_tagged': (10, '0', '1'),
    'b1_wrapper_untagged': (11, '0', '1'),
    'b1_wrapper_sleep': (12, '1', '1'),
    'readonly_load': (25, '1', '1'),
    'readonly_store': (26, '0', '1'),
    'writable_store': (27, '1', '1'),
    'b2_leaked_lock': (5, '0', '1'),
    'b2_error_leak': (13, '0', '1'),
    'b2_error_cleanup': (14, '1', '1'),
    'b2_rcu_pair': (15, '1', '1'),
    'b2_rcu_unlock': (16, '0', '0'),
    'b2_rcu_leak': (17, '0', '0'),
    **POINTER_READS,
    'b3_wrong_field': (18, '0', '1'),
    'node_color': (22, '1', '1'),
    'parent_color': (23, '0', '1'),
    'parent_color_tagged': (24, '0', '1'),
    'native_record': (2, '1', '1'),
}


@pytest.mark.guest
def test_safety_policy_regressions(request, tmp_path):
    """Only load the controls. Reject unrelated setup errors as evidence."""
    image, output, run = profile_inputs(request, 'safety-regressions')
    files, _ = build_fixtures(tmp_path, run, REGRESSIONS)
    logs = run_profiles(tmp_path, image, output, files, REGRESSIONS)
    # Require successful call-site checking before the independent body check.
    for policy in ('safe', 'livepatch'):
        for name in ('readonly_load', 'readonly_store', 'writable_store'):
            log = logs[policy][name]
            caller, marker, body = log.partition('Validating access_word()')
            assert marker and "('access_word') is global and assumed valid" in caller, log[-1000:]
            # Check the declared permission even when livepatch allows the store.
            kind = 'mem' if name == 'writable_store' else 'rdonly_mem'
            _, argument, verdict = body.partition(f'R1={kind}(sz=8)')
            assert argument, (policy, name, body[-800:])
            if policy == 'safe' and name == 'readonly_store':
                assert 'R1 cannot write into rdonly_mem' in verdict, verdict[-800:]
            else:
                success = "('access_word') is safe for any args that match its prototype"
                assert success in verdict, (policy, name, verdict[-800:])
    common = {
        'b2_rcu_unlock': 'unmatched rcu read unlock',
        'b2_rcu_leak': 'bpf_rcu_read_lock-ed region',
    }
    safe_only = {
        'b1_wrapper_tagged': 'safe policy: sleepable native call',
        'b1_wrapper_untagged': 'safe policy: sleepable native call',
        'b2_leaked_lock': 'spin_lock-ed region',
        'b2_error_leak': 'spin_lock-ed region',
        'b3_wrong_field': 'safe policy: write to non-allowlisted',
        'parent_color': "invalid mem access 'scalar'",
        'parent_color_tagged': "invalid mem access 'scalar'",
    }
    for policy, checks in (('safe', common | safe_only), ('livepatch', common)):
        for name, needle in checks.items():
            log = logs[policy][name]
            assert needle in log, (policy, name, log[-800:])
    check_pointer_reads(tmp_path, image, output, files, logs)
    print(json.dumps(dict(policy_profiles=2, cases=len(REGRESSIONS),
                          rejections=sum(safe == '0' for _, safe, _ in REGRESSIONS.values()))))


def check_pointer_reads(tmp_path, image, output, files, logs):
    # Reuse the exact same objects without the component flag. The source
    # annotation must have no effect on either ordinary load policy.
    ordinary = load_objects(tmp_path, image, output, files, POINTER_READS,
                            'ordinary', component=False)
    for policy, records in ordinary.items():
        plain = {}
        for name, (row, log) in records.items():
            # Plain programs retain the strict pointer verdict under both policies.
            _, expected, _ = POINTER_READS[name]
            assert row['loaded'] == expected, (policy, name, row)
            assert row['error'] == ('0' if expected == '1' else '-13'), row
            plain[name] = log
        for component, traces in [(False, plain), (True, logs[policy])]:
            relax = component and policy == 'livepatch'
            check_nullable_reads(traces, relax, 'optional', 'mem_or_null')
            check_nullable_reads(traces, relax, 'task', 'trusted_ptr_or_null_task_struct')
            for name in ('parent_read', 'parent_read_tagged'):
                log = traces[name]
                kind = 'untrusted_ptr_task_struct' if component else 'rcu_ptr_task_struct'
                assert f'R1={kind}(' in log, (policy, name, log[-800:])
                claimed = relax and name == 'parent_read_tagged'
                assert ('relies on verifier option B;' in log) == claimed, log[-800:]
                assert ('relies on verifier option A;' in log) == (component and not claimed), log[-800:]


def check_nullable_reads(logs, relax, prefix, pointer):
    """A known non-null caller does not remove the global body's null check."""
    for suffix in ('', '_claimed', '_tagged', '_checked'):
        name = prefix + suffix
        log = logs[name]
        caller, marker, body = log.partition('Validating read_optional()')
        assert marker and "('read_optional') is global and assumed valid" in caller, log[-1000:]
        assert f'R1={pointer}(' in body, body[-800:]
        relaxed = relax and suffix == '_tagged'
        assert ('relies on verifier option B;' in body) == relaxed, body[-800:]
        if relaxed or suffix == '_checked':
            assert "('read_optional') is safe for any args" in body, body[-800:]
        else:
            kind = pointer.removesuffix('task_struct')
            assert f"invalid mem access '{kind}'" in body, body[-800:]


# Each group differs only in its loop declarations. Neither field grant
# supplies a progress guarantee for the polling loop.
LOOPS = {
    'protocol': (0, 1),
    'plain': (0, 0),
    'unknown': (0, 2),
    'mixed': (0, 3),
    'bounded-tagged': (6, 1),
    'bounded': (6, 0),
    'bounded-unknown': (6, 2),
    'bounded-mixed': (6, 3),
}


SCALAR_INPUTS = {'state-u8': (41, '__u8'), 'state-s8': (41, '__s8'),
                 'cpu-u8': (42, '__u8'), 'cpu-int': (42, 'int'), 'cpu-u64': (42, '__u64')}
WINDOW_TARGETS = {'oversized': 'ext4_buffer_uptodate', 'narrow': 'ext4_buffer_uptodate',
                  'user': 'restore_altstack', 'percpu': 'metadata_dst_free_percpu'}
WRITER_TARGETS = {'mutable': 'wake_up_process', 'const': 'task_prio',
                  'different': 'ext4_buffer_uptodate',
                  'scalar': 'sched_clock_cpu', 'absent': 'rdtsc'}


def check_write_grants(tmp_path, image, output, files, includes, run):
    # Same image, same tagged object, with a boot-only grant in a load-only guest.
    controls = build_write_controls(tmp_path, includes, run)
    writes = {name: files[name+'.o'] for name in
              ('b3_wrong_field', 'b3_allowlisted_write', 'b3_plain_write')}
    controls['driver'] = files['driver']
    # Without a boot grant, vary only the component flag on these objects.
    for label, component in [('loop-plain', False), ('loop-component', True)]:
        profiles = load_objects(tmp_path, image, output, controls, LOOPS, label,
                                component=component)
        with gzip.open(output/label/'cmdline.gz', 'rt') as stream:
            assert not any(a.startswith('ebpfos_safe_writes=') for a in stream.read().split())
        for policy, records in profiles.items():
            for name, (row, log) in records.items():
                check_loop(name, policy, row, log, component=component)

    controls.update({name+'.o': path for name, path in writes.items()})
    names = [*writes, 'other-owner', 'walked', 'atomic', *WINDOW_TARGETS,
             *WRITER_TARGETS, *SCALAR_INPUTS, *LOOPS]
    capture = '/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf\n'
    for label, field in [('other-field', 'tgid'), ('operator', 'pid')]:
        # Keep the decisive grant past the old 1024-byte limit without granting other fields.
        prefix = 'task_struct.tgid,' * 61
        grant = f'ebpfos_safe_writes={prefix}task_struct.{field}'
        profiles = load_profiles(tmp_path, image, output, controls, [('', '', names)], label,
                                 trusted_control=False, kernel_args=grant,
                                 setup=capture if field == 'pid' else '')
        check_operator_loads(profiles, granted=field == 'pid')
        with gzip.open(output/label/'cmdline.gz', 'rt') as stream:
            args = stream.read().split()
            assert [arg for arg in args if arg.startswith('ebpfos_safe_writes=')] == [grant]
    btf = tmp_path/'kernel.btf'
    btf.write_bytes(gzip.decompress((output/'operator/kernel.btf.gz').read_bytes()))
    check_pid_stores(btf, writes)


def check_pid_stores(btf, writes):
    """Confirm the fixture's fixed word store still targets the guest's pid field."""
    task, = [t for t in btf_dump(btf) if t['kind'] == 'STRUCT' and t['name'] == 'task_struct']
    pid, = [m for m in task['members'] if m['name'] == 'pid']
    for name, path in writes.items():
        obj = ELF(path, machine=247)
        code, = [s.data for s in obj.sections if s.name == 'kprobe/finish_task_switch']
        stores = [off for op, _, off, _ in struct.iter_unpack('<BBhi', code) if op == 0x63]
        assert len(stores) == 1 and stores[0] * 8 == pid['bits_offset'], (name, stores, pid)


def check_operator_loads(profiles, *, granted):
    # A tgid request for a pid store fails even when the operator grants pid.
    safe_errors = {
        'b3_wrong_field': -13,
        'b3_allowlisted_write': 0 if granted else -13, 'b3_plain_write': -13,
        'atomic': 0 if granted else -13, 'mutable': 0 if granted else -13,
        'const': -13, 'different': -13, 'oversized': -13, 'scalar': -13, 'absent': -13,
        'other-owner': -13, 'walked': -13,
        'state-u8': 0, 'state-s8': -13, 'cpu-u8': -13, 'cpu-int': 0, 'cpu-u64': -13,
        'narrow': 0, 'user': -13, 'percpu': -13,
    }
    for policy, records in profiles.items():
        for name, (row, log) in records.items():
            if name in LOOPS:
                check_loop(name, policy, row, log, component=True)
            else:
                error = safe_errors[name] if policy == 'safe' else 0
                assert (row['loaded'], row['error']) == ('0' if error else '1', str(error)), row

    logs = {name: log for name, (_, log) in profiles['safe'].items()}
    assert 'untrusted_ptr_' in logs['walked']
    assert 'atomic_cmpxchg' in logs['atomic']
    assert 'safe policy: write through a read-only BTF pointer' in logs['const']
    for name, reason in [('different', 'does not match resident record base'),
                         ('oversized', 'exceeds resident record extent'),
                         ('user', 'address space differs from resident pointer'),
                         ('percpu', 'address space differs from resident pointer'),
                         ('scalar', 'requires a resident pointer parameter'),
                         ('absent', 'requires a resident pointer parameter')]:
        log = logs[name]
        assert f'safe policy: arg#0 {reason}' in log and 'processed 0 insns' in log, log[-800:]
    for name, index in [('state-s8', 1), ('cpu-u8', 0), ('cpu-u64', 0)]:
        log = logs[name]
        assert f'arg#{index} does not match resident scalar range' in log and 'processed 0 insns' in log, log[-800:]
    denied = ['b3_wrong_field', 'b3_plain_write', 'other-owner', 'walked']
    if not granted:
        denied.extend(['b3_allowlisted_write', 'atomic', 'mutable'])
    for name in denied:
        log = logs[name]
        assert 'safe policy: write to non-allowlisted' in log, log[-800:]


@pytest.mark.guest
def test_resident_call_contracts(request, tmp_path):
    """Load only. Each entry uses the resident prototype and the same two policies."""
    image, output, run = profile_inputs(request, 'resident-calls')
    driver, _ = build_driver(tmp_path, run)
    files, expected = {'driver': driver}, {}
    codegen = toolchain.path('bpf-codegen')

    def case(name, target, args, expr, reason=None, helper=''):
        # Match the resident result registers. Keep the task word of next_tgid null.
        result = {'sched_clock_cpu': 'unsigned long', 'next_tgid': 'unsigned __int128'}.get(target, 'int')
        if target == 'next_tgid':
            expr = f'(unsigned)({expr})'
        src = tmp_path/f'{name}.c'
        src.write_text(f"""
#define TAG(t) __attribute__((btf_decl_tag(t)))
#define TRUST TAG("arg:trusted")
#define CORE __attribute__((preserve_access_index))
struct thread_info {{ unsigned cpu; }} CORE;
struct sched_entity {{ unsigned on_rq; }} CORE;
struct task_struct {{ int pid; struct thread_info thread_info; struct sched_entity se; }} CORE;
struct tracepoint {{ void *name; struct {{ int enabled; }} key; }} CORE;
struct pair {{ unsigned id; struct task_struct *task; }};
struct wrong {{ struct task_struct *task; unsigned id; }};
struct window {{ volatile unsigned long v[6]; }};
{helper}
__attribute__((section("component/{target}"), used))
{result} {target}({args}) {{ return {expr}; }}
char _license[] __attribute__((section("license"), used)) = "GPL";
""")
        bc, obj = src.with_suffix('.bc'), src.with_suffix('.o')
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks',
             '-emit-llvm', '-c', src, '-o', bc])
        run([codegen, '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', bc, '-o', obj])
        files[obj.name], expected[name] = obj, reason

    case('slot', 'sched_clock_cpu', 'struct window p', '0', 'slot 0 differs from resident frame')
    case('plain', 'sched_clock_cpu', 'int cpu, ...', '0')
    case('tail', 'sched_clock_cpu', 'int cpu, ...', '0', 'incompatible resident variadic inputs',
         'TAG("native:variadic_scalar_tail:u64")')
    window = 'struct window *p TAG("arg:nonnull")'
    case('read', '__dequeue_entity', window, 'p->v[5]')
    case('store', '__dequeue_entity', window, 'p->v[5] = 0', 'cannot write into rdonly_mem')
    output_arg = 'void *sb, unsigned long block, '
    case('word', 'ext4_get_group_no_and_offset', output_arg+'unsigned *p', 'p != 0')
    case('wide', 'ext4_get_group_no_and_offset', output_arg+'unsigned long *p', 'p != 0',
         'exceeds resident pointee extent')
    task = 'struct task_struct *p TRUST'
    lookup = '''
struct rq { int cpu; } CORE;
struct __percpu_layout { struct rq runqueues; } CORE;
extern struct __percpu_layout __percpu_area __attribute__((section(".ksyms")));
static struct __percpu_layout *(*per_cpu_ptr)(void *, unsigned) = (void *)153;
static inline int rq_cpu(unsigned cpu) {
    struct rq *rq = &per_cpu_ptr(&__percpu_area, cpu)->runqueues;
    asm volatile("" : "+r"(rq));
    return rq->cpu;
}
'''
    selected = 'struct rq *rq TRUST TAG("arg:nullable"), '+task+' TAG("arg:nullable")'
    cpu = 'rq_cpu(p->thread_info.cpu)'
    case('selected', 'set_next_task_fair', selected+', _Bool first', cpu, helper=lookup)
    case('other-task', 'enqueue_task_fair', selected+', int flags', 'p ? '+cpu+' : 0', 'ptr_or_null', lookup)
    event = '''
extern struct tracepoint __tracepoint_sched_wake_idle_without_ipi __attribute__((section(".ksyms")));
extern void __do_trace_sched_wake_idle_without_ipi(int) __attribute__((section(".ksyms")));
static inline int report(int cpu) {
    if (*(volatile int *)&__tracepoint_sched_wake_idle_without_ipi.key > 0)
        __do_trace_sched_wake_idle_without_ipi(cpu);
    return 0;
}
'''
    for label, target, value, reason in [
            ('event', 'set_next_task_fair', 'report(p->thread_info.cpu)', None),
            ('wrong-event', 'set_next_task_rt', 'report(p->thread_info.cpu)', 'verified -> unverified'),
            ('raw-event', 'set_next_task_fair', 'report(p->pid)', 'unproven trace CPU'),
            ('plain-event', 'set_next_task_fair', '(__do_trace_sched_wake_idle_without_ipi(0), 0)', 'missing resident trace guard')]:
        case(label, target, 'void *rq, '+task+', _Bool first', value, reason, event)
    resched = '''
struct rq { struct task_struct *curr; int cpu; } CORE;
extern struct tracepoint __tracepoint_sched_set_need_resched_tp __attribute__((section(".ksyms")));
extern void __do_trace_sched_set_need_resched_tp(struct task_struct *, int, int) __attribute__((section(".ksyms")));
static inline int notify(struct task_struct *curr, int cpu, int flag) {
    asm volatile("" : "+r"(flag) : "r"(curr), "r"(cpu) : "r1", "r2", "r3", "memory");
    if (*(volatile int *)&__tracepoint_sched_set_need_resched_tp.key > 0)
        __do_trace_sched_set_need_resched_tp(curr, cpu, flag);
    return 0;
}
'''
    for label, params, reason in [
            ('resched', 'rq->curr, rq->cpu, 4', None),
            ('lazy-resched', 'rq->curr, rq->cpu, 5', None),
            ('other-owner', 'p, rq->cpu, 4', 'unproven trace borrow'),
            ('bad-flag', 'rq->curr, rq->cpu, 31', 'unproven trace flag'),
            ('bad-cpu', 'rq->curr, p->pid, 4', 'unproven trace CPU')]:
        case(label, 'set_next_task_fair', 'struct rq *rq TRUST, '+task+', _Bool first',
             'notify('+params+')', reason, resched)
    case('nested-resched', 'set_next_task_fair', 'struct rq *rq TRUST, '+task+', _Bool first',
         'nested(rq)', helper=resched+'''
__attribute__((noinline)) static int nested(struct rq *rq) {
    return notify(rq->curr, rq->cpu, 4);
}
''')
    case('wrong-key', 'set_next_task_fair', 'struct rq *rq TRUST, '+task+', _Bool first',
         'notify(rq->curr, rq->cpu, 4)', 'missing resident trace guard',
         resched.replace('__tracepoint_sched_set_need_resched_tp', '__tracepoint_sched_wake_idle_without_ipi'))
    pelt = '''
extern struct tracepoint __tracepoint_pelt_se_tp __attribute__((section(".ksyms")));
extern void __do_trace_pelt_se_tp(struct sched_entity *) __attribute__((section(".ksyms")));
__attribute__((noinline)) static int sample(struct sched_entity *se) {
    asm volatile("" :: "r"(se) : "r1", "memory");
    if (*(volatile int *)&__tracepoint_pelt_se_tp.key > 0)
        __do_trace_pelt_se_tp(se);
    return 0;
}
'''
    for label, value, reason in [
            ('pelt', '&p->se', None),
            ('pelt-base', '(struct sched_entity *)p', 'unproven trace member'),
            ('pelt-offset', '(struct sched_entity *)((char *)&p->se + 8)', 'unproven trace member')]:
        case(label, 'set_next_task_fair', 'void *rq, '+task+', _Bool first',
             'sample('+value+')', reason, pelt)
    case('opaque-read', 'update_rq_clock', 'void *p TAG("arg:nonnull")',
         '*(volatile unsigned *)p', 'invalid access to memory, mem_size=0')
    case('opaque', '__traceiter_tcp_send_reset', task, 'p != 0', 'does not match resident record base')
    case('checked', 'bpf_iter_task_new', 'void *it, '+task, 'p ? p->pid : 0')
    case('unchecked', 'bpf_iter_task_new', 'void *it, '+task, 'p->pid', '_or_null')
    case('misplaced', 'next_tgid', 'void *ns, struct wrong v', 'v.task != 0',
         'requires a resident pointer parameter')
    for name, params, values in [('register', '', ''),
                                 ('stack', 'int a,int b,int c,int d,int e,int f,', '1,2,3,4,5,6,')]:
        for label, read, reason in [('guard', 'v.task ? v.task->pid : 0', None),
                                    ('plain', 'v.task->pid', '_or_null'),
                                    ('store', 'v.task ? (v.task->pid = 7) : 0', 'read-only BTF pointer')]:
            case(name+'-'+label, 'next_tgid', 'void *ns, struct pair v', f'get({values}v)', reason,
                 f'__attribute__((noinline)) int get({params}struct pair v) {{ return {read}; }}')
    for name, arg in [('base', task), ('offset', task+' TAG("arg:offset:8")'),
                      ('space', 'struct task_struct __attribute__((btf_type_tag("user"))) *p TRUST')]:
        reason = None if name == 'base' else 'unsatisfied argument contract for get arg#0'
        case(name, 'wake_up_process', task, 'get(p)', reason,
             f'__attribute__((noinline)) int get({arg}) {{ return p != 0; }}')

    profiles = load_profiles(tmp_path, image, output, files, [('', '', list(expected))], 'calls',
                             trusted_control=False)
    for policy, rows in profiles.items():
        for name, (row, log) in rows.items():
            reason = expected[name] if policy == 'safe' else None
            if policy == 'livepatch' and name in ('selected', 'other-task'):
                reason = 'ptr_or_null'
            verdict = ('0', '-13') if reason else ('1', '0')
            assert (row['loaded'], row['error']) == verdict, (name, log[-700:])
            if policy == 'safe' and name.startswith(('register-', 'stack-')):
                assert 'pointer in by-value argument' in log, name
            if reason:
                assert reason in log, (name, log[-700:])


def check_loop(name, policy, row, log, *, component):
    kind, tag = LOOPS[name]
    # A plain livepatch load uses a single loop declaration, regardless of
    # its value. Components also have implicit progress under livepatch.
    progress = kind == 0 and policy == 'livepatch' and (component or tag in (1, 2))
    check_loop_progress(row, log, bounded=kind != 0, progress=progress)


def build_write_controls(tmp_path, includes, run):
    files = {}
    cases = {'other-owner': 20, 'walked': 21, 'atomic': 38, **dict.fromkeys(WINDOW_TARGETS, 40),
             **dict.fromkeys(WRITER_TARGETS, 39), **{n: case for n, (case, _) in SCALAR_INPUTS.items()}}
    for name, case in cases.items():
        flags = ['-DENTRY_TARGET="' + WRITER_TARGETS[name] + '"'] if case == 39 else []
        if case == 40:
            words = 16 if name == 'oversized' else 1
            flags = [f'-DENTRY_TARGET="{WINDOW_TARGETS[name]}"', f'-DWORDS={words}']
        if name in SCALAR_INPUTS:
            flags.append('-DINPUT_TYPE=' + SCALAR_INPUTS[name][1])
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', *includes, *flags, f'-DCASE={case}', '-c',
             ROOT/'runtime/tests/safety_policy_entry.c', '-o', obj])
        files[obj.name] = obj
    for name, (kind, tag) in LOOPS.items():
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, f'-DKIND={kind}',
             f'-DTAG={tag}', '-c', ROOT/'tools/componentizer/tests/protocol_loops/program.c',
             '-o', obj])
        files[obj.name] = obj
    return files


def test_write_control_metadata(tmp_path):
    includes = ['-I'+str(toolchain_path()), '-I'+str(toolchain_path().parent/'uapi'),
                '-I'+str(ROOT/'kernel/tools/lib'),
                '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    files = build_write_controls(tmp_path, includes, lambda argv: subprocess.run(argv, check=True))

    def sections(name):
        return {s.name: s.data for s in ELF(files[name+'.o'], machine=247).sections}

    assert len({sections(name)['component/' + target]
                for name, target in WRITER_TARGETS.items()}) == 1
    tcp = 'component/tcp_set_ca_state'
    assert sections('state-u8')[tcp] == sections('state-s8')[tcp]
    cpu = 'component/sched_clock_cpu'
    assert sections('cpu-u8')[cpu] == sections('cpu-int')[cpu] == sections('cpu-u64')[cpu]
    assert len({sections(name)['component/' + target]
                for name, target in WINDOW_TARGETS.items()}) == 1
    owner, walked = sections('other-owner'), sections('walked')
    assert walked['kprobe/finish_task_switch'] and b'real_parent\0' in walked['.BTF']
    assert b'component.write/init_task/pid\0' in walked['.BTF']
    assert owner['.text'] and owner['kprobe/finish_task_switch']
    assert b'component.write/init_task/pid\0' in owner['.BTF']
    assert b'caller-validated\0' in owner['.BTF']
    bare = {0: sections('plain')['socket'], 6: sections('bounded')['socket']}
    for code in bare.values():
        # A fully unrolled poll would no longer test the verifier's loop proof.
        assert any(op & 7 in (5, 6) and off < 0
                   for op, _, off, _ in struct.iter_unpack('<BBhi', code))
    for name, (kind, tag) in LOOPS.items():
        obj = sections(name)
        expected = [('entry', value) for bit, value in [(1, 'loop:kernel_protocol'), (2, 'loop:unknown')]
                    if tag & bit]
        assert loop_declarations(files[name+'.o']) == expected, name
        assert obj['socket'] == bare[kind], name


CASES = {
    # name: (case, expected_loaded_safe, expected_loaded_livepatch)
    'b1_sleepable_plain': (0, '0', '1'),
    'b1_sleepable_sleep': (1, '1', '1'),
    'b2_pair': (2, '1', '1'),
    'b2_double_acquire': (3, '0', '1'),
    'b2_unmatched_release': (4, '0', '1'),
    'b2_call_under_lock': (6, '0', '1'),
    'b3_plain_write': (7, '0', '1'),
    'b3_allowlisted_write': (8, '0', '1'),
    'b3_livepatch_write': (9, '0', '1'),
    'unaudited': (50, '0', '1'),
    'tail': (51, '0', '1'),
    'indirect': (52, '0', '1'),
    'indirect_provider': (53, '1', '1'),
    'indirect_wrong_hook': (54, '0', '1'),
    'indirect_sleep': (55, '0', '1'),
    'indirect_pair': (56, '1', '1'),
}


@pytest.mark.guest
def test_safe_component_boundary(request, tmp_path):
    output = request.config.getoption('--guest-results')/'safe-boundary'
    output.mkdir(parents=True, exist_ok=True)
    driver = boundary_driver(tmp_path)
    files = component_files(tmp_path)
    files['boundary'] = driver
    entries = ['__x64_sys_getpgid', '__x64_sys_getsid']
    cli_cases = ('nested', 'external', 'unlock', 'field', 'unaudited', 'registered')
    generated_headers = toolchain_path()
    for variant in ('helper', 'cross_entry', *cli_cases):
        obj = tmp_path/(variant+'.o')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-D'+variant.upper(),
                        '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                        '-I'+str(generated_headers), '-I/usr/include/x86_64-linux-gnu', '-c',
                        ROOT/'runtime/tests/component_cgroup_versions.bpf.c', '-o', obj], check=True)
        files[obj.name] = obj
        if variant in cli_cases:
            members = entries if variant == 'nested' else entries + ['nested']
            # Listing an extern in the catalog supplies no verified body.
            if variant == 'unaudited':
                members.append('get_random_u32')
            catalog = tmp_path/(variant+'.json')
            catalog.write_text(json.dumps(dict(id='boundary', members=members, entry_points=entries)))
            files[variant+'/component.json'] = catalog
    launch = 'set -e\n/boundary --native > /output/native-policy 2> /output/native-policy.err\n'
    launch += '/bin/busybox mount -t bpf bpf /sys/fs/bpf\n'
    launch += '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup\n'
    for name, args, variant in [('missing', 'safe 2', 'nested'), ('native', 'livepatch 3', 'unaudited'),
                                ('compat', 'livepatch 2', 'nested'), ('closed', 'safe 3', 'nested'),
                                ('helper', 'safe 3', 'helper'), ('helper_missing', 'safe 2', 'helper'),
                                ('listed', 'safe 4', 'cross_entry'),
                                ('listed_compat', 'livepatch 4', 'cross_entry'),
                                ('mixed', 'safe 4', 'cross_entry'),
                                ('callback_missing', 'safe 3', 'cross_entry'),
                                ('both', 'safe 3', 'cross_entry')]:
        trusted = ' __x64_sys_getsid' if name in ('mixed', 'both') else ''
        launch += f'/boundary {args} /output/{name}-logs /{variant}.o{trusted} > /output/{name} 2> /output/{name}.err\n'
    launch += """ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }
ids() { /usr/bin/python3.12 -c 'import os; print(os.getpgid(0), os.getsid(0))'; }
empty() {
    ebpfos list > /output/$1-list
    set -- /sys/fs/bpf/ebpfos/*
    test ! -e "$1"
}
observe() {
    ebpfos list > /output/$1-list
    if [ "$#" -eq 2 ]; then
        /boundary --published "$2" /sys/fs/bpf/ebpfos/* > /output/$1-programs
    else
        ids > /output/$1-ids
    fi
    ebpfos rollback > /output/$1-rollback
    empty "$1-restored"
    ids > /output/$1-restored
}
ids > /output/before
"""
    for case in cli_cases:
        launch += f"""/bin/busybox mv /{case}.o /{case}/version.o
rc=0
ebpfos publish /{case} --library /libcomponent.so --safe --scope pid --pid $$ > /output/{case} 2> /output/{case}.err || rc=$?
echo "$rc" > /output/{case}.rc
/bin/busybox mv /{case}/verifier /output/{case}-logs
"""
        if case == 'nested':
            launch += """empty refused
ids > /output/refused-ids
ebpfos publish /nested --library /libcomponent.so --livepatch --scope pid --pid $$ > /output/retry 2> /output/retry.err
observe retry
"""
    launch += """observe registered
ebpfos publish /nested --library /libcomponent.so --livepatch --scope global > /output/global-retry
observe global-retry livepatch
ebpfos publish /registered --library /libcomponent.so --safe --scope global > /output/global-registered
observe global-registered safe
"""
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image').resolve(),
          files, launch, 'calls', timeout_seconds=240,
          retire_staging=True)

    def read(name):
        return gzip.decompress((output/'calls'/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    assert read('native-policy') == 'livepatch=native safe=-22\n', read('native-policy.err')
    for name in ('missing', 'helper_missing'):
        missing = read(name)
        assert 'load=-13' in missing and 'published=' not in missing, (missing, read(name+'.err'))
        assert missing.count('verified ->') == 2, missing
        for caller in ('__x64_sys_getpgid', '__x64_sys_getsid'):
            assert f'verified -> unlisted: {caller} -> nested' in missing, missing
    # The CLI must retain both diagnostics from the loader, including the PCs.
    assert read('nested.rc').strip() == '1' and not read('nested'), read('nested.err')
    edges = [line for line in read('missing').splitlines() if 'verified ->' in line]
    assert read('nested.err').count('verified ->') == len(edges)
    assert all(edge in read('nested.err') for edge in edges), read('nested.err')
    assert json.loads(read('refused-list')) == []
    assert read('refused-ids') == read('before')

    def check_publication(name, policy, scope):
        receipt = json.loads(read(name))
        listed, = json.loads(read(name+'-list'))
        kernel = listed.pop('kernel')
        assert listed == receipt
        assert receipt['policy'] == policy and receipt['tier'] == 'verified'
        assert receipt['entry_tiers'] == dict.fromkeys(entries, 'verified')
        assert receipt['scope'] == scope
        assert receipt['id'] == json.loads(read(name+'-rollback'))['rolled_back']
        assert json.loads(read(name+'-restored-list')) == []
        assert read(name+'-restored') == read('before')
        assert not kernel['detached']
        if scope == 'pid':
            assert read(name+'-ids').split() == ['63001', '63002']
            assert read(name+'-ids') != read('before')
            # A process link reports the selector, not the two selected programs.
            assert kernel['type'] == 'kernel_rule' and kernel['versions'] == 1
            assert kernel['program_id'] > 0
            return
        programs = [line.split() for line in read(name+'-programs').splitlines()]
        assert sorted(row[0] for row in programs) == sorted(entries)
        assert kernel['count'] == 2
        assert sorted((m['target_btf_id'], m['program_id']) for m in kernel['members']) == sorted(
            (int(target), int(program)) for _, target, program in programs)

    check_publication('retry', 'livepatch', 'pid')
    for case, message in [('external', 'sleepable global function __x64_sys_getpgid() called in non-sleepable prog'),
                          ('unlock', 'without a matching acquire'),
                          ('field', 'write to non-allowlisted'),
                          ('unaudited', 'verified -> unverified: get_random_u32')]:
        assert read(case+'.rc').strip() == '1' and not read(case), read(case+'.err')
        # One attempt per case, with or without a publication subdirectory.
        entry, = (output/'calls'/(case+'-logs')).rglob('0.gz')
        log = gzip.decompress(entry.read_bytes()).decode()
        assert log.count(message) == (2 if case == 'unaudited' else 1), (log, read(case+'.err'))
    assert read('registered.rc').strip() == '0', read('registered.err')
    check_publication('registered', 'safe', 'pid')
    check_publication('global-retry', 'livepatch', 'global')
    check_publication('global-registered', 'safe', 'global')
    for name in ('mixed', 'callback_missing', 'both'):
        report = read(name)
        assert 'load=-13' in report and 'published=' not in report, (report, read(name+'.err'))
        trusted = name != 'callback_missing'
        assert report.splitlines().count('safe: trusted entry __x64_sys_getsid') == int(trusted), report
        edges = [line for line in report.splitlines() if 'verified ->' in line]
        assert all(line.startswith('safe: __x64_sys_getpgid[') for line in edges), report
        # Preserve both call sites in nested, even with the same caller and callee.
        assert len({line.split(']')[0] for line in edges}) == len(edges), report
        expected = ['trusted: nested -> __x64_sys_getsid'] * 2 + ['trusted: check_sid -> __x64_sys_getsid'] if trusted else []
        if name != 'mixed':
            expected.append('unlisted: nested -> check_sid')
        assert sorted(line.split('verified -> ')[1].split(' (')[0] for line in edges) == sorted(expected), report
    for name in ('compat', 'closed', 'helper', 'listed', 'listed_compat', 'native'):
        assert read(name).splitlines() == [
            'load=0',
            'array refused, scoped pair attached then detached on removal',
            'loaded published=63001,63002 restored=1,1',
            'reopened published=63001,63002 restored=1,1',
            'result=0',
        ], (name, read(name), read(name+'.err'))


@pytest.mark.guest
def test_safety_policy_profiles(request, tmp_path):
    """Load each fixture under both profiles and compare the verdicts.

    The safe profile must reject B1 (sleepable call outside a sleepable
    program), every B2 imbalance and the non-allowlisted B3 write, while
    the paired controls load. This guest has no boot write grants.
    The livepatch profile keeps every existing verdict unchanged.
    """
    image, output, run = profile_inputs(request, 'safety-policy')
    inputs = CASES | {'b3_wrong_field': REGRESSIONS['b3_wrong_field']}
    files, includes = build_fixtures(tmp_path, run, inputs)
    safe_verdicts = run_profiles(tmp_path, image, output, files, CASES)['safe']
    # Separate boots vary the granted field for the same tagged object.
    check_write_grants(tmp_path, image, output, files, includes, run)
    names = list(CASES)
    checks = {
        'b1_sleepable_plain': 'safe policy: sleepable native call',
        'b2_double_acquire': 'not allowed while holding a lock',
        'b2_unmatched_release': 'without a matching acquire of the same lock',
        'b2_call_under_lock': 'not allowed while holding a lock',
        'b3_allowlisted_write': 'safe policy: write to non-allowlisted',
        'b3_livepatch_write': 'safe policy: write to non-allowlisted',
        'b3_plain_write': 'safe policy: write to non-allowlisted',
        'unaudited': 'verified -> unverified: get_random_u32',
        'tail': 'verified -> unverified: <tail call>',
        'indirect': 'verified -> unverified: <indirect> get_random_u32',
        'indirect_wrong_hook': 'verified -> unverified: <indirect> copy_from_kernel_nofault',
        'indirect_sleep': 'safe policy: sleepable native call schedule_timeout',
    }
    for name, needle in checks.items():
        assert needle in safe_verdicts[name], (name, safe_verdicts[name][-800:])
    (output/'rejection-messages.json').write_text(
        json.dumps({name: safe_verdicts[name][-2000:] for name in names}, indent=2)+'\n')
    print(json.dumps(dict(policy_profiles=2, cases=len(CASES), rejections=len(checks))))
