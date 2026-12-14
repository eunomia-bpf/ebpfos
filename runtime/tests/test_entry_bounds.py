"""Check record bounds at the TCP pkts_acked operations-table entry."""
import struct

import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import (
    build_contract_objects, build_driver, load_profiles, profile_inputs,
)
from tools.aot.elf import btf_extensions

# Context argument, instruction displacement, byte width, safe verdict.
CASES = {
    'tcp': (0, 0, 4, True),
    'last': (1, 8, 4, True),
    'interior': (1, -8, 4, True),
    'previous': (1, -4, 4, True),
    'before': (1, -4, 4, False),
    'after': (1, 12, 4, False),
    'cross': (1, 8, 8, False),
}

OUTSIDE = 'safe policy: access outside verified ack_sample object (size 12)'
CONTRACTS = {name: ([name.upper()], None if valid else OUTSIDE)
             for name, (_, _, _, valid) in CASES.items()}


@pytest.fixture(scope='module')
def entry_bounds(tmp_path_factory, pytestconfig):
    return build_contract_objects(tmp_path_factory, pytestconfig, 'entry-bounds',
                                  'entry_bounds.bpf.c', CONTRACTS)


def test_entry_bound_objects(entry_bounds):
    for name, (arg, offset, width, _) in CASES.items():
        with entry_bounds[f'{name}.o'].open('rb') as stream:
            elf = ELFFile(stream)
            assert elf.get_section_by_name('.struct_ops') is not None
            section = elf.get_section_index('struct_ops')
            entries = sorted((sym['st_value'], sym.name)
                             for sym in elf.get_section_by_name('.symtab').iter_symbols()
                             if sym['st_shndx'] == section and sym['st_info']['type'] == 'STT_FUNC')
            assert [symbol for _, symbol in entries] == ['entry_init', 'entry_bounds']
            code = elf.get_section(section).data()
            insns = list(struct.iter_unpack('<BBhi', code))
            loads = [(op, off) for op, _, off, _ in insns if op in (0x61, 0x79)]
            assert loads == [(0x79, arg * 8), (0x79 if width == 8 else 0x61, offset)], name
            if name == 'tcp':
                # The local snd_cwnd placeholder is at zero. Require a field
                # offset relocation on its load before testing the kernel type.
                ext = btf_extensions(elf.get_section_by_name('.BTF.ext').data(),
                                     elf.get_section_by_name('.BTF').data())
                (pos, _, access, kind), = [record for label, section, records in ext
                                           if label == 'core' and section == b'struct_ops'.hex()
                                           for record in records]
                assert pos % 8 == 0 and insns[pos // 8][0] == 0x61
                assert (access, kind) == (b'0:0'.hex(), 0)
            if offset < 0:
                # Only an interior pointer can move back within ack_sample.
                adds = [imm for op, _, _, imm in insns if op == 0x07]
                assert adds == ([] if name == 'before' else [8]), name


@pytest.mark.guest
def test_entry_bounds(request, tmp_path, entry_bounds):
    image, output, run = profile_inputs(request, 'entry-bounds')
    driver, _ = build_driver(tmp_path, run)
    files = {**entry_bounds, 'driver': driver}
    for label, flag in [('loads', ''), ('ordinary', ' --plain')]:
        profiles = load_profiles(tmp_path/label, image, output, files,
                                 [('', flag, list(CASES))], label, trusted_control=False)
        check_entry_bounds(profiles)


def check_entry_bounds(profiles):
    for policy, records in profiles.items():
        for name, (row, log) in records.items():
            assert 'entry_bounds' in log, (policy, name, log[-1200:])
            arg = CASES[name][0]
            source, target = ('sock', 'tcp_sock') if name == 'tcp' else ('ack_sample', 'ack_sample')
            assert any(line.startswith(f"func 'pkts_acked' arg{arg} has btf_id ") and
                       line.endswith(f"type STRUCT '{source}'") for line in log.splitlines()), log[-1200:]
            assert f'=trusted_ptr_{target}(' in log, (policy, name, log[-1200:])
            if policy == 'safe' and CONTRACTS[name][1]:
                assert row['loaded'] == '0' and row['error'] == '-13', (name, row, log[-1200:])
                assert OUTSIDE in log, (name, log[-1200:])
            else:
                assert row['loaded'] == '1' and row['error'] == '0', (name, row, log[-1200:])
            # A successful load alone cannot distinguish a field read from a
            # livepatch probe that returns only scalar bits.
            if policy == 'livepatch' and CONTRACTS[name][1]:
                reason = 'at a negative offset' if name == 'before' else 'outside a BTF field view'
                _, marker, result = log.partition('probe-safe scalar read ' + reason)
                assert marker and '=scalar(' in result, (name, log[-1200:])
            else:
                assert 'relies on verifier option A' not in log, (policy, name, log[-1200:])
