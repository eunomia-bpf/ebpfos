import copy
import hashlib
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import percpu_read_lowering


def fixture(width=8):
    template = 'mov%s %%gs:${1:a}, $0' % {1:'b', 2:'w', 4:'l', 8:'q'}[width]
    descriptor = dict(abi='direct', signature=f'i{width * 8}(ptr)', qualifiers='',
        arguments=[dict(type='ptr', value_kind='dynamic')], template=template,
        constraints='=r,i,~{dirflag},~{fpsr},~{flags}', descriptor_identity='descriptor',
        template_sha256='sha256:' + hashlib.sha256(template.encode()).hexdigest())
    program = bytearray(struct.pack('<BBhi', 0x18, 0x21, 0, 1) +
        struct.pack('<BBhi', 0, 0, 0, 64) + struct.pack('<BBhi', 0x85, 0x10, 0, 20) +
        struct.pack('<BBhi', 0x79, 0x00, 16, 0) + struct.pack('<BBhi', 0x95, 0, 0, 0))
    calls = [dict(instruction=2, provider_id='provider', provider_kind='verified-koperation-leaf',
        descriptor_identities=['descriptor'], verifier_placeholder_identity='invented-root',
        publication_requires_hash_bound_native_emit=True)]
    addresses = [dict(instruction=0, provider_id='object', provider_addend=0,
        arena_offset=64, arena_slot=1, binding_kind='upstream-map-value-relocation')]
    symbols = {'object': dict(id='object', bytes=8, section='.data..percpu.hot', donor_resource=False)}
    return [program, calls, addresses, symbols, {'provider': descriptor}, 2, 128, 4096]


class PerCpuReadTest(unittest.TestCase):
    def test_read_retains_value_and_specializes_only_storage(self):
        for width, opcode in ((1,0x71), (2,0x69), (4,0x61), (8,0x79)):
            args = fixture(width)
            original_use = bytes(args[0][24:])
            records = percpu_read_lowering.lower(*args)
            self.assertEqual(len(records), 1)
            self.assertEqual(struct.unpack_from('<BBhi', args[0], 16), (opcode,0x10,0,0))
            self.assertEqual(struct.unpack_from('<i', args[0], 12)[0], 192)
            self.assertEqual(bytes(args[0][24:]), original_use)
            self.assertNotIn('verifier_placeholder_identity', args[1][0])
            self.assertEqual(args[1][0]['loaded_value_classification'], 'scalar')
            self.assertFalse(records[0]['loaded_value_substituted'])

    def test_ambiguous_input_or_authority_is_not_lowered(self):
        for case in ('donor', 'ordinary', 'extent', 'cpu_extent', 'descriptor', 'branch'):
            args = fixture()
            if case == 'donor': args[3]['object']['donor_resource'] = True
            if case == 'ordinary': args[3]['object']['section'] = '.data'
            if case == 'extent': args[2][0]['provider_addend'] = 4
            if case == 'cpu_extent': args[6] = 4096
            if case == 'descriptor': args[4]['provider']['template_sha256'] = 'wrong'
            if case == 'branch': args[0].extend(struct.pack('<BBhi', 0x05,0,-4,0))
            before = copy.deepcopy(args)
            self.assertEqual(percpu_read_lowering.lower(*args), [])
            self.assertEqual(args, before)
