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
