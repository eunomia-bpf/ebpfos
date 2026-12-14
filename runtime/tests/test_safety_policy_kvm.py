"""Safe-policy admission profiles: B1/B2/B3 static checks on a real guest."""
import csv
import errno
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest

from runtime.tests.fixtures.asmjit import make_records
from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


def build_fixtures(tmp_path, run, cases):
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
    for name, (case, _, _) in cases.items():
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks',
             *includes, f'-DCASE={case}', '-c', ROOT/'runtime/tests/safety_policy_entry.c',
             '-o', obj])
        files[obj.name] = obj

        if name == 'native_record':
            # Same instructions as the admitted pair, plus an unreferenced
            # record from the existing native-sequence fixture.
            make_records(tmp_path)
            run(['llvm-objcopy-18', '--add-section', f'.bpf.native={tmp_path}/2.records', obj])
    return files, includes


def profile_inputs(request, directory):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output = output/directory
    output.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv):
        result = run_logged(argv, check=False, newline='\n', commands=commands,
                            record=output/'commands.json', record_output=True, text=True)
        assert result.returncode == 0, commands[-1]

    return image, output, run


def run_profiles(tmp_path, image, output, files, cases):
    names = list(cases)
    # The lock and RCU fixtures use sleepable syscall entries.
    sleepables = [name for name, (case, _, _) in cases.items()
                  if 1 <= case <= 6 or 12 <= case <= 17]
    plains = [name for name in names if name not in sleepables]
    launch = 'set -e\n'
    for policy, flag in (('safe', '--safe'), ('livepatch', '')):
        for group, extra, group_names in (
                ('plain', '', plains), ('sleep', ' --sleepable', sleepables)):
            arguments = ' '.join('/'+name+'.o' for name in group_names)
            launch += (f'/driver {flag}{extra} {arguments} > /output/{policy}-{group}.csv'
                       f' 2> /output/{policy}-{group}.log\n'
                       f'echo $? > /output/{policy}-{group}.rc\n')
            for index, name in enumerate(group_names):
                launch += (f'mv /output/control-{index}.verifier'
                           f' /output/{policy}-{name}.verifier\n')
    if 'b2_pair' in cases:
        # The control and the trusted request differ only in tier.
        launch += ('/driver --safe --sleepable --trusted /b2_pair.o > /output/safe-trusted.csv'
                   ' 2> /output/safe-trusted.log\n'
                   'echo $? > /output/safe-trusted.rc\n')
    guest(tmp_path/'guest', output, Path(image).resolve(), files, launch, 'profiles',
          memory_mib=2048, timeout_seconds=240, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'profiles'/(name+'.gz')).read_bytes()).decode()

    def rows(label, expected):
        assert read(label+'.rc').strip() == '0', read(label+'.log')
        data = list(csv.DictReader(io.StringIO(read(label+'.csv'))))
        assert [r['object'] for r in data] == [f'/{n}.o' for n in expected], data
        assert all(r['runs'] == '0' for r in data), data
        return data

    for policy in ('safe', 'livepatch'):
        results = {}
        for group, members in (('plain', plains), ('sleep', sleepables)):
            data = rows(f'{policy}-{group}', members)
            for name, row in zip(members, data, strict=True):
                _, safe, livepatch = cases[name]
                expected = safe if policy == 'safe' else livepatch
                assert row['loaded'] == expected, (policy, name, row)
                if expected == '1':
                    assert row['error'] == '0', row
                elif name == 'native_record':
                    assert int(row['error']) == -errno.EINVAL, row
                else:
                    assert int(row['error']) < 0, row
                results[name] = row['loaded']
        (output/f'{policy}-results.json').write_text(json.dumps(results, indent=2)+'\n')
    if 'b2_pair' in cases:
        trusted, = rows('safe-trusted', ['b2_pair'])
        assert trusted['loaded'] == '0' and int(trusted['error']) == -errno.EINVAL, trusted
    return {policy: {name: read(f'{policy}-{name}.verifier') for name in names}
            for policy in ('safe', 'livepatch')}


# Keep unconditional and conditional lock leaks together. This group can run
# unchanged across kernels with different boot-time write grants.
REGRESSIONS = {
    'b1_wrapper_tagged': (10, '0', '1'),
    'b1_wrapper_untagged': (11, '0', '1'),
    'b1_wrapper_sleep': (12, '1', '1'),
    'b2_leaked_lock': (5, '0', '1'),
    'b2_error_leak': (13, '0', '1'),
    'b2_error_cleanup': (14, '1', '1'),
    'b2_rcu_pair': (15, '1', '1'),
    'b2_rcu_unlock': (16, '0', '0'),
    'b2_rcu_leak': (17, '0', '0'),
    'b3_wrong_field': (18, '0', '1'),
    'native_record': (2, '0', '1'),
}


@pytest.mark.guest
def test_safety_policy_regressions(request, tmp_path):
    """Only load the controls. Reject unrelated setup errors as evidence."""
    image, output, run = profile_inputs(request, 'safety-regressions')
    files, _ = build_fixtures(tmp_path, run, REGRESSIONS)
    logs = run_profiles(tmp_path, image, output, files, REGRESSIONS)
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
    }
    for policy, checks in (('safe', common | safe_only), ('livepatch', common)):
        for name, needle in checks.items():
            log = logs[policy][name]
            assert needle in log, (policy, name, log[-800:])
    print(json.dumps(dict(policy_profiles=2, cases=len(REGRESSIONS),
                          rejections=sum(safe == '0' for _, safe, _ in REGRESSIONS.values()))))


CASES = {
    # name: (case, expected_loaded_safe, expected_loaded_livepatch)
    'b1_sleepable_plain': (0, '0', '1'),
    'b1_sleepable_sleep': (1, '1', '1'),
    'b2_pair': (2, '1', '1'),
    'b2_double_acquire': (3, '0', '1'),
    'b2_unmatched_release': (4, '0', '1'),
    'b2_call_under_lock': (6, '0', '1'),
    'b3_plain_write': (7, '0', '1'),
    'b3_allowlisted_write': (8, '1', '1'),
    'b3_livepatch_write': (9, '0', '1'),
}


@pytest.mark.guest
def test_safety_policy_profiles(request, tmp_path):
    """Load each fixture under both profiles and compare the verdicts.

    The safe profile must reject B1 (sleepable call outside a sleepable
    program), every B2 imbalance and the non-allowlisted B3 write, while
    the paired and allowlisted controls load. The livepatch profile keeps
    every existing verdict unchanged.
    """
    image, output, run = profile_inputs(request, 'safety-policy')
    files, includes = build_fixtures(tmp_path, run, CASES)
    safe_verdicts = run_profiles(tmp_path, image, output, files, CASES)['safe']
    names = list(CASES)
    checks = {
        'b1_sleepable_plain': 'safe policy: sleepable native call',
        'b2_double_acquire': 'not allowed while holding a lock',
        'b2_unmatched_release': 'without a matching acquire of the same lock',
        'b2_call_under_lock': 'not allowed while holding a lock',
        'b3_livepatch_write': 'safe policy: write to non-allowlisted',
        'b3_plain_write': 'safe policy: write to non-allowlisted',
    }
    for name, needle in checks.items():
        assert needle in safe_verdicts[name], (name, safe_verdicts[name][-800:])
    (output/'rejection-messages.json').write_text(
        json.dumps({name: safe_verdicts[name][-2000:] for name in names}, indent=2)+'\n')
    print(json.dumps(dict(policy_profiles=2, cases=len(CASES), rejections=6)))
