"""Safe-policy admission profiles: B1/B2/B3 static checks on a real guest."""
import csv
import gzip
import io
import json
from pathlib import Path
import struct
import subprocess

import pytest

from runtime.tests.fixtures.safety_policy import (
    build_fixtures, check_loop_progress, component_files, load_objects, loop_declarations,
    profile_inputs, run_profiles,
)
from tests.toolchain import ROOT
from runtime.tests.test_safety_policy import boundary_driver, toolchain_path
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
    names = [*writes, 'other-owner', 'walked', *LOOPS]
    objects = ' '.join(f'/{name}.o' for name in names)
    launch = 'set -e\n'
    for policy, flag in [('safe', '--safe'), ('livepatch', '')]:
        launch += f'/driver {flag} {objects} > /output/{policy}.csv 2> /output/{policy}.log\n'
        for index, name in enumerate(names):
            launch += f'mv /output/control-{index}.verifier /output/{policy}-{name}.verifier\n'
    # Both boots use one image. Capture its field layout once.
    capture = '/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf\n'
    for label, field in [('other-field', 'tgid'), ('operator', 'pid')]:
        grant = f'ebpfos_safe_writes=task_struct.{field}'
        guest(tmp_path/'guest', output, Path(image).resolve(), controls,
              launch + (capture if field == 'pid' else ''), label,
              kernel_args=grant, timeout_seconds=120, retire_staging=True)
        with gzip.open(output/label/'cmdline.gz', 'rt') as stream:
            args = stream.read().split()
            assert [arg for arg in args if arg.startswith('ebpfos_safe_writes=')] == [grant]
    btf = tmp_path/'kernel.btf'
    btf.write_bytes(gzip.decompress((output/'operator/kernel.btf.gz').read_bytes()))
    check_pid_stores(btf, writes)
    check_operator_loads(output/'operator', names, granted=True)
    check_operator_loads(output/'other-field', names, granted=False)


def check_pid_stores(btf, writes):
    """Confirm the fixture's fixed word store still targets the guest's pid field."""
    task, = [t for t in btf_dump(btf) if t['kind'] == 'STRUCT' and t['name'] == 'task_struct']
    pid, = [m for m in task['members'] if m['name'] == 'pid']
    for name, path in writes.items():
        obj = ELF(path, machine=247)
        code, = [s.data for s in obj.sections if s.name == 'kprobe/finish_task_switch']
        stores = [off for op, _, off, _ in struct.iter_unpack('<BBhi', code) if op == 0x63]
        assert len(stores) == 1 and stores[0] * 8 == pid['bits_offset'], (name, stores, pid)


def check_operator_loads(directory, names, *, granted):
    def read(name):
        return gzip.decompress((directory/(name+'.gz')).read_bytes()).decode()

    def check_rows(policy):
        rows = list(csv.DictReader(io.StringIO(read(policy+'.csv'))))
        assert [r['object'] for r in rows] == [f'/{name}.o' for name in names]
        assert all(r['runs'] == '0' for r in rows)
        for name, row in zip(names, rows, strict=True):
            if name in LOOPS:
                check_loop(name, policy, row, read(f'{policy}-{name}.verifier'), component=True)
            else:
                error = safe_errors[name] if policy == 'safe' else 0
                assert (row['loaded'], row['error']) == ('0' if error else '1', str(error)), row

    assert read('launch.rc').strip() == '0', read('safe.log')
    # A tgid request for a pid store fails even when the operator grants pid.
    safe_errors = {
        'b3_wrong_field': -13,
        'b3_allowlisted_write': 0 if granted else -13, 'b3_plain_write': -13,
        'other-owner': -13, 'walked': -13,
    }
    check_rows('safe')
    check_rows('livepatch')
    assert 'untrusted_ptr_' in read('safe-walked.verifier')
    denied = ['b3_wrong_field', 'b3_plain_write', 'other-owner', 'walked']
    if not granted:
        denied.append('b3_allowlisted_write')
    for name in denied:
        log = read(f'safe-{name}.verifier')
        assert 'safe policy: write to non-allowlisted' in log, log[-800:]


def check_loop(name, policy, row, log, *, component):
    kind, tag = LOOPS[name]
    # A plain livepatch load uses a single loop declaration, regardless of
    # its value. Components also have implicit progress under livepatch.
    progress = kind == 0 and policy == 'livepatch' and (component or tag in (1, 2))
    check_loop_progress(row, log, bounded=kind != 0, progress=progress)


