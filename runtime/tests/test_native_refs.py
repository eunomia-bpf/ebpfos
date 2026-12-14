"""Native reference pairs must balance on every safe exit."""
import csv
import gzip
import io
import struct
import subprocess

import pytest
from elftools.elf.elffile import ELFFile

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest

LEAK = 'Unreleased native refcount dget_parent acquired at insn'
UNMATCHED = 'without a matching reference to this object'
GET, PUT = 'dget_parent', 'dput'
CASES = {
    'parent': ([], [GET, PUT], None),
    'inode': (['INODE'], ['igrab', 'iput'], None),
    'file': (['FILE_REF'], ['get_file', 'fput'], None),
    'two': (['TWO'], [GET, GET, PUT, PUT], None),
    'partial': (['TWO', 'PARTIAL'], [GET, GET, PUT], LEAK),
    'leak': (['LEAK'], [GET], LEAK),
    'conditional': (['CONDITIONAL'], [GET, PUT], LEAK),
    'nested': (['NESTED'], [GET], LEAK),
    'unmatched': (['UNMATCHED'], [PUT], f'dput {UNMATCHED}'),
    'double': (['DOUBLE_PUT'], [GET, PUT, PUT], f'dput {UNMATCHED}'),
    'object': (['WRONG_OBJECT'], [GET, PUT], f'dput {UNMATCHED}'),
    'family': (['WRONG_FAMILY'], [GET, 'iput'], f'iput {UNMATCHED}'),
}


@pytest.fixture(scope='module')
def native_refs(tmp_path_factory):
    work = tmp_path_factory.mktemp('native-refs')
    library = libbpf()
    includes = ['-I' + str(library.parent.parent/'uapi'), '-I' + str(ROOT/'kernel/tools/lib'),
                '-I' + str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    files = {'driver': work/'driver'}
    subprocess.run(['cc', '-O2', '-static', *includes, ROOT/'runtime/tests/native_call_check.c',
                    library, '-lelf', '-lz', '-lzstd', '-o', files['driver']], check=True)
    for name, (flags, _, _) in CASES.items():
        obj = work/f'{name}.o'
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes,
                        *['-D' + flag for flag in flags], '-c', ROOT/'runtime/tests/native_refs.bpf.c',
                        '-o', obj], check=True)
        files[obj.name] = obj
    return files


def test_native_ref_objects(native_refs):
    for name, (_, expected, _) in CASES.items():
        with native_refs[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            symbols = elf.get_section_by_name('.symtab')
            section = '.text' if name == 'nested' else 'syscall'
            rels = elf.get_section_by_name('.rel' + section)
            calls = [(rel['r_offset'], symbols.get_symbol(rel['r_info_sym']).name)
                     for rel in rels.iter_relocations() if rel['r_info_type'] == 10]
            assert [symbol for _, symbol in calls] == expected, (name, calls)
            if name in ('inode', 'conditional'):
                code = elf.get_section_by_name(section).data()[calls[0][0]+8:calls[1][0]]
                assert any(op in (0x15, 0x55) and imm == 0
                           for op, _, _, imm in struct.iter_unpack('<BBhi', code)), name


@pytest.mark.guest
def test_native_refs(request, tmp_path, native_refs):
    output = request.config.getoption('--guest-results')/'native-refs'
    output.mkdir(parents=True, exist_ok=True)
    objects = ' '.join(f'/{name}.o' for name in CASES)
    launch = 'set -e\n'
    for policy, flag in [('safe', '--safe'), ('livepatch', '')]:
        prefix = f'/output/{policy}'
        launch += f'/driver {flag} --sleepable {objects} > {prefix}.csv 2> {prefix}.log\n'
        for index, name in enumerate(CASES):
            launch += f'mv /output/control-{index}.verifier {prefix}-{name}.verifier\n'
    guest(tmp_path, output, request.config.getoption('--kernel-image'), native_refs, launch,
          'loads', timeout_seconds=120, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'loads'/f'{name}.gz').read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    for policy in ('safe', 'livepatch'):
        rows = csv.DictReader(io.StringIO(read(f'{policy}.csv')))
        for (name, (_, _, reason)), row in zip(CASES.items(), rows, strict=True):
            log = read(f'{policy}-{name}.verifier')
            reject = policy == 'safe' and reason is not None
            assert row['object'] == f'/{name}.o' and row['runs'] == '0'
            assert row['loaded'] == ('0' if reject else '1'), (policy, row, log[-1200:])
            if reject:
                assert row['error'] == '-22' and reason in log, (row, log[-1200:])
