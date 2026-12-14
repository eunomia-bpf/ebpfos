"""Load-only safety-policy controls, checked under both profiles in one guest."""
import csv
from dataclasses import dataclass
import errno
import gzip
import io
import json
from pathlib import Path

import pytest

from runtime.tests.fixtures.asmjit import make_records
from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


@dataclass(frozen=True)
class Case:
    source: int
    sleepable: bool
    # None means admission. A string names the verifier rejection, an errno
    # describes a load flag conflict before verification.
    safe: str | int | None = None
    livepatch: str | int | None = None


SLEEP = 'safe policy: sleepable native call'
HELD = 'not allowed while holding a lock'
LEAK = 'spin_lock-ed region'
WRITE = 'safe policy: write to non-allowlisted'
RCU_UNLOCK = 'unmatched rcu read unlock'
RCU_LEAK = 'bpf_rcu_read_lock-ed region'

CASES = {
    'b1_sleepable_plain': Case(0, False, SLEEP),
    'b1_sleepable_sleep': Case(1, True),
    'b2_pair': Case(2, True),
    'b2_double_acquire': Case(3, True, HELD),
    'b2_unmatched_release': Case(4, True, 'without a matching acquire of the same lock'),
    'b2_leaked_lock': Case(5, True, LEAK),
    'b2_call_under_lock': Case(6, True, HELD),
    'b3_plain_write': Case(7, False, WRITE),
    'b3_allowlisted_write': Case(8, False),
    'b3_livepatch_write': Case(9, False, WRITE),
    'b1_wrapper_tagged': Case(10, False, SLEEP),
    'b1_wrapper_untagged': Case(11, False, SLEEP),
    'b1_wrapper_sleep': Case(12, True),
    'b2_error_leak': Case(13, True, LEAK),
    'b2_error_cleanup': Case(14, True),
    'b2_rcu_pair': Case(15, True),
    'b2_rcu_unlock': Case(16, True, RCU_UNLOCK, RCU_UNLOCK),
    'b2_rcu_leak': Case(17, True, RCU_LEAK, RCU_LEAK),
    'b3_wrong_field': Case(18, False, WRITE),
    'native_record': Case(2, True, errno.EINVAL),
}


def build_fixtures(tmp_path, run):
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
    for name, case in CASES.items():
        obj = tmp_path/f'{name}.o'
        if name == 'native_record':
            # Add only a nonempty native section to the admitted pair. No
            # marker references it and none of these programs are executed.
            make_records(tmp_path)
            run(['llvm-objcopy-18', '--add-section', f'.bpf.native={tmp_path}/2.records',
                 files['b2_pair.o'], obj])
        else:
            run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks',
                 *includes, f'-DCASE={case.source}', '-c', ROOT/'runtime/tests/safety_policy_entry.c',
                 '-o', obj])
        files[obj.name] = obj
    return files


def check_result(row, reason, log):
    assert row['runs'] == '0', row
    assert row['loaded'] == ('1' if reason is None else '0'), row
    if reason is None:
        assert row['error'] == '0', row
    elif isinstance(reason, int):
        assert int(row['error']) == -reason, row
    else:
        assert int(row['error']) < 0 and reason in log, (row, reason, log[-800:])


@pytest.mark.guest
def test_safety_policy_profiles(request, tmp_path):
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

    files = build_fixtures(tmp_path, run)
    groups = {'plain': [n for n, c in CASES.items() if not c.sleepable],
              'sleep': [n for n, c in CASES.items() if c.sleepable]}
    launch = 'set -e\n'
    for policy, flag in (('safe', '--safe'), ('livepatch', '')):
        for group, names in groups.items():
            extra = ' --sleepable' if group == 'sleep' else ''
            arguments = ' '.join('/'+name+'.o' for name in names)
            launch += (f'/driver {flag}{extra} {arguments} > /output/{policy}-{group}.csv'
                       f' 2> /output/{policy}-{group}.log\n'
                       f'echo $? > /output/{policy}-{group}.rc\n')
            for index, name in enumerate(names):
                launch += (f'mv /output/control-{index}.verifier'
                           f' /output/{policy}-{name}.verifier\n')
    # Compare with the safe sleepable pair, changing only the tier.
    launch += ('/driver --safe --sleepable --trusted /b2_pair.o > /output/safe-trusted.csv'
               ' 2> /output/safe-trusted.log\n'
               'echo $? > /output/safe-trusted.rc\n')
    guest(tmp_path/'guest', output, Path(image).resolve(), files, launch, 'profiles',
          memory_mib=2048, timeout_seconds=240, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'profiles'/(name+'.gz')).read_bytes()).decode()

    def rows(label, names):
        assert read(label+'.rc').strip() == '0', read(label+'.log')
        data = list(csv.DictReader(io.StringIO(read(label+'.csv'))))
        assert [row['object'] for row in data] == [f'/{name}.o' for name in names], data
        return data

    messages = {}
    for policy in ('safe', 'livepatch'):
        results = {}
        for group, names in groups.items():
            for name, row in zip(names, rows(f'{policy}-{group}', names), strict=True):
                log = read(f'{policy}-{name}.verifier')
                check_result(row, getattr(CASES[name], policy), log)
                results[name] = row['loaded']
                if policy == 'safe':
                    messages[name] = log[-2000:]
        (output/f'{policy}-results.json').write_text(json.dumps(results, indent=2)+'\n')
    trusted, = rows('safe-trusted', ['b2_pair'])
    check_result(trusted, errno.EINVAL, '')
    (output/'rejection-messages.json').write_text(json.dumps(messages, indent=2)+'\n')
    print(json.dumps(dict(policy_profiles=2, cases=len(CASES),
                          rejections=sum(c.safe is not None for c in CASES.values()),
                          trusted_refused=True)))
