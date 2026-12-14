"""Safe-policy admission profiles: B1/B2/B3 static checks on a real guest."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import ROOT, libbpf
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
    'b3_allowlisted_write': (8, '0', '1'),
    'b3_livepatch_write': (9, '0', '1'),
}


@pytest.mark.guest
def test_safety_policy_profiles(request, tmp_path):
    """Load each fixture under both profiles and compare the verdicts.

    The safe profile must reject B1 (sleepable call outside a sleepable
    program), every B2 imbalance and the non-allowlisted B3 write, while
    the paired controls load. Separate boots vary the granted field.
    The livepatch profile keeps every existing verdict unchanged.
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
        'b3_allowlisted_write': 'safe policy: write to non-allowlisted',
    }
    for name, needle in checks.items():
        assert needle in safe_verdicts[name], (name, safe_verdicts[name][-800:])
    (output/'rejection-messages.json').write_text(
        json.dumps({name: safe_verdicts[name][-2000:] for name in names}, indent=2)+'\n')
    print(json.dumps(dict(policy_profiles=2, cases=len(CASES),
                          rejections=sum(safe == '0' for _, safe, _ in CASES.values()))))

    # Same image, same tagged object, with a boot-only grant in a load-only guest.
    controls = build_write_controls(tmp_path, includes, run)
    controls.update({name: files[name] for name in ('driver', 'b3_allowlisted_write.o',
                                                   'b3_plain_write.o')})
    launch = ('set -e\n/driver --safe /b3_allowlisted_write.o /b3_plain_write.o '
              '/other-owner.o /protocol.o > /output/safe.csv 2> /output/safe.log\n'
              'mv /output/control-0.verifier /output/requested.verifier\n'
              '/driver /protocol.o > /output/livepatch.csv 2> /output/livepatch.log\n')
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
        ('/other-owner.o', '0', '0'), ('/protocol.o', '0', '0')]
    denied = ['control-1.verifier', 'control-2.verifier']
    if expected == '0':
        denied.append('requested.verifier')
    for name in denied:
        log = read(name)
        assert 'safe policy: write to non-allowlisted' in log, log[-800:]
    assert 'infinite loop detected' in read('control-3.verifier')
    live, = csv.DictReader(io.StringIO(read('livepatch.csv')))
    assert live['loaded'] == '1' and live['runs'] == '0'


def build_write_controls(tmp_path, includes, run):
    files = {}
    for name, source, flag in (
            ('other-owner', 'runtime/tests/safety_policy_entry.c', '-DCASE=20'),
            ('protocol', 'tools/componentizer/tests/protocol_loops/program.c', '-DTAG=1')):
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, flag, '-c',
             ROOT/source, '-o', obj])
        files[obj.name] = obj
    return files


def test_write_control_metadata(tmp_path):
    from tools.aot.elf import ELF

    includes = ['-I'+str(libbpf().parent.parent/'uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    files = build_write_controls(tmp_path, includes, lambda argv: subprocess.run(argv, check=True))
    owner, protocol = [{s.name: s.data for s in ELF(files[name], machine=247).sections}
                       for name in ('other-owner.o', 'protocol.o')]
    assert owner['.text'] and owner['kprobe/finish_task_switch']
    assert b'component.write/init_task/pid\0' in owner['.BTF']
    assert b'caller-validated\0' in owner['.BTF']
    assert b'loop:kernel_protocol\0' in protocol['.BTF']
