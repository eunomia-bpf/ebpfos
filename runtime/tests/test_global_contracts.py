"""Check independent global argument contracts against each call site."""
import struct

import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import build_contract_objects, run_contracts

REJECTION = 'safe policy: unsatisfied argument contract for consume arg#0'
SECOND_CALLS = {
    'second-empty': ('&data', 0, None),
    'second-null': ('0', 0, REJECTION),
    'second-exact': ('&data', 8, None),
    'second-long': ('&data', 9, REJECTION),
}
CASES = {
    'fixed': (['FIXED'], None),
    'fixed-null': (['FIXED', 'NULL_INPUT'], REJECTION),
    'exact': ([], None),
    'null': (['NULL_INPUT'], REJECTION),
    'self-count': (['SELF_COUNT'], 'arg#0 has invalid count contract'),
    'at-max': (['LIMIT="8"'], None),
    'over-max': (['LIMIT="7"'], 'safe policy: unsatisfied argument contract for consume arg#2'),
    'long': (['OVERSIZED'], REJECTION),
    'writable': (['WRITABLE'], None),
    'forward': (['FORWARD'], None),
    'different-count': (['FORWARD', 'REPLACE_COUNT'], REJECTION),
    'readonly': (['FORWARD', 'WRITABLE'], REJECTION),
}
for name, (pointer, size, reason) in SECOND_CALLS.items():
    CASES[name] = ([f'SECOND_DATA={pointer}', f'SECOND_BYTES={size}'], reason)


@pytest.fixture(scope='module')
def contracts(tmp_path_factory, pytestconfig):
    return build_contract_objects(tmp_path_factory, pytestconfig, 'global-contracts',
                                  'global_contracts.bpf.c', CASES)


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
            assert targets.count('consume') == (2 if name in SECOND_CALLS else 1)
            assert set(targets) == ({'consume', 'relay'} if 'FORWARD' in defines else {'consume'})
            if name in SECOND_CALLS:
                # The non-adjacent byte count is the third argument on both calls.
                code = elf.get_section_by_name('syscall').data()
                lengths = [imm for op, regs, _, imm in struct.iter_unpack('<BBhi', code)
                           if op in (0xb4, 0xb7) and regs == 3]
                assert lengths == [8, SECOND_CALLS[name][1]], (name, lengths)


@pytest.mark.guest
def test_global_contracts(request, tmp_path, contracts):
    profiles = run_contracts(request, tmp_path, 'global-contracts', contracts, CASES, sleepable=False)
    for policy, records in profiles.items():
        for name, (row, log) in records.items():
            _, reason = CASES[name]
            summary = "('consume') is global and assumed valid"
            if policy == 'safe' and reason:
                assert row['error'] == '-13', (name, row)
                if name == 'different-count':
                    assert 'incompatible forwarded buffer' in log, log[-1200:]
                if name in SECOND_CALLS:
                    assert log.partition(reason)[0].count(summary) == 1, log[-1200:]
                if name in ('long', 'second-long'):
                    assert 'invalid read from stack' in log, log[-1200:]
            elif name == 'self-count':
                assert "('consume') in caller context" in log, log[-1200:]
            elif name in SECOND_CALLS:
                assert log.count(summary) == 2, (name, log[-1200:])
            else:
                assert summary in log, (name, log[-1200:])
