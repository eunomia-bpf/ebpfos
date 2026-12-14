"""Load field callbacks and resolved providers under both admission policies."""
import struct

import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import (
    build_contract_objects, check_inode_argument, contract_modes, run_contracts,
)

POINTER = 'safe policy: incompatible native pointer arg#0'
SOURCE = 'safe policy: incompatible native pointer arg#1'
FIELD = 'safe policy: func#0 insn {index} verified -> unverified: <indirect>'
CASES = {
    'field': ([], FIELD),
    'unguarded': (['UNGUARDED'], FIELD),
    'null': (['NULL_DATA'], FIELD),
    'wrong-type': (['WRONG_TYPE'], FIELD),
}
for route, flags in [('direct', ['PROVIDER']), ('indirect', ['PROVIDER', 'INDIRECT'])]:
    prefix = '' if route == 'direct' else 'indirect-'
    for label, extra in [('read-source', []), ('read-suffix', ['INTERIOR'])]:
        source = flags + ['READ_SOURCE'] + extra
        CASES[prefix + label] = (source, None)
        CASES[prefix + label + '-long'] = (source + ['OVER'], SOURCE)
    for label, extra, reason in [
        ('exact', [], None), ('empty', ['EMPTY'], None), ('null', ['NULL_DATA'], POINTER),
        ('long', ['OVER'], POINTER), ('readonly', ['READONLY'], POINTER),
    ]:
        CASES[f'{route}-{label}'] = (flags + extra, reason)


@pytest.fixture(scope='module')
def typed_calls(tmp_path_factory, pytestconfig):
    return build_contract_objects(tmp_path_factory, pytestconfig, 'typed-calls',
                                  'typed_calls.bpf.c', CASES)


def typed_cases(typed_calls):
    cases = CASES.copy()
    for name, (flags, reason) in CASES.items():
        with typed_calls[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            code = elf.get_section_by_name('syscall').data()
            ops = code[::8]
            field = 'PROVIDER' not in flags
            indirect = field or 'INDIRECT' in flags
            assert ops.count(0x8d) == int(indirect), name
            # A resolved provider keeps its argument contract on either route.
            # Only the mutable field lacks a verified target identity.
            if field:
                assert b'restart_block' in elf.get_section_by_name('.BTF').data()
                cases[name] = (flags, reason.format(index=ops.index(0x8d)))
                continue
            symbol = '_copy_to_user' if 'READ_SOURCE' in flags else 'copy_from_kernel_nofault'
            symbols = elf.get_section_by_name('.symtab')
            relocations = {(symbols.get_symbol(rel['r_info_sym']).name, rel['r_info_type'])
                           for rel in elf.get_section_by_name('.relsyscall').iter_relocations()}
            assert (symbol, 1 if indirect else 10) in relocations, (name, relocations)
            if 'READ_SOURCE' in flags or 'READONLY' in flags:
                assert ('data', 1) in relocations, (name, relocations)
                data, = symbols.get_symbol_by_name('data')
                assert data['st_shndx'] == elf.get_section_index('.rodata'), name
            if 'READ_SOURCE' in flags:
                assert data['st_size'] == elf.get_section_by_name('.rodata')['sh_size'] == 8
                offset = 4 if 'INTERIOR' in flags else 0
                # The suffix moves the source in R2, independently of the count in R3.
                insns = list(struct.iter_unpack('<BBhi', code))
                adds = [imm for op, reg, _, imm in insns if op == 0x07 and reg == 2]
                assert adds == ([offset] if offset else []), name
                lengths = [imm for op, reg, _, imm in insns if op in (0xb4, 0xb7) and reg == 3]
                assert lengths == [8 - offset + int('OVER' in flags)], (name, lengths)
    return cases


def test_typed_call_objects(typed_calls):
    cases = typed_cases(typed_calls)
    changed = {name for name in CASES if cases[name] != CASES[name]}
    assert changed == {'field', 'unguarded', 'null', 'wrong-type'}


@pytest.mark.guest
def test_typed_calls(request, tmp_path, typed_calls):
    cases = typed_cases(typed_calls)
    profiles = run_contracts(request, tmp_path, 'typed-calls', typed_calls, cases, sleepable=True)
    for name, (row, log) in profiles['safe'].items():
        flags, reason = cases[name]
        sites = [line.rstrip() for line in log.splitlines() if 'verified -> unverified:' in line]
        if 'PROVIDER' not in flags:
            assert row['error'] == '-13', (name, row)
            assert sites in ([reason], [reason + ' <unresolved>']), (name, sites)
            continue
        assert not sites, (name, sites)
        if 'READ_SOURCE' in flags:
            assert any('R2=map_value(' in line and '.rodata' in line
                       for line in log.splitlines()), (name, log[-1200:])
            if reason:
                offset = 4 if 'INTERIOR' in flags else 0
                detail = f'invalid access to map value, value_size=8 off={offset} size={9 - offset}'
                assert row['error'] == '-13' and detail in log, (name, row, log[-1200:])
        elif 'OVER' in flags:
            assert row['error'] == '-22' and 'invalid read from stack' in log, (name, row, log[-1200:])
        elif reason:
            assert row['error'] == '-13', (name, row, log[-1200:])
            if 'READONLY' in flags:
                assert 'write into map forbidden' in log, (name, row, log[-1200:])


RESULT_ARGS = {
    'checked': ([], 'iput'),
    'nullable': (['NULLABLE'], 'iput'),
    'reuse': (['REUSE'], 'igrab'),
    'wrong-release': (['WRONG_TYPE'], 'dput'),
}


@pytest.fixture(scope='module')
def result_args(tmp_path_factory, pytestconfig):
    return build_contract_objects(tmp_path_factory, pytestconfig, 'native-result-args',
                                  'native_result_args.bpf.c', RESULT_ARGS)


def test_result_arg_objects(result_args):
    for name, (_, callee) in RESULT_ARGS.items():
        with result_args[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            section = 'tp_btf/writeback_dirty_inode'
            symbols = elf.get_section_by_name('.symtab')
            calls = [(rel['r_offset'], symbols.get_symbol(rel['r_info_sym']).name)
                     for rel in elf.get_section_by_name('.rel' + section).iter_relocations()
                     if rel['r_info_type'] == 10]
            assert [symbol for _, symbol in calls] == ['igrab', callee], (name, calls)
            ops = elf.get_section_by_name(section).data()[calls[0][0]+8:calls[1][0]:8]
            assert any(op in (0x15, 0x55) for op in ops) == (name != 'nullable'), name


@pytest.mark.guest
def test_native_result_args(request, tmp_path, result_args):
    for profiles in contract_modes(request, tmp_path, 'native-result-args', result_args):
        for name, (_, callee) in RESULT_ARGS.items():
            live, _ = profiles['livepatch'][name]
            assert live['loaded'] == '1' and live['error'] == '0', live
            row, log = profiles['safe'][name]
            assert row['loaded'] == '0' and row['error'] == '-13', (name, row, log[-1200:])
            assert "func 'writeback_dirty_inode' arg0 has btf_id " in log, log[-1200:]
            after = check_inode_argument(log, callee, nullable=name == 'nullable')
            if name == 'checked':
                # The guarded release passes the pointer check, but this
                # tracepoint cannot call a sleepable function.
                assert POINTER not in after, after
                assert 'sleepable native call iput in non-sleepable prog' in after, after
            else:
                assert POINTER in after, (name, after)
