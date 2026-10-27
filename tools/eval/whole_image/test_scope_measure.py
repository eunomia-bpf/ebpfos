import copy
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from scope_measure import preparation_retry_resume, restore_compiler_states


class PreparationRetryResume(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir='/var/tmp')
        self.raw = Path(self.directory.name)
        self.rows = {1: dict(compiled=True, verification='pending'),
                     2: dict(compiled=True, verification='ready'),
                     3: dict(compiled=True, verification='link_failure'),
                     4: dict(compiled=False, verification='pending')}

    def tearDown(self):
        self.directory.cleanup()

    def archive(self, indices):
        path = self.raw/'preparation-retries/pass/failures.json.gz'
        path.parent.mkdir(parents=True)
        path.write_bytes(gzip.compress(json.dumps({i: dict(rc=124) for i in indices}).encode()))

    def test_pending_retries_resume_and_terminal_outcomes_are_unchanged(self):
        self.archive([1, 2, 3])
        before = copy.deepcopy(self.rows)
        result = preparation_retry_resume(self.raw, self.rows, self.rows)
        self.assertEqual(result, dict(recorded_ids=[1, 2, 3], pending_ids=[1],
            completed_retry_members=2, additional_retry_pass=False))
        self.assertEqual(self.rows, before)

    def test_without_a_recorded_pass_resumption_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'recorded retry pass'):
            preparation_retry_resume(self.raw, self.rows, self.rows)

    def test_an_unfinished_first_pass_cannot_skip_its_retry(self):
        self.archive([2, 3])
        with self.assertRaisesRegex(ValueError, 'unfinished first-pass'):
            preparation_retry_resume(self.raw, self.rows, self.rows)

    def test_finished_retries_do_not_receive_another_attempt(self):
        self.archive([1, 2, 3])
        self.rows[1]['verification'] = 'link_failure'
        result = preparation_retry_resume(self.raw, self.rows, self.rows)
        self.assertEqual(result['pending_ids'], [])
        self.assertEqual(result['completed_retry_members'], 3)


class ScopeCompilerStates(unittest.TestCase):
    def before(self, compiled=True):
        return dict(id=7, function='body', compiled=compiled,
                    compiler_stage='compiled' if compiled else 'types', input_ir_hash='before',
                    compiler_message='' if compiled else 'LLVM ERROR: old failure',
                    compiler_cause=None if compiled else 'types: LLVM ERROR: old failure',
                    compiler_diagnostic=None if compiled else 'LLVM ERROR: old failure',
                    instructions=185 if compiled else None)

    def project(self, before, outcome, digest='after'):
        rows = {7: dict(before, admitted=True, rc=-13,
                        own_body_evidence=dict(load_id=11, verdict='admitted'),
                        verifier_scope_options=['C'])}
        entry = dict(id='7', function='body', C_SHA256=digest)
        saved_before, saved_outcome = copy.deepcopy(before), copy.deepcopy(outcome)
        verdicts = {k: copy.deepcopy(rows[7][k]) for k in
                    ['admitted', 'rc', 'own_body_evidence', 'verifier_scope_options']}
        restore_compiler_states(rows, {7: before}, [entry], 'C', lambda _: outcome)
        self.assertEqual(before, saved_before)
        self.assertEqual(outcome, saved_outcome)
        self.assertEqual({k: rows[7][k] for k in verdicts}, verdicts)
        return rows[7]

    def test_new_success_clears_before_failure(self):
        row = self.project(self.before(False), dict(compiled=True, stage='compiled', diagnostic=''))
        self.assertEqual((row['compiled'], row['compiler_message'], row['compiler_cause'],
                          row['compiler_diagnostic'], row['input_ir_hash']),
                         (True, '', None, None, 'after'))

    def test_new_failure_keeps_actual_stack_diagnostic(self):
        text = ('kernel/events/hw_breakpoint.c:777:7: in function body i32 (ptr): '
                'Looks like the BPF stack limit is exceeded.')
        row = self.project(self.before(), dict(compiled=False, stage='codegen', diagnostic=text))
        self.assertEqual(row['compiler_cause'], 'codegen: BPF stack limit exceeded')
        self.assertEqual(row['compiler_diagnostic'], 'BPF stack limit exceeded')
        self.assertIn('stack limit is exceeded', row['compiler_message'])
        self.assertIsNone(row['instructions'])

    def test_reused_failure_keeps_saved_normalized_cause(self):
        before = self.before(False)
        before.update(compiler_stage='assembly-requirements',
                      compiler_message='unlowered x86 assembly: segmented opcode=MOV32rm',
                      compiler_cause='assembly: typed CPU/context storage binding required',
                      compiler_diagnostic='segmented opcode=MOV32rm')
        row = self.project(before, dict(compiled=False, stage='assembly-requirements',
            diagnostic='', reused_from='saved-input', input_SHA256='before'), 'before')
        for key in ['compiler_message', 'compiler_cause', 'compiler_diagnostic']:
            self.assertEqual(row[key], before[key])

    def test_changed_input_cannot_borrow_before_diagnostic(self):
        row = self.project(self.before(False), dict(compiled=False, stage='codegen',
            diagnostic='', reused_from='saved-input', input_SHA256='after'))
        self.assertEqual(row['compiler_message'], '')
        self.assertNotEqual(row['compiler_cause'], self.before(False)['compiler_cause'])

    def test_unchanged_input_retains_known_instruction_count(self):
        row = self.project(self.before(), dict(compiled=True, stage='compiled', diagnostic=''), 'before')
        self.assertEqual(row['instructions'], 185)

    def test_changed_input_does_not_borrow_before_instruction_count(self):
        row = self.project(self.before(), dict(compiled=True, stage='compiled', diagnostic=''))
        self.assertIsNone(row['instructions'])


if __name__ == '__main__':
    unittest.main()
