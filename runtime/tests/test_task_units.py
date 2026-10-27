"""Task source units require all callers and both changed providers."""
import unittest

from runtime.process.task_units import prepare


def image(*, symbols=('syscall', 'old1', 'old2', 'new1', 'new2'), definitions=(), unresolved=0):
    return dict(functions=[dict(function='helper', source_name='helper', file='/a.c', line=10,
        native_copies=list(symbols), native_definitions=list(definitions),
        unresolved_native_ranges=unresolved)], entries=[dict(symbol=symbol,
        entry_kind='missing_entry' if symbol.startswith('new') else 'reserved_instruction')
        for symbol in symbols])


class TaskUnits(unittest.TestCase):
    def test_complete_inline_unit_needs_no_global_provider_nops(self):
        row = prepare(image(), ['helper'], ['syscall new1 new2', 'syscall old1 old2'])
        self.assertEqual(row['status'], 'prepared')
        self.assertEqual(row['roots'], ['syscall'])
        self.assertEqual(len(row['containing_bodies']), 5)

    def test_missing_resident_mapping_refuses(self):
        row = prepare(image(), ['helper'], ['syscall new1 new2'])
        self.assertEqual(row['status'], 'blocked')
        self.assertIn('unmapped_or_ambiguous_task_body', [r['reason'] for r in row['refusals']])

    def test_changed_provider_must_contain_the_source_unit(self):
        row = prepare(image(symbols=('syscall', 'old1', 'old2', 'new1')), ['helper'],
                      ['syscall new1 new2', 'syscall old1 old2'])
        self.assertEqual(row['status'], 'blocked')
        self.assertIn('target_omits_changed_source', [r['reason'] for r in row['refusals']])

    def test_out_of_line_entry_cannot_be_relabelled_as_a_provider(self):
        row = prepare(image(symbols=('syscall', 'helper', 'new1', 'new2'), definitions=('helper',)),
                      ['helper'], ['syscall new1 new2', 'syscall helper old2'])
        self.assertIn('out_of_line_internal_entry', [r['reason'] for r in row['refusals']])

    def test_unresolved_native_ranges_and_ambiguous_mapping_refuse(self):
        row = prepare(image(unresolved=1), ['helper'],
                      ['syscall new1 new2', 'syscall old1 old2', 'other old1 x'])
        reasons = {r['reason'] for r in row['refusals']}
        self.assertIn('unresolved_native_range', reasons)
        self.assertIn('unmapped_or_ambiguous_task_body', reasons)


if __name__ == '__main__':
    unittest.main()
