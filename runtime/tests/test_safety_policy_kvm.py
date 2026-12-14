"""Safe-policy admission profiles: B1/B2/B3 static checks on a real guest."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import ROOT, libbpf
from runtime.link.component_version import build_library
from runtime.tests.test_safety_policy import boundary_driver
from tools.eval.workloads.applications import python_runtime_files, runtime_dependencies
from tools.kvm_guest import guest
from tools.common import run_logged

CASES = {
    # name: (case, expected_loaded_safe, expected_loaded_livepatch)
    'b1_sleepable_plain': (0, '0', '1'),
    'b1_sleepable_sleep': (1, '1', '1'),
    'b2_pair': (2, '1', '1'),
    'b2_double_acquire': (3, '0', '1'),
    'b2_unmatched_release': (4, '0', '1'),
    'b2_leaked_lock': (5, '0', '1'),
    'b2_call_under_lock': (6, '0', '1'),
    'b3_plain_write': (7, '0', '1'),
    'b3_allowlisted_write': (8, '1', '1'),
    'b3_livepatch_write': (9, '0', '1'),
    'unaudited': (50, '0', '1'),
    'tail': (51, '0', '1'),
}


@pytest.mark.guest
def test_safe_component_boundary(request, tmp_path):
    output = request.config.getoption('--guest-results')/'safe-boundary'
    output.mkdir(parents=True, exist_ok=True)
    driver = boundary_driver(tmp_path)
    files = {'libcomponent.so': build_library(tmp_path/'library')}
    files.update(runtime_dependencies(files, ()))
    files.update(python_runtime_files())
    files['boundary'] = driver
    for path in ('runtime/cli.py', 'runtime/link/component_version.py',
                 'tools/toolchain/__init__.py', 'tools/common.py'):
        files[path] = ROOT/path
    entries = ['__x64_sys_getpgid', '__x64_sys_getsid']
    catalog = tmp_path/'component.json'
    catalog.write_text(json.dumps(dict(id='boundary', members=entries+['nested'], entry_points=entries)))
    cli_cases = ('external', 'unlock', 'field', 'unaudited', 'registered')
    for variant in ('nested', 'helper', 'cross_entry', *cli_cases):
        obj = tmp_path/(variant+'.o')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-D'+variant.upper(),
                        '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                        '-I/usr/include/x86_64-linux-gnu', '-c',
                        ROOT/'runtime/tests/component_cgroup_versions.bpf.c', '-o', obj], check=True)
        files[obj.name] = obj
        if variant in cli_cases:
            files[variant+'/component.json'] = catalog
    launch = 'set -e\n'
    for name, args, variant in [('missing', 'safe 2', 'nested'), ('native', 'livepatch 3', 'unaudited'),
                                ('compat', 'livepatch 2', 'nested'), ('closed', 'safe 3', 'nested'),
                                ('helper', 'safe 3', 'helper'), ('helper_missing', 'safe 2', 'helper'),
                                ('listed', 'safe 4', 'cross_entry'), ('mixed', 'safe 4', 'cross_entry'),
                                ('callback_missing', 'safe 3', 'cross_entry'),
                                ('both', 'safe 3', 'cross_entry')]:
        trusted = ' __x64_sys_getsid' if name in ('mixed', 'both') else ''
        launch += f'/boundary {args} /output/{name}-logs /{variant}.o{trusted} > /output/{name} 2> /output/{name}.err\n'
    launch += """/bin/busybox mount -t bpf bpf /sys/fs/bpf
ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }
"""
    for case in cli_cases:
        launch += f"""/bin/busybox mv /{case}.o /{case}/version.o
