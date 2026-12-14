"""Load field callbacks and resolved providers under both admission policies."""
import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import build_contract_objects, run_contracts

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
    return build_contract_objects(work, 'typed_calls.bpf.c', CASES)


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
    profiles = run_contracts(request, tmp_path, 'typed-calls', typed_calls, CASES, sleepable=True)
    safe = profiles['safe']
    for route in ('direct', 'indirect'):
        row, log = safe[f'{route}-long']
        assert row['error'] == '-22' and 'invalid read from stack' in log, (route, row, log[-1200:])
        row, log = safe[f'{route}-readonly']
        assert row['error'] == '-13' and 'write into map forbidden' in log, (route, row, log[-1200:])
