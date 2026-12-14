"""Check independent global argument contracts against each call site."""
import csv
import gzip
import io
import subprocess

import pytest
from elftools.elf.elffile import ELFFile

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest

REJECTION = 'safe policy: unsatisfied argument contract for consume arg#0'
CASES = {
    'fixed': (['FIXED'], None),
    'fixed-null': (['FIXED', 'NULL_INPUT'], REJECTION),
    'exact': ([], None),
    'null': (['NULL_INPUT'], REJECTION),
    'second-null': (['SECOND_NULL'], REJECTION),
    'self-count': (['SELF_COUNT'], 'arg#0 has invalid count contract'),
    'at-max': (['LIMIT="8"'], None),
    'over-max': (['LIMIT="7"'], 'safe policy: unsatisfied argument contract for consume arg#2'),
    'long': (['OVERSIZED'], REJECTION),
    'writable': (['WRITABLE'], None),
    'forward': (['FORWARD'], None),
    'different-count': (['FORWARD', 'REPLACE_COUNT'], REJECTION),
    'readonly': (['FORWARD', 'WRITABLE'], REJECTION),
}


@pytest.fixture(scope='module')
def contracts(tmp_path_factory):
    work = tmp_path_factory.mktemp('contracts')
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
                        ROOT/'runtime/tests/global_contracts.bpf.c', '-o', obj], check=True)
        files[obj.name] = obj
    return files


def test_contract_objects(contracts):
    for name, (defines, _) in CASES.items():
        with contracts[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            btf = elf.get_section_by_name('.BTF').data()
            assert b'arg:nonnull' in btf
            size = b'arg:sz:0' if 'SELF_COUNT' in defines else b'arg:sz:2'
            assert (size in btf) == ('FIXED' not in defines)
            assert (b'arg:readonly' in btf) == ('WRITABLE' not in defines or 'FORWARD' in defines)
            if name in ('at-max', 'over-max'):
                assert (b'arg:max:8' if name == 'at-max' else b'arg:max:7') in btf
            symbols = elf.get_section_by_name('.symtab')
            targets = [symbols.get_symbol(rel['r_info_sym']).name
                       for section in elf.iter_sections() if section['sh_type'] == 'SHT_REL'
                       for rel in section.iter_relocations() if rel['r_info_type'] == 10]
            assert targets.count('consume') == (2 if 'SECOND_NULL' in defines else 1)
            assert set(targets) == ({'consume', 'relay'} if 'FORWARD' in defines else {'consume'})


@pytest.mark.guest
def test_global_contracts(request, tmp_path, contracts):
    output = request.config.getoption('--guest-results')/'global-contracts'
    output.mkdir(parents=True, exist_ok=True)
    launch = 'set -e\n'
    objects = ' '.join(f'/{name}.o' for name in CASES)
    for policy, flag in [('safe', '--safe'), ('livepatch', '')]:
        launch += f'/driver {flag} {objects} > /output/{policy}.csv 2> /output/{policy}.log\n'
        for index, name in enumerate(CASES):
            launch += f'mv /output/control-{index}.verifier /output/{policy}-{name}.verifier\n'
    guest(tmp_path, output, request.config.getoption('--kernel-image'), contracts, launch,
          'loads', timeout_seconds=120, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'loads'/f'{name}.gz').read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    for policy in ('safe', 'livepatch'):
        rows = csv.DictReader(io.StringIO(read(policy + '.csv')))
        for (name, (_, reason)), row in zip(CASES.items(), rows, strict=True):
            log = read(f'{policy}-{name}.verifier')
            reject = policy == 'safe' and reason
            assert row['object'] == f'/{name}.o' and row['runs'] == '0'
            assert row['loaded'] == ('0' if reject else '1'), (policy, name, row, log[-1200:])
            summary = "('consume') is global and assumed valid"
            if reject:
                assert row['error'] == '-13', (name, row)
                assert reason in log, (name, log[-1200:])
                if name == 'different-count':
                    assert 'incompatible forwarded buffer' in log, log[-1200:]
                if name == 'second-null':
                    assert summary in log.partition(reason)[0], log[-1200:]
                if name == 'long':
                    assert 'invalid read from stack' in log, log[-1200:]
            elif name == 'self-count':
                assert "('consume') in caller context" in log, log[-1200:]
            else:
                assert summary in log, (name, log[-1200:])
