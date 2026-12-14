"""B1 follows actual subprogram calls even when no sleepability tag is present."""
import csv
import gzip
import io
import subprocess

import pytest
from elftools.elf.elffile import ELFFile

from tests.toolchain import ROOT, libbpf
from tools.aot.elf import btf_dump
from tools.kvm_guest import guest

SEED = 'schedule_preempt_disabled'
RCU_REJECTION = 'sleepable global function b1_outer() called in rcu_read_lock region'
CASES = {
    'direct': (['DIRECT'], 'safe policy: sleepable native call ' + SEED),
    'chain': ([], 'sleepable global function b1_outer() called in non-sleepable prog'),
    'clean': (['CLEAN'], None),
    'sleep': (['SLEEP'], None),
    'rcu': (['SLEEP', 'RCU'], RCU_REJECTION),
    'shared-sleep': (['SLEEP', 'SHARED'], None),
    'shared-rcu': (['SLEEP', 'SHARED', 'RCU'], RCU_REJECTION),
    'siblings-unlocked': (['SLEEP', 'RCU', 'SIBLING', 'EARLY_UNLOCK'], None),
    'siblings-locked': (['SLEEP', 'RCU', 'SIBLING'], RCU_REJECTION),
}


@pytest.fixture(scope='module')
def fixtures(tmp_path_factory):
    work = tmp_path_factory.mktemp('b1')
    library = libbpf()
    includes = ['-I' + str(library.parent), '-I' + str(library.parent.parent/'uapi'),
                '-I' + str(ROOT/'kernel/tools/lib'),
                '-I' + str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    files = {'driver': work/'driver'}
    subprocess.run(['cc', '-O2', '-static', *includes, ROOT/'runtime/tests/native_call_check.c',
                    library, '-lelf', '-lz', '-lzstd', '-o', files['driver']], check=True)
    for name, (defines, _) in CASES.items():
        obj = work/f'{name}.o'
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes,
                        *['-D' + flag for flag in defines], '-c',
                        ROOT/'runtime/tests/b1_closure.bpf.c', '-o', obj], check=True)
        files[obj.name] = obj
    return files


def test_untagged_call_edges(fixtures):
    for name, (defines, _) in CASES.items():
        with fixtures[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            assert b'fn:sleepable' not in elf.get_section_by_name('.BTF').data()
            symbols = elf.get_section_by_name('.symtab')

            def calls(section):
                return [symbols.get_symbol(rel['r_info_sym']).name
                        for rel in elf.get_section_by_name('.rel' + section).iter_relocations()
                        if rel['r_info_type'] == 10]

            entry = 'syscall' if 'SLEEP' in defines else 'kprobe/finish_task_switch'
            expected = [SEED] if 'DIRECT' in defines else ['b1_outer']
            if 'SIBLING' in defines:
                expected = ['bpf_rcu_read_lock', 'b1_clean', 'b1_outer']
                expected.insert(2 if 'EARLY_UNLOCK' in defines else 3, 'bpf_rcu_read_unlock')
            elif 'RCU' in defines:
                expected = ['bpf_rcu_read_lock', *expected, 'bpf_rcu_read_unlock']
            if 'SHARED' in defines:
                expected.append('b1_leaf')
            assert calls(entry) == expected, name
            if 'DIRECT' not in defines:
                targets = ['b1_leaf'] if 'CLEAN' in defines else ['b1_leaf', SEED]
                assert sorted(calls('.text')) == targets, name


@pytest.mark.guest
def test_b1_closure(request, tmp_path, fixtures):
    output = request.config.getoption('--guest-results')/'b1-closure'
    output.mkdir(parents=True, exist_ok=True)
    launch = 'set -e\n/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf\n'
    for policy, flag in [('safe', '--safe'), ('livepatch', '')]:
        for name, (defines, _) in CASES.items():
            sleep = '--sleepable' if 'SLEEP' in defines else ''
            prefix = f'/output/{policy}-{name}'
            launch += (f'/driver {flag} {sleep} /{name}.o > {prefix}.csv 2> {prefix}.log\n'
                       f'mv /output/control-0.verifier {prefix}.verifier\n')
    guest(tmp_path, output, request.config.getoption('--kernel-image'), fixtures, launch,
          'loads', timeout_seconds=120, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'loads'/f'{name}.gz').read_bytes())

    assert read('launch.rc').strip() == b'0'
    # Check the running kernel too. A tagged seed would mask a missing table entry.
    btf = tmp_path/'kernel.btf'
    btf.write_bytes(read('kernel.btf'))
    types = btf_dump(btf)
    seed, = [t['id'] for t in types if t['kind'] == 'FUNC' and t['name'] == SEED]
    assert not any(t['kind'] == 'DECL_TAG' and t['type_id'] == seed and
                   t['name'] == 'fn:sleepable' for t in types)
    for policy in ('safe', 'livepatch'):
        for name, (defines, reason) in CASES.items():
            key = f'{policy}-{name}'
            row, = csv.DictReader(io.StringIO(read(key + '.csv').decode()))
            assert row['object'] == f'/{name}.o' and row['runs'] == '0', row
            reject = policy == 'safe' and reason is not None
            log = read(key + '.verifier').decode()
            assert row['loaded'] == ('0' if reject else '1'), (key, row, log[-1000:])
            if reject:
                assert reason in log, (key, log[-1000:])
            if 'SIBLING' in defines:
                first = "('b1_clean') is global and assumed valid"
                second = RCU_REJECTION if reject else "('b1_outer') is global and assumed valid"
                assert second in log.partition(first)[2], (key, log[-1000:])
