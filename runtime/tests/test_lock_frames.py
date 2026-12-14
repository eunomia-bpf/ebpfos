"""Check lock ownership across native and map spin lock call frames."""
import csv
import gzip
import io
import struct
import subprocess

import pytest
from elftools.elf.elffile import ELFFile

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest

INHERITED = 'safe policy: cannot release an inherited lock'
UNBALANCED = 'safe policy: returning with a local lock'
DIFFERENT = 'bpf_spin_unlock of different lock'
CASES = {
    'keep': ([], None),
    'local': (['LOCAL'], None),
    'take': (['TAKE'], INHERITED),
    'middle': (['MIDDLE', 'TAKE'], INHERITED),
    'replace': (['REPLACE'], INHERITED),
    'leave': (['LEAVE'], UNBALANCED),
}
SPIN_CASES = {**CASES, 'different': (['LOCAL', 'DIFFERENT'], DIFFERENT)}
MUTEX_CASES = {}
for prefix, flags in [('plain', []), ('io', ['IO'])]:
    MUTEX_CASES[prefix + '-pair'] = (flags, None)
    MUTEX_CASES[prefix + '-leak'] = (flags + ['LEAK'], 'cannot be used inside bpf_spin_lock-ed region')
    MUTEX_CASES[prefix + '-other'] = (flags + ['DIFFERENT'], 'mutex_unlock without a matching acquire')
MUTEX_CASES.update({f'indirect-{name}': (flags + ['INDIRECT'], reason)
                    for name, (flags, reason) in MUTEX_CASES.items()})

KINDS = {
    'native': ('lock_frames.bpf.c', [], '--sleepable', CASES),
    'spin': ('lock_frames.bpf.c', ['SPIN'], '', SPIN_CASES),
    'mutex': ('mutex_pairs.bpf.c', [], '--sleepable', MUTEX_CASES),
}


@pytest.fixture(scope='module')
def lock_frames(tmp_path_factory):
    work = tmp_path_factory.mktemp('lock-frames')
    library = libbpf()
    includes = ['-I' + str(library.parent), '-I' + str(library.parent.parent/'uapi'),
                '-I' + str(ROOT/'kernel/tools/lib'),
                '-I' + str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    files = {'driver': work/'driver'}
    subprocess.run(['cc', '-O2', '-static', *includes, ROOT/'runtime/tests/native_call_check.c',
                    library, '-lelf', '-lz', '-lzstd', '-o', files['driver']], check=True)
    for kind, (source, flags, _, cases) in KINDS.items():
        for name, (defines, _) in cases.items():
            obj = work/f'{kind}-{name}.o'
            subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes,
                            *['-D' + flag for flag in flags + defines], '-c',
                            ROOT/'runtime/tests'/source, '-o', obj], check=True)
            files[obj.name] = obj
    return files


def test_mutex_objects(lock_frames):
    section = 'component.s/mutex_pairs'
    for name, (flags, _) in MUTEX_CASES.items():
        with lock_frames[f'mutex-{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            symbols = elf.get_section_by_name('.symtab')
            calls = [(symbols.get_symbol(rel['r_info_sym']).name, rel['r_info_type'])
                     for rel in elf.get_section_by_name('.rel' + section).iter_relocations()]
            expected = ['mutex_lock_io' if 'IO' in flags else 'mutex_lock']
            if 'LEAK' not in flags:
                expected.append('mutex_unlock')
            indirect = 'INDIRECT' in flags
            assert calls == [(target, 1 if indirect else 10) for target in expected], (name, calls)
            ops = elf.get_section_by_name(section).data()[::8]
            assert ops.count(0x8d) == (len(expected) if indirect else 0), name
            assert ops.count(0x85) == (0 if indirect else len(expected)), name


@pytest.mark.parametrize('kind', ['native', 'spin'])
def test_lock_frame_objects(lock_frames, kind):
    entry = 'tc' if kind == 'spin' else 'syscall'
    lock, unlock = ('console_lock', 'console_unlock') if kind == 'native' else (93, 94)
    expected = {'keep': [], 'local': [lock, unlock], 'take': [unlock], 'middle': [unlock],
                'replace': [unlock, lock], 'leave': [lock], 'different': [lock, unlock]}
    for name in KINDS[kind][-1]:
        with lock_frames[f'{kind}-{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            assert elf.get_section_by_name(entry) is not None, name
            symbols = elf.get_section_by_name('.symtab')
            if name == 'different':
                targets = [symbols.get_symbol(rel['r_info_sym']).name
                           for rel in elf.get_section_by_name('.rel.text').iter_relocations()]
                assert targets == ['guard', 'other']
            leaf, = symbols.get_symbol_by_name('leaf')
            assert leaf['st_info']['bind'] == 'STB_LOCAL'
            start = leaf['st_value']
            end = start + leaf['st_size']
            if kind == 'native':
                rels = elf.get_section_by_name('.rel.text')
                calls = [symbols.get_symbol(rel['r_info_sym']).name
                         for rel in rels.iter_relocations() if start <= rel['r_offset'] < end] if rels else []
            else:
                code = elf.get_section_by_name('.text').data()[start:end]
                calls = [imm for op, regs, _, imm in struct.iter_unpack('<BBhi', code)
                         if op == 0x85 and regs == 0]
            assert calls == expected[name], (name, calls)


@pytest.mark.guest
def test_lock_frames(request, tmp_path, lock_frames):
    output = request.config.getoption('--guest-results')/'lock-frames'
    output.mkdir(parents=True, exist_ok=True)
    launch = 'set -e\n'
    for policy, flag in [('safe', '--safe'), ('livepatch', '')]:
        for kind, (_, _, extra, cases) in KINDS.items():
            prefix = f'/output/{policy}-{kind}'
            objects = ' '.join(f'/{kind}-{name}.o' for name in cases)
            launch += f'/driver {flag} {extra} {objects} > {prefix}.csv 2> {prefix}.log\n'
            for index, name in enumerate(cases):
                launch += f'mv /output/control-{index}.verifier {prefix}-{name}.verifier\n'
    guest(tmp_path, output, request.config.getoption('--kernel-image'), lock_frames, launch,
          'loads', timeout_seconds=120, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'loads'/f'{name}.gz').read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    for policy in ('safe', 'livepatch'):
        for kind, (_, _, _, cases) in KINDS.items():
            rows = csv.DictReader(io.StringIO(read(f'{policy}-{kind}.csv')))
            for (name, (_, reason)), row in zip(cases.items(), rows, strict=True):
                log = read(f'{policy}-{kind}-{name}.verifier')
                reject = reason == DIFFERENT or (policy == 'safe' and reason is not None)
                assert row['object'] == f'/{kind}-{name}.o' and row['runs'] == '0'
                assert row['loaded'] == ('0' if reject else '1'), (policy, row, log[-1200:])
                if reject:
                    assert row['error'] == '-22' and reason in log, (row, log[-1200:])
                    assert (DIFFERENT in log) == (reason == DIFFERENT)
