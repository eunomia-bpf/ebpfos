"""An observed containing caller does not establish an inlined helper's entry."""
import gzip
from pathlib import Path
import tempfile
import unittest

from runtime.measure.native_coverage import evidence, observed


def unit(name, definitions, copies, source=None):
    return dict(function=name, source_name=source or name, native_definitions=definitions,
                native_copies=copies, file='/build/source/kernel/fork.c')


class NativeCoverage(unittest.TestCase):
    def test_containing_body_is_not_an_observed_helper_definition(self):
        rows, ranking = evidence([unit('caller', ['caller'], ['caller']),
            unit('inlined', [], ['caller']), unit('private', ['private'], ['private', 'caller']),
            unit('unseen', ['unseen'], ['unseen'])],
            ['caller', 'inlined', 'private', 'unseen', 'missing'], {'caller'})
        status = {row[0]: row[1] for row in rows}
        self.assertEqual(status, dict(caller='own_native_body_observed',
            inlined='only_containing_body_observed', private='only_containing_body_observed',
            unseen='no_retained_body_entry', missing='unresolved_source_unit'))
        self.assertEqual(sum(ranking.values()), 4)

    def test_ambiguous_source_names_do_not_borrow_a_native_body(self):
        rows, _ = evidence([unit('first', ['caller'], ['caller'], 'helper'),
                            unit('second', [], ['caller'], 'helper')], ['helper'], {'caller'})
        self.assertEqual(rows, [['helper', 'unresolved_source_unit', 0, 0]])

    def test_source_name_resolves_one_unit(self):
        rows, _ = evidence([unit('source:/a.c:1:helper', ['entry'], ['entry'], 'helper')],
                           ['helper'], {'entry'})
        self.assertEqual(rows, [['helper', 'own_native_body_observed', 1, 1]])

    def test_only_exact_aliases_in_replacement_generations_count(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as temporary:
            directory = Path(temporary)
            def trace(generation, lines):
                (directory/('executed-generation-'+str(generation)+'.trace.gz')).write_bytes(
                    gzip.compress(lines.encode()))
            trace(0, 'task-1 [000] 1.0: alias_original <- caller\n')
            trace(1, '# comment\ntask-1 [000] 1.0: alias_one <- caller\n'
                     'task-1 [000] 1.0: alias_one_suffix <- caller\n')
            trace(2, 'task-1 [000] 1.0: alias_two <- caller\n')
            result = observed(directory, {'alias_original':'p0', 'alias_one':'p1', 'alias_two':'p2'},
                              {'p0':'original_only', 'p1':'first', 'p2':'second'})
            self.assertEqual(result, {'first', 'second'})


if __name__ == '__main__':
    unittest.main()
