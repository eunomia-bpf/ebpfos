"""Load field callbacks and resolved providers under both admission policies."""
import csv
import gzip
import io
import subprocess

import pytest
from elftools.elf.elffile import ELFFile

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest

POINTER = 'safe policy: incompatible native pointer arg#0'
TARGET = 'safe policy: expected non-null typed kernel call target'
CASES = {
    'field': ([], None),
    'unguarded': (['UNGUARDED'], TARGET),
    'null': (['NULL_DATA'], POINTER),
    'wrong-type': (['WRONG_TYPE'], POINTER),
    'read-source': (['PROVIDER', 'READ_SOURCE'], None),
}
for route, flags in [('direct', ['PROVIDER']), ('indirect', ['PROVIDER', 'INDIRECT'])]:
    for label, extra, reason in [
        ('exact', [], None), ('empty', ['EMPTY'], None), ('null', ['NULL_DATA'], POINTER),
        ('long', ['OVER'], POINTER), ('readonly', ['READONLY'], POINTER),
    ]:
        CASES[f'{route}-{label}'] = (flags + extra, reason)


@pytest.fixture(scope='module')
def typed_calls(tmp_path_factory):
    work = tmp_path_factory.mktemp('typed-calls')
    library = libbpf()
    includes = ['-I' + str(library.parent.parent/'uapi'), '-I' + str(ROOT/'kernel/tools/lib'),
                '-I' + str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    files = {'driver': work/'driver'}
    subprocess.run(['cc', '-O2', '-static', *includes, ROOT/'runtime/tests/native_call_check.c',
                    library, '-lelf', '-lz', '-lzstd', '-o', files['driver']], check=True)
    for name, (defines, _) in CASES.items():
        obj = work/f'{name}.o'
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes,
                        *['-D' + flag for flag in defines], '-c',
                        ROOT/'runtime/tests/typed_calls.bpf.c', '-o', obj], check=True)
        files[obj.name] = obj
    return files


def test_typed_call_objects(typed_calls):
    for name, (flags, _) in CASES.items():
        with typed_calls[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            ops = elf.get_section_by_name('syscall').data()[::8]
            indirect = 'INDIRECT' in flags or 'PROVIDER' not in flags
            assert ops.count(0x8d) == int(indirect), name
            if 'PROVIDER' not in flags:
                assert b'restart_block' in elf.get_section_by_name('.BTF').data()
                continue
            symbol = '_copy_to_user' if 'READ_SOURCE' in flags else 'copy_from_kernel_nofault'
            symbols = elf.get_section_by_name('.symtab')
            relocations = {(symbols.get_symbol(rel['r_info_sym']).name, rel['r_info_type'])
                           for rel in elf.get_section_by_name('.relsyscall').iter_relocations()}
            assert (symbol, 1 if indirect else 10) in relocations, (name, relocations)


@pytest.mark.guest
def test_typed_calls(request, tmp_path, typed_calls):
    output = request.config.getoption('--guest-results')/'typed-calls'
    output.mkdir(parents=True, exist_ok=True)
    launch = 'set -e\n'
    objects = ' '.join(f'/{name}.o' for name in CASES)
    for policy, flag in [('safe', '--safe'), ('livepatch', '')]:
        launch += f'/driver --sleepable {flag} {objects} > /output/{policy}.csv 2> /output/{policy}.log\n'
        for index, name in enumerate(CASES):
            launch += f'mv /output/control-{index}.verifier /output/{policy}-{name}.verifier\n'
    guest(tmp_path, output, request.config.getoption('--kernel-image'), typed_calls, launch,
          'loads', timeout_seconds=120, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'loads'/f'{name}.gz').read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    for policy in ('safe', 'livepatch'):
        rows = csv.DictReader(io.StringIO(read(policy + '.csv')))
        for (name, (_, reason)), row in zip(CASES.items(), rows, strict=True):
            log = read(f'{policy}-{name}.verifier')
            reject = policy == 'safe' and reason is not None
            assert row['object'] == f'/{name}.o' and row['runs'] == '0'
            assert row['loaded'] == ('0' if reject else '1'), (policy, name, row, log[-1200:])
            if reject:
                assert reason in log, (name, log[-1200:])