rc=0
ebpfos publish /{case} --library /libcomponent.so --policy safe --scope pid --pid $$ > /output/{case} 2> /output/{case}.err || rc=$?
echo "$rc" > /output/{case}.rc
/bin/busybox mv /{case}/verifier /output/{case}-logs
"""
    launch += 'ebpfos rollback > /output/rollback 2> /output/rollback.err\n'
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image').resolve(),
          files, launch, 'calls', timeout_seconds=240,
          retire_staging=True)

    def read(name):
        return gzip.decompress((output/'calls'/(name+'.gz')).read_bytes()).decode()

    for name in ('missing', 'helper_missing'):
        missing = read(name)
        assert 'load=-13' in missing and 'published=' not in missing, (missing, read(name+'.err'))
        assert missing.count('verified ->') == 2, missing
        for caller in ('__x64_sys_getpgid', '__x64_sys_getsid'):
            assert f'verified -> unlisted: {caller} -> nested' in missing, missing
    for case, message in [('external', 'sleepable native call schedule_timeout'),
                          ('unlock', 'without a matching acquire'),
                          ('field', 'write to non-allowlisted'),
                          ('unaudited', 'verified -> unverified: get_random_u32')]:
        assert read(case+'.rc').strip() == '1' and not read(case), read(case+'.err')
        log = read(case+'-logs/0')
        assert log.count(message) == (2 if case == 'unaudited' else 1), (log, read(case+'.err'))
    assert read('registered.rc').strip() == '0', read('registered.err')
    assert json.loads(read('registered'))['id'] == json.loads(read('rollback'))['rolled_back']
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
    for name in ('compat', 'closed', 'helper', 'listed', 'native'):
        assert read(name) == 'load=0\npublished=63001 restored=1\nresult=0\n', (read(name), read(name+'.err'))


@pytest.mark.guest
def test_safety_policy_profiles(request, tmp_path):
    """Load each fixture under both profiles and compare the verdicts.

    The safe profile must reject B1 (sleepable call outside a sleepable
    program), every B2 imbalance and the non-allowlisted B3 write, while
    the paired and allowlisted controls load. The livepatch profile keeps
    every existing verdict unchanged.
    """
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output = output/'safety-policy'
    output.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv):
        result = run_logged(argv, check=False, newline='\n', commands=commands,
                            record=output/'commands.json', record_output=True, text=True)
        assert result.returncode == 0, commands[-1]

    library = libbpf()
    includes = ['-I'+str(library.parent.parent/'uapi'),
                '-I'+str(ROOT/'kernel/tools/lib'),
                '-I'+str(ROOT/'kernel/tools/include/uapi'),
                '-I'+str(ROOT/'kernel/include/uapi'),
                '-I/usr/include/x86_64-linux-gnu']
    driver = tmp_path/'driver'
    run(['cc', '-O2', '-static', *includes, ROOT/'runtime/tests/native_call_check.c',
         library, '-lelf', '-lz', '-lzstd', '-o', driver])
    files = {'driver': driver}
    for name, (case, _, _) in CASES.items():
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks',
             *includes, f'-DCASE={case}', '-c', ROOT/'runtime/tests/safety_policy_entry.c',
             '-o', obj])
        files[obj.name] = obj

    names = list(CASES)
    # The sleepable driver run carries the cases that may sleep
    # (B1's sleepable control and every B2 lock case); the plain run
    # carries the non-sleepable ones. console_lock is a mutex, so B1
    # admits it only with BPF_F_SLEEPABLE set.
    sleepables = [name for name, (case, _, _) in CASES.items()
                  if 1 <= case <= 6]
    plains = [name for name in names if name not in sleepables]
    order = {name: index for index, name in enumerate(names)}
    launch = 'set -e\n'
    for policy, flag in (('safe', '--safe'), ('livepatch', '')):
        for group, extra, group_names in (
                ('plain', '', plains), ('sleep', ' --sleepable', sleepables)):
            arguments = ' '.join('/'+name+'.o' for name in group_names)
            launch += (f'/driver {flag}{extra} {arguments} > /output/{policy}-{group}.csv'
                       f' 2> /output/{policy}-{group}.log\n'
                       f'echo $? > /output/{policy}-{group}.rc\n')
            for name in group_names:
                launch += (f'mv /output/control-{group_names.index(name)}.verifier'
                           f' /output/{policy}-{order[name]}.verifier\n')
    # The safe profile plus the trusted tier is refused before the verifier runs.
    launch += ('/driver --safe --trusted /b2_pair.o > /output/safe-trusted.csv'
               ' 2> /output/safe-trusted.log\n'
               'echo $? > /output/safe-trusted.rc\n')
    guest(tmp_path/'guest', output, Path(image).resolve(), files, launch, 'profiles',
          memory_mib=2048, timeout_seconds=240, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'profiles'/(name+'.gz')).read_bytes()).decode()

    def rows(name):
        return list(csv.DictReader(io.StringIO(read(name))))

    for policy in ('safe', 'livepatch'):
        for group in ('plain', 'sleep'):
            assert read(f'{policy}-{group}.rc').strip() == '0', read(f'{policy}-{group}.log')
        table = {row['object'].split('/')[-1][:-2]: row
                 for group in ('plain', 'sleep')
                 for row in rows(f'{policy}-{group}.csv')}
        assert len(table) == len(CASES), table
        results = {}
        for name, (case, safe, livepatch) in CASES.items():
            expected = safe if policy == 'safe' else livepatch
            assert table[name]['loaded'] == expected, (policy, name, table[name])
            results[name] = expected
        (output/f'{policy}-results.json').write_text(json.dumps(results, indent=2)+'\n')
    # A trusted-tier loan and the safe admission contradict each other.
    trusted_rows = rows('safe-trusted.csv')
    assert len(trusted_rows) == 1 and trusted_rows[0]['loaded'] == '0', trusted_rows
    assert trusted_rows[0]['error'] != '0', trusted_rows
    # The rejection messages name the rule that fired.
    safe_verdicts = {name: read(f'safe-{index}.verifier')
                     for index, name in enumerate(names)}
    checks = {
        'b1_sleepable_plain': 'safe policy: sleepable native call',
        'b2_double_acquire': 'not allowed while holding a lock',
        'b2_unmatched_release': 'without a matching acquire of the same lock',
        'b2_leaked_lock': 'spin_lock-ed region',
        'b2_call_under_lock': 'not allowed while holding a lock',
        'b3_plain_write': 'safe policy: write to non-allowlisted',
        'unaudited': 'verified -> unverified: get_random_u32',
        'tail': 'verified -> unverified: <tail call>',
    }
    for name, needle in checks.items():
        assert needle in safe_verdicts[name], (name, safe_verdicts[name][-800:])
    (output/'rejection-messages.json').write_text(
        json.dumps({name: safe_verdicts[name][-2000:] for name in names}, indent=2)+'\n')
    print(json.dumps(dict(policy_profiles=2, cases=len(CASES), rejections=len(checks))))
