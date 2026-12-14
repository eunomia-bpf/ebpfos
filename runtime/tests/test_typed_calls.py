"""Load field callbacks and resolved providers under both admission policies."""
import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import build_contract_objects, run_contracts
from tools.kvm_guest import case_option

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


def typed_cases(typed_calls, *, boundary):
    # The image policy is an explicit test input. Never infer it from
    # whether the verifier happened to reject a particular call.
    cases = {}
    for name, (flags, reason) in CASES.items():
        with typed_calls[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            ops = elf.get_section_by_name('syscall').data()[::8]
            field = 'PROVIDER' not in flags
            indirect = field or 'INDIRECT' in flags
            assert ops.count(0x8d) == int(indirect), name
            # A resolved provider keeps its argument contract on either route.
            # Only the mutable field lacks a verified target identity.
            if boundary and field:
                index = ops.index(0x8d)
                reason = f'safe policy: func#0 insn {index} verified -> unverified: <indirect>'
            cases[name] = (flags, reason)
            if field:
                assert b'restart_block' in elf.get_section_by_name('.BTF').data()
                continue
            symbol = '_copy_to_user' if 'READ_SOURCE' in flags else 'copy_from_kernel_nofault'
            symbols = elf.get_section_by_name('.symtab')
            relocations = {(symbols.get_symbol(rel['r_info_sym']).name, rel['r_info_type'])
                           for rel in elf.get_section_by_name('.relsyscall').iter_relocations()}
            assert (symbol, 1 if indirect else 10) in relocations, (name, relocations)
    return cases


def test_typed_call_objects(typed_calls):
    assert typed_cases(typed_calls, boundary=False) == CASES
    boundary = typed_cases(typed_calls, boundary=True)
    changed = {name for name in CASES if boundary[name] != CASES[name]}
    assert changed == {'field', 'unguarded', 'null', 'wrong-type'}


@pytest.mark.guest
def test_typed_calls(request, tmp_path, typed_calls):
    boundary = case_option(request, '--expect-verified-boundary', flag=True)
    cases = typed_cases(typed_calls, boundary=boundary)
    profiles = run_contracts(request, tmp_path, 'typed-calls', typed_calls, cases, sleepable=True)
    for name, (row, log) in profiles['safe'].items():
        flags, reason = cases[name]
        sites = [line.rstrip() for line in log.splitlines() if 'verified -> unverified:' in line]
        if boundary and 'PROVIDER' not in flags:
            assert row['error'] == '-13', (name, row)
            assert sites in ([reason], [reason + ' <unresolved>']), (name, sites)
            continue
        assert not sites, (name, sites)
        if 'OVER' in flags:
            assert row['error'] == '-22' and 'invalid read from stack' in log, (name, row, log[-1200:])
        elif reason:
            assert row['error'] == '-13', (name, row, log[-1200:])
            if 'READONLY' in flags:
                assert 'write into map forbidden' in log, (name, row, log[-1200:])


RESULT_ARGS = {
    'nullable': (['NULLABLE'], POINTER),
    'reuse': (['REUSE'], POINTER),
    'wrong-release': (['WRONG_TYPE'], POINTER),
}


@pytest.fixture(scope='module')
def result_args(tmp_path_factory):
    work = tmp_path_factory.mktemp('native-result-args')
    return build_contract_objects(work, 'native_result_args.bpf.c', RESULT_ARGS)


def test_result_arg_objects(result_args):
    for name, callee in [('nullable', 'iput'), ('reuse', 'igrab'), ('wrong-release', 'dput')]:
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
    profiles = run_contracts(request, tmp_path, 'native-result-args', result_args,
                             RESULT_ARGS, sleepable=False)
    for name, (row, log) in profiles['safe'].items():
        # Earlier liveness dumps also list instructions that never ran
        # through the argument check. Count only the verification trace.
        trace = log.split('\n0: ', 1)[-1]
        callee = {'nullable': 'iput', 'reuse': 'igrab', 'wrong-release': 'dput'}[name]
        call = f'call {callee}#'
        assert row['error'] == '-13', (name, row, log[-1200:])
        assert trace.count(call) == 1 + (name == 'reuse'), (name, trace[-1200:])
        assert POINTER in trace.rsplit(call, 1)[1], (name, trace[-1200:])
