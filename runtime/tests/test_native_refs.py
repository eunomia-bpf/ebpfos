"""Native reference pairs must balance on every safe exit."""
import csv
import gzip
import io
import re
import struct

import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import (
    build_contract_objects, build_driver, check_inode_argument, profile_inputs,
)
from tools.kvm_guest import guest

LEAK = 'Unreleased native refcount dget_parent acquired at insn'
UNMATCHED = 'without a matching reference to this object'
INCOMPATIBLE = 'safe policy: incompatible native pointer arg#0'
GET, PUT = 'dget_parent', 'dput'
CASES = {
    'parent': ([], [GET, PUT], None),
    'indirect-get': (['INDIRECT_GET'], [GET, PUT], None),
    'indirect-put': (['INDIRECT_PUT'], [GET, PUT], None),
    'indirect-pair': (['INDIRECT_GET', 'INDIRECT_PUT'], [GET, PUT], None),
    'indirect-leak': (['INDIRECT_GET', 'LEAK'], [GET], LEAK),
    'indirect-object': (['INDIRECT_PUT', 'WRONG_OBJECT'], [GET, PUT], f'dput {UNMATCHED}'),
    'inode': (['INODE'], ['igrab', 'iput'], None),
    'file': (['FILE_REF'], ['get_file', 'fput'], None),
    'two': (['TWO'], [GET, GET, PUT, PUT], None),
    'two-reverse': (['TWO', 'REVERSE'], [GET, GET, PUT, PUT], None),
    'nested-pair': (['NESTED'], [GET, PUT], None),
    'partial': (['TWO', 'PARTIAL'], [GET, GET, PUT], LEAK),
    'partial-reverse': (['TWO', 'REVERSE', 'PARTIAL'], [GET, GET, PUT], LEAK),
    'leak': (['LEAK'], [GET], LEAK),
    'conditional': (['CONDITIONAL'], [GET, PUT], LEAK),
    'nested': (['NESTED', 'LEAK'], [GET], LEAK),
    'unmatched': (['UNMATCHED'], [PUT], f'dput {UNMATCHED}'),
    'double': (['DOUBLE_PUT'], [GET, PUT, PUT], INCOMPATIBLE),
    'object': (['WRONG_OBJECT'], [GET, PUT], f'dput {UNMATCHED}'),
    'family': (['WRONG_FAMILY'], [GET, 'iput'], INCOMPATIBLE),
}


@pytest.fixture(scope='module')
def native_refs(tmp_path_factory, pytestconfig):
    return build_contract_objects(tmp_path_factory, pytestconfig, 'native-refs',
                                  'native_refs.bpf.c', CASES)


def test_native_ref_objects(native_refs):
    for name, (flags, expected, _) in CASES.items():
        with native_refs[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            symbols = elf.get_section_by_name('.symtab')
            program = 'component.s/native_refs'
            btf = elf.get_section_by_name('.BTF').data()
            assert b'arg:trusted\0' in btf and b'bpf:stack-args:0:0:0:8\0' in btf, name
            section = '.text' if 'NESTED' in flags else program
            if 'NESTED' in flags:
                entry = elf.get_section_by_name('.rel' + program)
                assert any(rel['r_info_type'] == 10 and
                           symbols.get_symbol(rel['r_info_sym'])['st_shndx'] == elf.get_section_index('.text')
                           for rel in entry.iter_relocations()), name
            rels = elf.get_section_by_name('.rel' + section)
            targets = [(symbols.get_symbol(rel['r_info_sym']).name, rel['r_info_type'])
                       for rel in rels.iter_relocations()]
            indirect = {GET: 'INDIRECT_GET' in flags, PUT: 'INDIRECT_PUT' in flags}
            assert targets == [(fn, 1 if indirect.get(fn) else 10) for fn in expected], (name, targets)
            # An indirect relocation identifies the symbol load, not the call.
            code = elf.get_section_by_name(section).data()
            calls = [(i, op) for i, op in enumerate(code[::8]) if op in (0x85, 0x8d)]
            assert [op for _, op in calls] == [0x8d if indirect.get(fn) else 0x85
                                               for fn in expected], (name, calls)
            if 'TWO' in flags:
                # Only the second result needs a null check after both acquisitions.
                # In reverse order that check must skip the first release.
                start, end = calls[1][0] + 1, calls[2][0]
                branches = struct.iter_unpack('<BBhi', code[start*8:end*8])
                guarded = any(op == 0x15 and imm == 0 and start + i + 1 + off > end
                              for i, (op, _, off, imm) in enumerate(branches))
                assert guarded == ('REVERSE' in flags), name
            if expected == [GET, PUT] or name in ('inode', 'file'):
                code = code[(calls[0][0]+1)*8:calls[1][0]*8]
                assert any(op in (0x15, 0x55) and imm == 0
                           for op, _, _, imm in struct.iter_unpack('<BBhi', code)), name


@pytest.mark.guest
def test_native_refs(request, tmp_path, native_refs):
    image, output, run = profile_inputs(request, 'native-refs')
    driver, _ = build_driver(tmp_path, run)
    objects = ' '.join(f'/{name}.o' for name in CASES)
    launch = 'set -e\n'
    for policy, flag in [('safe', '--safe'), ('livepatch', '')]:
        prefix = f'/output/{policy}'
        launch += f'/driver {flag} {objects} > {prefix}.csv 2> {prefix}.log\n'
        for index, name in enumerate(CASES):
            launch += f'mv /output/control-{index}.verifier {prefix}-{name}.verifier\n'
    guest(tmp_path/'guest', output, image, {**native_refs, 'driver': driver}, launch,
          'loads', timeout_seconds=120, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'loads'/f'{name}.gz').read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    for policy in ('safe', 'livepatch'):
        rows = csv.DictReader(io.StringIO(read(f'{policy}.csv')))
        for (name, (flags, calls, reason)), row in zip(CASES.items(), rows, strict=True):
            log = read(f'{policy}-{name}.verifier')
            reject = policy == 'safe' and reason is not None
            assert row['object'] == f'/{name}.o' and row['runs'] == '0'
            assert row['loaded'] == ('0' if reject else '1'), (policy, row, log[-1200:])
            if not reject:
                assert row['error'] == '0', row
                if policy == 'safe' and name == 'inode':
                    # The same guarded release is valid at a sleepable entry.
                    check_inode_argument(log, 'iput', nullable=False)
            elif reason == INCOMPATIBLE:
                # Typed calls reject the invalidated alias or wrong type at
                # the final release, before the pairing check runs.
                assert row['error'] == '-13', (row, log[-1200:])
                release = f'call {calls[-1]}#'
                trace = log.split('\n0: ', 1)[-1]
                assert trace.count(release) == calls.count(calls[-1]), (row, log[-1200:])
                assert reason in trace.rsplit(release, 1)[1], (row, log[-1200:])
            else:
                assert row['error'] == '-22' and reason in log, (row, log[-1200:])
                if 'PARTIAL' in flags:
                    # Both references come from the same object and call target.
                    first, second = re.findall(r'^(\d+): \(85\) call dget_parent#', log, re.MULTILINE)
                    leaked = first if 'REVERSE' in flags else second
                    assert f'{LEAK} {leaked}' in log.splitlines(), (name, log[-1200:])
