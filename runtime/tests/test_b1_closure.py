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
CASES = {
    'direct': (['DIRECT'], 'safe policy: sleepable native call ' + SEED),
    'chain': ([], 'sleepable global function b1_outer() called in non-sleepable prog'),
    'clean': (['CLEAN'], None),
    'sleep': (['SLEEP'], None),
    'rcu': (['SLEEP', 'RCU'], 'sleepable global function b1_outer() called in rcu_read_lock region'),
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
    for name in CASES:
        with fixtures[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            assert b'fn:sleepable' not in elf.get_section_by_name('.BTF').data()
            symbols = elf.get_section_by_name('.symtab')
            targets = [symbols.get_symbol(rel['r_info_sym']).name
                       for section in elf.iter_sections() if section['sh_type'] == 'SHT_REL'
                       for rel in section.iter_relocations() if rel['r_info_type'] == 10]
            assert (SEED in targets) == (name != 'clean'), targets
            if name != 'direct':
                assert {'b1_outer', 'b1_leaf'} <= set(targets), targets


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
        for name, (_, reason) in CASES.items():
            key = f'{policy}-{name}'
            row, = csv.DictReader(io.StringIO(read(key + '.csv').decode()))
            reject = policy == 'safe' and reason is not None
            log = read(key + '.verifier').decode()
            assert row['loaded'] == ('0' if reject else '1'), (key, row, log[-1000:])
            if reject:
                assert reason in log, (key, log[-1000:])
