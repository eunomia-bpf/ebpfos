"""Check record bounds at the TCP pkts_acked operations-table entry."""
import csv
import gzip
import io
import struct
import subprocess

import pytest
from elftools.elf.elffile import ELFFile

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest

# Context argument, instruction displacement, byte width, safe verdict.
CASES = {
    'tcp': (0, 0, 4, True),
    'last': (1, 8, 4, True),
    'interior': (1, -8, 4, True),
    'before': (1, -4, 4, False),
    'after': (1, 12, 4, False),
    'cross': (1, 8, 8, False),
}


@pytest.fixture(scope='module')
def entry_bounds(tmp_path_factory):
    work = tmp_path_factory.mktemp('entry-bounds')
    library = libbpf()
    includes = ['-I' + str(library.parent.parent/'uapi'), '-I' + str(ROOT/'kernel/tools/lib'),
                '-I' + str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    files = {'driver': work/'driver'}
    subprocess.run(['cc', '-O2', '-static', *includes, ROOT/'runtime/tests/native_call_check.c',
                    library, '-lelf', '-lz', '-lzstd', '-o', files['driver']], check=True)
    for name in CASES:
        obj = work/f'{name}.o'
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-D' + name.upper(),
                        '-c', ROOT/'runtime/tests/entry_bounds.bpf.c', '-o', obj], check=True)
        files[obj.name] = obj
    return files


def test_entry_bound_objects(entry_bounds):
    for name, (arg, offset, width, _) in CASES.items():
        with entry_bounds[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            assert elf.get_section_by_name('.struct_ops') is not None
            code = elf.get_section_by_name('struct_ops').data()
            insns = list(struct.iter_unpack('<BBhi', code))
            loads = [(op, off) for op, _, off, _ in insns if op in (0x61, 0x79)]
            assert loads == [(0x79, arg * 8), (0x79 if width == 8 else 0x61, offset)], name
            if name == 'interior':
                assert any(op == 0x07 and imm == 8 for op, _, _, imm in insns)


@pytest.mark.guest
def test_entry_bounds(request, tmp_path, entry_bounds):
    output = request.config.getoption('--guest-results')/'entry-bounds'
    output.mkdir(parents=True, exist_ok=True)
    objects = ' '.join(f'/{name}.o' for name in CASES)
    launch = 'set -e\n'
    for policy, flag in [('safe', '--safe'), ('livepatch', '')]:
        prefix = f'/output/{policy}'
        launch += f'/driver {flag} {objects} > {prefix}.csv 2> {prefix}.log\n'
        for index, name in enumerate(CASES):
            launch += f'mv /output/control-{index}.verifier {prefix}-{name}.verifier\n'
    guest(tmp_path, output, request.config.getoption('--kernel-image'), entry_bounds, launch,
          'loads', timeout_seconds=120, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'loads'/f'{name}.gz').read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    for policy in ('safe', 'livepatch'):
        rows = csv.DictReader(io.StringIO(read(f'{policy}.csv')))
        for (name, (_, _, _, valid)), row in zip(CASES.items(), rows, strict=True):
            log = read(f'{policy}-{name}.verifier')
            reject = policy == 'safe' and not valid
            assert row['object'] == f'/{name}.o' and row['runs'] == '0'
            assert row['loaded'] == ('0' if reject else '1'), (policy, row, log[-1200:])
            assert 'entry_bounds' in log, (policy, name, log[-1200:])
            assert ('tcp_sock' if name == 'tcp' else 'ack_sample') in log, (policy, name, log[-1200:])
            if reject:
                assert row['error'] == '-13'
                assert 'safe policy: access outside verified ack_sample object (size 12)' in log
