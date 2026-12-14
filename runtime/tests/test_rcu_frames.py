"""Check RCU depth at static subprogram and synchronous callback boundaries."""
import csv
import gzip
import io
import subprocess

import pytest
from elftools.elf.elffile import ELFFile

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest

INHERITED = 'safe policy: cannot release an inherited RCU read lock'
UNBALANCED = 'safe policy: unbalanced RCU read lock on subprogram return'
CASES = {
    'pair': ([], None),
    'nested': (['NESTED'], None),
    'branch-pair': (['CONDITIONAL'], None),
    'take': (['TAKE'], INHERITED),
    'replace': (['REPLACE'], INHERITED),
    'branch-replace': (['CONDITIONAL', 'REPLACE'], INHERITED),
    'middle-take': (['MIDDLE', 'TAKE'], INHERITED),
    'leave': (['LEAVE'], UNBALANCED),
    'callback-pair': (['CALLBACK'], None),
    'callback-replace': (['CALLBACK', 'REPLACE'], INHERITED),
}


@pytest.fixture(scope='module')
def rcu_frames(tmp_path_factory):
    work = tmp_path_factory.mktemp('rcu-frames')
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
                        ROOT/'runtime/tests/rcu_frames.bpf.c', '-o', obj], check=True)
        files[obj.name] = obj
    return files


def test_rcu_frame_objects(rcu_frames):
    lock, unlock = 'bpf_rcu_read_lock', 'bpf_rcu_read_unlock'
    for name, (flags, _) in CASES.items():
        with rcu_frames[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            symbols = elf.get_section_by_name('.symtab')
            leaf, = symbols.get_symbol_by_name('leaf')
            assert leaf['st_info']['bind'] == 'STB_LOCAL'
            begin, size = leaf['st_value'], leaf['st_size']
            calls = [symbols.get_symbol(rel['r_info_sym']).name
                     for rel in elf.get_section_by_name('.rel.text').iter_relocations()
                     if begin <= rel['r_offset'] < begin + size]
            expected = [lock, unlock]
            if 'REPLACE' in flags:
                expected = [unlock, lock]
            elif 'TAKE' in flags:
                expected = [unlock]
            elif 'LEAVE' in flags:
                expected = [lock]
            assert calls == expected, (name, calls)
            entry = elf.get_section_by_name('.relsyscall')
            assert any(rel['r_info_type'] == (1 if 'CALLBACK' in flags else 10)
                       and symbols.get_symbol(rel['r_info_sym'])['st_info']['type'] == 'STT_SECTION'
                       for rel in entry.iter_relocations()), name


@pytest.mark.guest
def test_rcu_frames(request, tmp_path, rcu_frames):
    output = request.config.getoption('--guest-results')/'rcu-frames'
    output.mkdir(parents=True, exist_ok=True)
    launch = 'set -e\n'
    objects = ' '.join(f'/{name}.o' for name in CASES)
    for policy, flag in [('safe', '--safe'), ('livepatch', '')]:
        launch += f'/driver --sleepable {flag} {objects} > /output/{policy}.csv 2> /output/{policy}.log\n'
        for index, name in enumerate(CASES):
            launch += f'mv /output/control-{index}.verifier /output/{policy}-{name}.verifier\n'
    guest(tmp_path, output, request.config.getoption('--kernel-image'), rcu_frames, launch,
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
                assert row['error'] == '-22' and reason in log, (name, row, log[-1200:])
