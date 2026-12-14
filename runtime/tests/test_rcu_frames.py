"""Check RCU depth at static subprogram and synchronous callback boundaries."""
import csv
import gzip
import io
import struct
import subprocess

import pytest
from elftools.elf.elffile import ELFFile

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest

INHERITED = 'safe policy: cannot release an inherited RCU read lock'
UNBALANCED = 'safe policy: unbalanced RCU read lock on subprogram return'
MAIN_EXIT = 'BPF_EXIT instruction in main prog cannot be used inside bpf_rcu_read_lock-ed region'
CASES = {
    'pair': ([], None),
    'nested': (['NESTED'], None),
    'nested-pairs': (['NESTED', 'LOCAL_PAIR'], None),
    'nested-replace': (['NESTED', 'LOCAL_PAIR', 'REPLACE'], INHERITED),
    'branch-pair': (['CONDITIONAL'], None),
    'take': (['TAKE'], INHERITED),
    'replace': (['REPLACE'], INHERITED),
    'branch-replace': (['CONDITIONAL', 'REPLACE'], INHERITED),
    'middle-take': (['MIDDLE', 'TAKE'], INHERITED),
    'leave': (['LEAVE'], UNBALANCED),
    'nested-leave': (['NESTED', 'LEAVE'], UNBALANCED),
    'nested-pair-leave': (['NESTED', 'LOCAL_PAIR', 'LEAVE'], UNBALANCED),
    'callback-pair': (['CALLBACK'], None),
    'callback-replace': (['CALLBACK', 'REPLACE'], INHERITED),
    'callback-leave': (['CALLBACK', 'LEAVE'], UNBALANCED),
    'callback-nested-leave': (['CALLBACK', 'NESTED', 'LEAVE'], UNBALANCED),
    'callback-branch-pair': (['CALLBACK', 'CONDITIONAL'], None),
    'callback-branch-replace': (['CALLBACK', 'CONDITIONAL', 'REPLACE'], INHERITED),
    'callback-nested-pairs': (['CALLBACK', 'NESTED', 'LOCAL_PAIR'], None),
    'callback-nested-replace': (['CALLBACK', 'NESTED', 'LOCAL_PAIR', 'REPLACE'], INHERITED),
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
            rels = [rel for rel in elf.get_section_by_name('.rel.text').iter_relocations()
                    if begin <= rel['r_offset'] < begin + size]
            calls = [symbols.get_symbol(rel['r_info_sym']).name for rel in rels]
            expected = [lock, unlock]
            if 'REPLACE' in flags:
                expected = [unlock, lock]
            elif 'TAKE' in flags:
                expected = [unlock]
            elif 'LEAVE' in flags:
                expected = [lock]
            if 'LOCAL_PAIR' in flags:
                expected = [lock, unlock] + expected
            assert calls == expected, (name, calls)
            if 'CONDITIONAL' in flags:
                # The early return must still bypass both RCU calls in the emitted leaf.
                code = elf.get_section_by_name('.text').data()
                first, last = (rel['r_offset'] for rel in rels)
                branches = struct.iter_unpack('<BBhi', code[begin:first])
                assert any(op in (0x15, 0x55) and imm == 0
                           and last < begin + 8 * (i + 1 + off) < begin + size
                           for i, (op, _, off, imm) in enumerate(branches)), name
            entry = [(rel['r_info_type'], symbols.get_symbol(rel['r_info_sym']))
                     for rel in elf.get_section_by_name('.relsyscall').iter_relocations()]
            kind = 1 if 'CALLBACK' in flags else 10
            assert any(op == kind and sym['st_info']['type'] == 'STT_SECTION'
                       for op, sym in entry), name
            if 'NESTED' in flags or 'LEAVE' in flags or 'CALLBACK' in flags:
                targets = [sym.name or elf.get_section(sym['st_shndx']).name
                           for _, sym in entry]
                # Only a direct call can rely on the leaf opening a section.
                releases = 2 if 'NESTED' in flags else 1
                inherited = releases - int('LEAVE' in flags and 'CALLBACK' not in flags)
                expected_entry = [lock] * inherited + ['.text'] + [unlock] * releases
                assert targets == expected_entry, (name, targets)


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
        for (name, (flags, reason)), row in zip(CASES.items(), rows, strict=True):
            log = read(f'{policy}-{name}.verifier')
            if policy == 'livepatch':
                # A leaked callback section remains open at the caller's final exit.
                reason = MAIN_EXIT if 'CALLBACK' in flags and 'LEAVE' in flags else None
            assert row['object'] == f'/{name}.o' and row['runs'] == '0'
            detail = (policy, name, row, log[-1200:])
            if reason is None:
                assert row['loaded'] == '1' and row['error'] == '0', detail
            else:
                assert row['loaded'] == '0' and row['error'] == '-22', detail
                assert reason in log.splitlines(), detail
