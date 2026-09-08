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


class PerCpuWriteTest(unittest.TestCase):
    @staticmethod
    def fixture(width=8):
        args = fixture(width)
        template = 'mov%s $1, %%gs:$0' % {1:'b',2:'w',4:'l',8:'q'}[width]
        descriptor = args[4]['provider']
        descriptor.update(template=template, signature=f'void(ptr,i{width * 8})',
            constraints='=*m,%s,~{dirflag},~{fpsr},~{flags}' % {1:'qi',2:'ri',4:'ri',8:'re'}[width],
            template_sha256='sha256:' + hashlib.sha256(template.encode()).hexdigest(),
            arguments=[dict(type='ptr',value_kind='dynamic'),
                       dict(type=f'i{width * 8}',value_kind='dynamic')])
        args[0][16:16] = struct.pack('<BBhi',0xbf,0x62,0,0)
        args[1][0]['instruction'] = 3
        return args

    def test_writes_preserve_argument_and_only_rebase_destination(self):
        for width, opcode in ((1,0x73),(2,0x6b),(4,0x63),(8,0x7b)):
            args = self.fixture(width)
            records = percpu_read_lowering.lower_stores(*args)
            self.assertEqual(len(records),1)
            self.assertEqual(struct.unpack_from('<BBhi',args[0],24),(opcode,0x21,0,0))
            self.assertEqual(struct.unpack_from('<BBhi',args[0],16),(0xbf,0x62,0,0))
            self.assertEqual(struct.unpack_from('<i',args[0],12)[0],192)
            self.assertFalse(records[0]['stored_value_substituted'])
            self.assertNotIn('verifier_placeholder_identity',args[1][0])
            self.assertEqual(args[1][0]['binding_kind'],'canonical-percpu-memory-write')

    def test_member_destination_retains_gep(self):
        args = self.fixture(4)
        args[3]['object']['bytes'] = 16
        args[0][16:16] = struct.pack('<BBhi',0x07,1,0,8)
        args[1][0]['instruction'] = 4
        records = percpu_read_lowering.lower_stores(*args)
        self.assertEqual(records[0]['cpu_arena_offset'],200)
        self.assertEqual(struct.unpack_from('<BBhi',args[0],16),(0x07,1,0,8))

    def test_ambiguous_or_observed_destination_is_not_rebased(self):
        for change in ('alias','branch','read','extent','donor','descriptor'):
            args = self.fixture()
            if change == 'alias': struct.pack_into('<BBhi',args[0],16,0xbf,0x12,0,0)
            if change == 'read': struct.pack_into('<BBhi',args[0],16,0x79,0x12,0,0)
            if change == 'branch': args[0].extend(struct.pack('<BBhi',0x05,0,-4,0))
            if change == 'extent': args[3]['object']['bytes'] = 4
            if change == 'donor': args[3]['object']['donor_resource'] = True
            if change == 'descriptor': args[4]['provider']['template_sha256'] = 'wrong'
            before = copy.deepcopy(args)
            self.assertEqual(percpu_read_lowering.lower_stores(*args),[])
            self.assertEqual(args,before)


class PerCpuIncrementTest(unittest.TestCase):
    @staticmethod
    def fixture(width=4, amount=1):
        args = fixture(width)
        template = ('inc' if amount == 1 else 'dec') + ('l' if width == 4 else 'q') + ' %gs:$0'
        args[4]['provider'].update(template=template,signature='void(ptr,ptr)',
            constraints='=*m,*m,~{dirflag},~{fpsr},~{flags}',
            arguments=[dict(type='ptr',value_kind='dynamic') for _ in range(2)],
            template_sha256='sha256:' + hashlib.sha256(template.encode()).hexdigest())
        args[0][16:16] = struct.pack('<BBhi',0x18,0x22,0,1)+struct.pack('<BBhi',0,0,0,64)
        args[1][0]['instruction'] = 4
        args[2].append(dict(args[2][0],instruction=2))
        return args

    def test_increments_preserve_width_and_signed_amount(self):
        for width in (4,8):
            for amount in (-1,1):
                args = self.fixture(width,amount)
                records = percpu_read_lowering.lower_increments(*args)
                self.assertEqual(len(records),1)
                self.assertEqual(struct.unpack_from('<BBhi',args[0],32),
                                 (0xc3 if width == 4 else 0xdb,0x21,0,0))
                self.assertEqual(struct.unpack_from('<i',args[0],20)[0],amount)
                self.assertEqual(struct.unpack_from('<i',args[0],28)[0],0 if amount == 1 else -1)
                self.assertEqual(len(args[2]),1)
                self.assertNotIn('verifier_placeholder_identity',args[1][0])
                self.assertEqual(args[2][0]['arena_offset'],192)

    def test_alias_mismatch_branch_and_unaligned_storage_stay_unresolved(self):
        for case in ('identity','address','branch','unaligned','extent','flags'):
            args = self.fixture()
            if case == 'identity': args[2][1]['provider_id'] = 'other'
            if case == 'address': args[2][1]['arena_offset'] = 128
            if case == 'branch': args[0].extend(struct.pack('<BBhi',0x05,0,-4,0))
            if case == 'unaligned': args[6] = 1
            if case == 'extent': args[3]['object']['bytes'] = 2
            if case == 'flags': args[4]['provider']['signature'] = 'i8(ptr,ptr)'
            before = copy.deepcopy(args)
            self.assertEqual(percpu_read_lowering.lower_increments(*args),[])
            self.assertEqual(args,before)