def build_write_controls(tmp_path, includes, run):
    files = {}
    for name, case in [('other-owner', 20), ('walked', 21)]:
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, f'-DCASE={case}', '-c',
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
    from runtime.tests.test_safety_policy import toolchain_path

    includes = ['-I'+str(toolchain_path()), '-I'+str(toolchain_path().parent/'uapi'),
                '-I'+str(ROOT/'kernel/tools/lib'),
                '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    files = build_write_controls(tmp_path, includes, lambda argv: subprocess.run(argv, check=True))

    def sections(name):
        return {s.name: s.data for s in ELF(files[name+'.o'], machine=247).sections}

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


@pytest.mark.guest
def test_component_field_requests(request, tmp_path):
    """Each entry keeps its own subprogram and field after final relocation."""
    out = request.config.getoption('--guest-results') / 'component-field-requests'
    out.mkdir(parents=True, exist_ok=True)
    files = component_files(tmp_path)
    entries = ['__x64_sys_getpgid', '__x64_sys_getsid']
    manifest = tmp_path / 'component.json'
    manifest.write_text(json.dumps(dict(id='writers', members=entries+['nested', 'second_writer'], entry_points=entries)))
    for variant, flags in [('plain', []), ('tagged', ['-DTAGGED_WRITER'])]:
        obj = tmp_path / (variant + '.o')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-DFIELD_PAIR', *flags,
                        '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                        '-I'+str(toolchain_path()), '-I/usr/include/x86_64-linux-gnu', '-c',
                        ROOT/'runtime/tests/component_cgroup_versions.bpf.c', '-o', obj], check=True)
        files.update({variant+'/component.json': manifest, variant+'/version.o': obj})
    # Resolve the field offsets against the running image. Both entries reach
    # nested at different function indices. Only the second has another writer.
    launch = r"""set -eu
export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1
b=/bin/busybox
$b mount -t bpf bpf /sys/fs/bpf
/usr/bin/python3.12 - <<'END'
import ctypes as c
import struct
lib = c.CDLL('/libcomponent.so')
def api(name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn
p, u, t = c.c_void_p, c.c_uint, c.c_char_p
btf = api('btf__load_vmlinux_btf', p)()
assert btf
tid = api('btf__find_by_name_kind', c.c_int, p, t, u)(btf, b'task_struct', 4)
assert tid > 0
base = api('btf__type_by_id', p, p, u)(btf, tid)
name = api('btf__name_by_offset', t, p, u)
count = struct.unpack('III', c.string_at(base, 12))[1] & 65535
members = struct.iter_unpack('III', c.string_at(base+12, count*12))
offsets = {name(btf, key): off for key, _, off in members}
pid, tgid = offsets[b'pid'], offsets[b'tgid']
assert all(bits < 1 << 24 and bits % 8 == 0 for bits in (pid, tgid))
shared = ('nested', pid)
second = ('second_writer', tgid)
peer = ('second_writer', pid)
for case, rows in [('caller', [('__x64_sys_getpgid', pid), second, peer]),
                   ('partial', [shared]), ('shared', [shared, second]),
                   ('both', [shared, second, peer]), ('tagged', [second, shared]),
                   ('tagged_peer', [second]), ('tagged_partial', [shared])]:
    with open('/output/'+case+'.tsv', 'w') as f:
        print('function\tbtf_id\toffset\tsize', file=f)
        for owner, offset in rows:
            print(owner, tid, offset//8, 4, sep='\t', file=f)
END
ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }
$b sleep 300 &
target=$!
echo "$target" > /output/target
for writer in caller partial shared both tagged tagged_peer tagged_partial; do
    prefix=/output/$writer
    case "$writer" in tagged*) root=/tagged ;; *) root=/plain ;; esac
    rc=0
    ebpfos publish "$root" --library /libcomponent.so --safe --scope pid --pid "$target" \
        --field-requests "$prefix.tsv" > "$prefix.out" 2> "$prefix.err" || rc=$?
    echo "$rc" > "$prefix.rc"
    if [ "$rc" = 0 ]; then
        ebpfos list > "$prefix.active"
        ebpfos rollback > "$prefix.rollback"
    fi
    $b mv "$root/verifier" "$prefix.logs"
    ebpfos list > "$prefix.list"
done
kill "$target"
"""
    for phase, grant in [('default', ''), ('first', 'ebpfos_safe_writes=task_struct.pid'),
                         ('allowed', 'ebpfos_safe_writes=task_struct.pid,task_struct.tgid')]:
        guest(tmp_path / phase, out, request.config.getoption('--kernel-image').resolve(),
              files, launch, phase, kernel_args=grant, retire_staging=True)
        def read(path):
            with gzip.open(out / phase / (path + '.gz'), 'rt') as f:
                return f.read()
        assert int(read('launch.rc')) == 0
        grants = [v for v in read('cmdline').split() if v.startswith('ebpfos_safe_writes=')]
        assert grants == ([grant] if grant else [])
        rows = read('both.tsv').splitlines()
        pid, tgid = (int(row.split()[2]) for row in rows[1:3])
        for writer in ('caller', 'partial', 'shared', 'both', 'tagged', 'tagged_peer', 'tagged_partial'):
            assert json.loads(read(writer+'.list')) == []
            if phase == 'allowed' and writer in ('both', 'tagged'):
                assert int(read(writer+'.rc')) == 0, read(writer+'.err')
                result = json.loads(read(writer+'.out'))
                assert result['policy'] == 'safe' and result['scope'] == 'pid'
                assert result['entry_tiers'] == dict.fromkeys(entries, 'verified')
                active, = json.loads(read(writer+'.active'))
                assert active['id'] == json.loads(read(writer+'.rollback'))['rolled_back'] == result['id']
                assert active['pid'] == result['pid'] == int(read('target'))
                assert active['entry_tiers'] == result['entry_tiers']
                rule = active['kernel']
                assert rule['type'] == 'kernel_rule' and rule['versions'] == 1
                assert rule['program_id'] > 0 and not rule['detached']
            else:
                assert int(read(writer+'.rc')) == 1
                if phase == 'default' or writer in ('caller', 'tagged_peer'):
                    index, offset = 0, pid
                elif phase == 'first' or writer in ('partial', 'tagged_partial'):
                    index, offset = 1, tgid
                else:
                    index, offset = 1, pid
                log, = (out / phase / (writer+'.logs')).glob(f'*/{index}.gz')
                reason = f'write to non-allowlisted shared field off={offset} size=4'
                assert reason in gzip.open(log, 'rt').read(), read(writer+'.err')
