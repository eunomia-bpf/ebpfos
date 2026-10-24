import unittest
from report import context, producer, pointer


class IndexProducers(unittest.TestCase):
    message = 'math between trusted_ptr_ pointer and register with unbounded min value is not allowed'

    def run_case(self, lines, failure='r2 += r6', message=None):
        message = message or self.message
        row = dict(id=1, function='probe', verifier_instruction=9, verifier_message=message)
        log = ('\nValidating probe() func#1...\n'
               '1: R1=scalar() R2=trusted_ptr_record(id=1) R10=fp0\n'
               + '\n'.join(lines) + '\n9: (0f) ' + failure + '\n' + message)
        return producer(row, log)

    def test_field_index(self):
        r = self.run_case(['2: (61) r6 = *(u32 *)(r2 +8) ; R6=scalar()'])
        self.assertEqual((r['origin'], r['load_offset'], r['load_bits']), ('memory_load', 8, 32))

    def test_width_changes_are_only_recorded(self):
        r = self.run_case(['2: (61) r4 = *(u32 *)(r2 +8) ; R4=scalar()',
                           '3: (bc) w6 = w4 ; R6=scalar()', '4: (67) r6 <<= 32 ; R6=scalar()'])
        self.assertEqual(r['origin'], 'memory_load')
        self.assertIn('w6 = w4', r['operations'])
        self.assertIn('r6 <<= 32', r['operations'])
        self.assertNotIn('maximum', r)

    def test_commuted_add(self):
        r = self.run_case(['2: (61) r6 = *(u32 *)(r2 +8) ; R6=scalar()'], failure='r6 += r2')
        self.assertEqual(r['origin'], 'memory_load')

    def test_scalar_minus_pointer_is_unresolved(self):
        r = self.run_case(['2: (61) r6 = *(u32 *)(r2 +8) ; R6=scalar()'], failure='r6 -= r2')
        self.assertEqual(r['origin'], 'unresolved_operands')

    def test_pointer_minus_scalar(self):
        r = self.run_case(['2: (61) r6 = *(u32 *)(r2 +8) ; R6=scalar()'], failure='r2 -= r6')
        self.assertEqual(r['origin'], 'memory_load')

    def test_binary_index_definition_is_not_followed(self):
        r = self.run_case(['2: (61) r6 = *(u32 *)(r2 +8) ; R6=scalar()',
                           '3: (0f) r6 += r1 ; R6=scalar()'])
        self.assertEqual(r['origin'], 'other_definition')

    def test_branch_restore(self):
        r = self.run_case(['2: (61) r6 = *(u32 *)(r2 +8) ; R6=scalar()',
                           'from 5 to 9: R2=trusted_ptr_record(id=1) R6=scalar()'])
        self.assertEqual(r['origin'], 'path_restore')

    def test_nested_frame(self):
        self.assertEqual(self.run_case(['caller:', 'callee:'])['origin'], 'nested_frame')

    def test_extent_failure_is_not_index_evidence(self):
        r = self.run_case([], failure='r0 = *(u64 *)(r2 +24)',
                          message='access beyond struct record at off 24 size 8')
        self.assertEqual(r['origin'], 'not_index_arithmetic')

    def test_clobbered_operand(self):
        r = self.run_case(['2: (61) r6 = *(u32 *)(r2 +8) ; R6=scalar()', '3: (85) call foo'])
        self.assertEqual(r['origin'], 'unresolved_operands')

    def test_stack_load_is_not_field_load(self):
        r = self.run_case(['2: (79) r6 = *(u64 *)(r10 -8) ; R6=scalar()'])
        self.assertEqual(r['origin'], 'stack_load')

    def test_incoming_index(self):
        r = self.run_case(['2: (bf) r6 = r1 ; R6=scalar()'])
        self.assertEqual((r['origin'], r['argument']), ('incoming_value', 1))

    def test_precision_history_is_not_an_operand(self):
        r = self.run_case(['2: (61) r6 = *(u32 *)(r2 +8) ; R6=scalar()',
                           '3: (b7) r2 = 0', 'mark_precise: R2=trusted_ptr_record(id=1)'])
        self.assertEqual(r['origin'], 'unresolved_operands')

    def test_wrong_function(self):
        row = dict(function='other', verifier_instruction=9, verifier_message=self.message)
        log = '\nValidating probe() func#1...\n9: (0f) r2 += r6\n' + self.message
        self.assertEqual(context(row, log)['origin'], 'other_validation')

    def test_wrong_pc(self):
        row = dict(function='probe', verifier_instruction=10, verifier_message=self.message)
        log = '\nValidating probe() func#1...\n9: (0f) r2 += r6\n' + self.message
        self.assertEqual(context(row, log)['origin'], 'unmatched_pc')

    def test_map_size_is_not_a_struct_identity(self):
        field = dict(btf_id='1', field='size', type='record', offset='0')
        result = dict(origin='memory_load', base_state='map_value(ks=4,vs=64,imm=0)', load_offset=0)
        self.assertIsNone(pointer.match_field(result, {('record', 0): [field]}))

    def test_variable_offset_cannot_select_one_field(self):
        field = dict(btf_id='1', field='size', type='record', offset='0')
        result = dict(origin='memory_load', base_state='trusted_ptr_record(id=1,var_off=(0x0;0x8))', load_offset=0)
        self.assertIsNone(pointer.match_field(result, {('record', 0): [field]}))


if __name__ == '__main__':
    unittest.main()
