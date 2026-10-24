import unittest
from report import producer, match_field, reported_state


class Producers(unittest.TestCase):
    entry = '1: R1=scalar() R2=trusted_ptr_rb_node(id=1) R10=fp0'
    message = "R6 invalid mem access 'scalar'"
    failure = '9: (79) r0 = *(u64 *)(r6 +0)'

    def run_case(self, lines, message=None):
        message = message or self.message
        row = dict(id=1, function='probe', verifier_message=message, verifier_instruction=9)
        log = '\nValidating probe() func#1...\n' + '\n'.join([self.entry, *lines, self.failure]) + '\n' + message
        return producer(row, log)

    def test_incoming_copy(self):
        result = self.run_case(['1: (bf) r6 = r1 ; R6=scalar()'])
        self.assertEqual((result['origin'], result['argument']), ('incoming_value', 1))

    def test_global_scalar_reader(self):
        name = '__wk_btf_' + '__ebpfos_read_64_a8'.encode().hex()
        result = self.run_case(['2: (85) call pc+10', f"Func#2 ('{name}') is global and assumed valid.",
                                '3: (bf) r6 = r0 ; R6=scalar()'])
        self.assertEqual((result['origin'], result['callee']), ('scalar_read_helper', '__ebpfos_read_64_a8'))

    def test_other_call(self):
        result = self.run_case(['2: (85) call some_kfunc#9', '3: (bf) r6 = r0 ; R6=scalar()'])
        self.assertEqual((result['origin'], result['callee']), ('call_result', 'some_kfunc#9'))

    def test_direct_typed_base_load(self):
        result = self.run_case(['2: (79) r6 = *(u64 *)(r2 +0) ; R6=scalar() R2=trusted_ptr_rb_node(id=1)'])
        self.assertEqual(result['origin'], 'memory_load')
        self.assertEqual(result['base_state'], 'trusted_ptr_rb_node(id=1)')

    def test_integer_mask_is_only_recorded(self):
        result = self.run_case(['2: (79) r6 = *(u64 *)(r2 +0) ; R6=scalar()',
                                '3: (57) r6 &= -4 ; R6=scalar()'])
        self.assertEqual(result['origin'], 'memory_load')
        self.assertIn('r6 &= -4', result['operations'])
        self.assertNotIn('read_promotion', result)

    def test_stack_load_is_not_followed(self):
        result = self.run_case(['2: (79) r6 = *(u64 *)(r10 -8) ; R6=scalar()'])
        self.assertEqual(result['origin'], 'stack_load')

    def test_branch_restore_drops_path_definitions(self):
        result = self.run_case(['2: (bf) r6 = r1 ; R6=scalar()', 'from 3 to 9: R6=scalar()'])
        self.assertEqual(result['origin'], 'path_restore')

    def test_nested_frame_is_unresolved(self):
        result = self.run_case(['2: (85) call pc+10', 'caller:', 'callee:', ' frame1: R1=scalar()',
                                '3: (bf) r6 = r1 ; frame1: R6=scalar()'])
        self.assertEqual(result['origin'], 'nested_frame')

    def test_register_arithmetic_has_multiple_inputs(self):
        result = self.run_case(['2: (bf) r6 = r1 ; R6=scalar()', '3: (0f) r6 += r2 ; R6=scalar()'])
        self.assertEqual(result['origin'], 'other_definition')

    def test_word_copy_does_not_restore_pointer_origin(self):
        self.assertEqual(self.run_case(['2: (bc) w6 = w1 ; R6=scalar()'])['origin'], 'other_definition')

    def test_integer_constant(self):
        self.assertEqual(self.run_case(['2: (b7) r6 = 4096 ; R6=4096'])['origin'], 'integer_constant')

    def test_missing_log_context(self):
        row = dict(id=1, function='probe', verifier_message=self.message, verifier_instruction=9)
        self.assertEqual(producer(row, self.entry + '\n' + self.failure + '\n' + self.message)['origin'], 'missing_validation')

    def test_clobber_invalidates_reported_base_state(self):
        lines = [self.entry, '2: (b7) r2 = 0', '3: (79) r6 = *(u64 *)(r2 +0)']
        self.assertEqual(reported_state(lines, 2, 2), '')

    def test_precision_history_is_not_current_state(self):
        lines = ['mark_precise: parent R2=trusted_ptr_rb_node(id=1)', '3: (79) r6 = *(u64 *)(r2 +0)']
        self.assertEqual(reported_state(lines, 1, 2), '')

    def test_field_match_needs_unique_fixed_coordinates(self):
        result = dict(origin='memory_load', base_state='trusted_ptr_rb_node(id=1,off=8)', load_offset=-8)
        field = dict(btf_id='1', field='parent', type='rb_node', offset='0')
        self.assertEqual(match_field(result, {('rb_node', 0): [field]}), field)
        self.assertIsNone(match_field(result, {('rb_node', 0): [field, dict(field, btf_id='2')]}))
        result['base_state'] = 'trusted_ptr_rb_node(id=1,var_off=(0x0;0xff))'
        self.assertIsNone(match_field(result, {('rb_node', 0): [field]}))


if __name__ == '__main__':
    unittest.main()
