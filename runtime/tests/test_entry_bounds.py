"""Check record bounds at the TCP pkts_acked operations-table entry."""
import struct

import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import build_contract_objects, run_contracts

# Context argument, instruction displacement, byte width, safe verdict.
CASES = {
    'tcp': (0, 0, 4, True),
    'last': (1, 8, 4, True),
    'interior': (1, -8, 4, True),
    'before': (1, -4, 4, False),
    'after': (1, 12, 4, False),
    'cross': (1, 8, 8, False),
}

OUTSIDE = 'safe policy: access outside verified ack_sample object (size 12)'
CONTRACTS = {name: ([name.upper()], None if valid else OUTSIDE)
             for name, (_, _, _, valid) in CASES.items()}


@pytest.fixture(scope='module')
def entry_bounds(tmp_path_factory):
    work = tmp_path_factory.mktemp('entry-bounds')
    return build_contract_objects(work, 'entry_bounds.bpf.c', CONTRACTS)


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
    profiles = run_contracts(request, tmp_path, 'entry-bounds', entry_bounds,
                             CONTRACTS, sleepable=False)
    for policy, records in profiles.items():
        for name, (row, log) in records.items():
            assert 'entry_bounds' in log, (policy, name, log[-1200:])
            assert ('tcp_sock' if name == 'tcp' else 'ack_sample') in log, (policy, name, log[-1200:])
            if policy == 'safe' and CONTRACTS[name][1]:
                assert row['error'] == '-13', (name, row, log[-1200:])
