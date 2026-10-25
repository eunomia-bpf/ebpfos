"""The same measured first stop belongs to exactly one compilation phase."""
import copy
import unittest

from open_image_frontier import phase_classes, phase_table


class FrontierPhases(unittest.TestCase):
    def test_compiler_load_and_unchecked_stops_remain_distinct(self):
        rows = [
            dict(compiled=False, compiler_cause='native-boundary: missing binding'),
            dict(compiled=False, compiler_cause='codegen: unsupported argument ABI'),
            dict(compiled=True, admitted=False, verification='verifier_failure',
                 verifier_class='ownership', verifier_message='R1 must be referenced or trusted'),
            dict(compiled=True, admitted=False, verification='link_failure',
                 verifier_class='component_link', verifier_message='unresolved native binding'),
            dict(compiled=True, admitted=True),
        ]
        saved = copy.deepcopy(rows)
        groups = phase_classes(rows)
        self.assertEqual(rows, saved)
        for phase in ['compile', 'compiled load']:
            self.assertEqual(sum(r['functions'] for r in groups if r['phase'] == phase), 2)
        self.assertEqual(sum(r['functions'] for r in groups), 4)
        self.assertIn('compiled load', phase_table(groups))

    def test_empty_phase_and_markdown_cells(self):
        self.assertFalse(any(r['functions'] for r in phase_classes([])))
        self.assertIn('pointer \\| scalar', phase_table([
            dict(phase='compiled load', cause='pointer | scalar', functions=1, owner='V')]))


if __name__ == '__main__':
    unittest.main()
