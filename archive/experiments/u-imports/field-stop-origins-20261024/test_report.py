#!/usr/bin/env python3
import unittest
from report import trace


class Origins(unittest.TestCase):
    message = "R6 invalid mem access 'trusted_ptr_or_null_'"
    entry = '1: R1=trusted_ptr_or_null_cell(id=1) R10=fp0'
    copy = '1: (bf) r6 = r1 ; R6=trusted_ptr_or_null_cell(id=1)'
    failure = '2: (79) r0 = *(u64 *)(r6 +0)'

    def check(self, lines, expected, message=None, pc=2, name='probe'):
        message = message or self.message
        log = '\nValidating ' + name + '() func#1...\n' + '\n'.join(lines) + '\n' + message + '\n'
        result = trace(dict(id=1, function='probe', verifier_message=message, verifier_instruction=pc), log)
        self.assertEqual(result['origin'], expected)
        return result

    def test_incoming(self):
        result = self.check([self.entry, self.copy, self.failure], 'incoming_argument')
        self.assertEqual(result['argument'], 1)

    def test_field_pointer_has_new_identity(self):
        self.check([self.entry, '1: (79) r6 = *(u64 *)(r1 +8) ; R6=trusted_ptr_or_null_cell(id=2)',
                    self.failure], 'non_entry_pointer')

    def test_no_identity(self):
        self.check([self.entry, '1: (bf) r6 = r1 ; R6=trusted_ptr_or_null_cell()', self.failure],
                   'unresolved_identity')

    def test_clobbered_register(self):
        self.check([self.entry, self.copy, '3: (b7) r6 = 0', self.failure], 'unresolved_identity')

    def test_clobbered_call_argument(self):
        self.check([self.entry, '1: (85) call pc+3', '2: (79) r0 = *(u64 *)(r1 +0)'],
                   'unresolved_identity', message="R1 invalid mem access 'trusted_ptr_or_null_'")

    def test_failed_call_uses_pre_state(self):
        self.check([self.entry, '2: (85) call some_kfunc#1'], 'incoming_argument',
                   message='Possibly NULL pointer passed to trusted arg0')

    def test_path_restoration_clears_stale_registers(self):
        self.check([self.entry, self.copy, 'from 3 to 2: R10=fp0', self.failure], 'unresolved_identity')

    def test_precision_history_does_not_restore_state(self):
        self.check([self.entry, 'mark_precise: parent state R6=trusted_ptr_or_null_cell(id=1)',
                    self.failure], 'unresolved_identity')

    def test_pc_and_function_must_match(self):
        self.check([self.entry, self.copy, self.failure], 'unmatched_pc', pc=3)
        self.check([self.entry, self.copy, self.failure], 'other_validation', name='other')

    def test_missing_initial_state(self):
        self.check([self.copy, self.failure], 'non_entry_pointer')

    def test_encoded_own_body(self):
        self.check([self.entry, self.copy, self.failure], 'incoming_argument', name='__wk_btf_70726f6265')

    def test_nested_frame_cannot_reuse_the_entry_identity(self):
        self.check([self.entry, '1: (85) call pc+10', 'caller:', 'callee:',
                    ' frame1: R1=trusted_ptr_or_null_cell(id=1)', self.copy, self.failure],
                   'nested_frame')

    def test_topological_listing_is_not_executed_state(self):
        row = dict(id=1, function='probe', verifier_message=self.message, verifier_instruction=2)
        self.assertEqual(trace(row, self.entry + '\n' + self.copy + '\n' + self.failure + '\n' + self.message)['origin'],
                         'missing_validation')


if __name__ == '__main__':
    unittest.main()
