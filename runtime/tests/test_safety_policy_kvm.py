"""Safe-policy admission profiles: B1/B2/B3 static checks on a real guest."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest

from runtime.tests.fixtures.safety_policy import build_fixtures, profile_inputs, run_profiles
from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest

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
    'b3_wrong_field': (18, '0', '1'),
    'native_record': (2, '0', '1'),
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
            if policy == 'safe' and name == 'readonly_store':
                assert 'cannot write into' in body, body[-800:]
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


def check_write_grants(tmp_path, image, output, files, includes, run):
    # Same image, same tagged object, with a boot-only grant in a load-only guest.
    controls = build_write_controls(tmp_path, includes, run)
    controls.update({name: files[name] for name in ('driver', 'b3_allowlisted_write.o',
                                                   'b3_plain_write.o')})
    launch = ('set -e\n/driver --safe /b3_allowlisted_write.o /b3_plain_write.o '
              '/other-owner.o /protocol.o /walked.o > /output/safe.csv 2> /output/safe.log\n'
              'mv /output/control-0.verifier /output/requested.verifier\n'
              'mv /output/control-1.verifier /output/plain.verifier\n'
              '/driver /protocol.o /walked.o > /output/livepatch.csv 2> /output/livepatch.log\n')
    # A nonempty policy for a different member must not authorize pid.
    for label, field in [('other-field', 'tgid'), ('operator', 'pid')]:
        guest(tmp_path/'guest', output, Path(image).resolve(), controls, launch, label,
              kernel_args=f'ebpfos_safe_writes=task_struct.{field}', timeout_seconds=120,
              retire_staging=True)
    check_operator_loads(output/'operator', '1')
    check_operator_loads(output/'other-field', '0')


def check_operator_loads(directory, expected):
    def read(name):
        return gzip.decompress((directory/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0', read('safe.log')
    data = list(csv.DictReader(io.StringIO(read('safe.csv'))))
    assert [(r['object'], r['loaded'], r['runs']) for r in data] == [
        ('/b3_allowlisted_write.o', expected, '0'), ('/b3_plain_write.o', '0', '0'),
        ('/other-owner.o', '0', '0'), ('/protocol.o', '0', '0'), ('/walked.o', '0', '0')]
    assert data[-1]['error'] == '-13'
    assert 'untrusted_ptr_' in read('control-4.verifier')
    denied = ['plain.verifier', 'control-2.verifier', 'control-4.verifier']
    if expected == '0':
        denied.append('requested.verifier')
    for name in denied:
        log = read(name)
        assert 'safe policy: write to non-allowlisted' in log, log[-800:]
    assert 'infinite loop detected' in read('control-3.verifier')
    live = csv.DictReader(io.StringIO(read('livepatch.csv')))
    assert [(r['object'], r['loaded'], r['runs']) for r in live] == [
        ('/protocol.o', '1', '0'), ('/walked.o', '1', '0')]


def build_write_controls(tmp_path, includes, run):
    files = {}
    for name, source, flag in (
            ('other-owner', 'runtime/tests/safety_policy_entry.c', '-DCASE=20'),
            ('walked', 'runtime/tests/safety_policy_entry.c', '-DCASE=21'),
            ('protocol', 'tools/componentizer/tests/protocol_loops/program.c', '-DTAG=1')):
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, flag, '-c',
             ROOT/source, '-o', obj])
        files[obj.name] = obj
    return files


def test_write_control_metadata(tmp_path):
    from runtime.tests.test_safety_policy import toolchain_path
    from tools.aot.elf import ELF

    includes = ['-I'+str(toolchain_path()), '-I'+str(toolchain_path().parent/'uapi'),
                '-I'+str(ROOT/'kernel/tools/lib'),
                '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    files = build_write_controls(tmp_path, includes, lambda argv: subprocess.run(argv, check=True))
    owner, walked, protocol = [{s.name: s.data for s in ELF(files[name], machine=247).sections}
                               for name in ('other-owner.o', 'walked.o', 'protocol.o')]
    assert walked['kprobe/finish_task_switch'] and b'real_parent\0' in walked['.BTF']
    assert b'component.write/init_task/pid\0' in walked['.BTF']
    assert owner['.text'] and owner['kprobe/finish_task_switch']
    assert b'component.write/init_task/pid\0' in owner['.BTF']
    assert b'caller-validated\0' in owner['.BTF']
    assert b'loop:kernel_protocol\0' in protocol['.BTF']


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
}


@pytest.mark.guest
def test_safety_policy_profiles(request, tmp_path):
    """Load each fixture under both profiles and compare the verdicts.

    The safe profile must reject B1 (sleepable call outside a sleepable
    program), every B2 imbalance and the non-allowlisted B3 write, while
    the paired controls load. This guest has no boot write grants.
    The livepatch profile keeps every existing verdict unchanged.
    """
    image, output, run = profile_inputs(request, 'safety-policy')
    files, includes = build_fixtures(tmp_path, run, CASES)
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
    }
    for name, needle in checks.items():
        assert needle in safe_verdicts[name], (name, safe_verdicts[name][-800:])
    (output/'rejection-messages.json').write_text(
        json.dumps({name: safe_verdicts[name][-2000:] for name in names}, indent=2)+'\n')
    print(json.dumps(dict(policy_profiles=2, cases=len(CASES), rejections=len(checks))))
