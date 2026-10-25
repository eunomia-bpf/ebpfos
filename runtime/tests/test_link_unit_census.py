"""Whole-unit loss accounting, including names that cannot be resolved."""
import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from runtime.link.link_unit_census import compare, main
from runtime.link.link_units import transactions, write


def unit(name, symbols, refusals=(), source_name=None):
    return dict(function=name, source_name=source_name or name, file='source.c', line=1,
                symbols=symbols, refusals=list(refusals), unresolved_native_ranges=0)


class LinkUnitCensus(unittest.TestCase):
    def test_index_reuse_preserves_resolution_and_whole_transaction_failure(self):
        prepared = [unit('helper.1', ['caller'], source_name='helper'),
                    unit('ambiguous.1', ['a'], source_name='ambiguous'),
                    dict(unit('ambiguous.2', ['b'], source_name='ambiguous'), line=2),
                    unit('blocked', ['discarded'], [dict(symbol='discarded', reason='discarded_text')]),
                    unit('reserve', ['reserve'], [dict(symbol='reserve', reason='missing_entry')])]
        selections = [['helper'], ['ambiguous'], ['absent'], ['helper', 'blocked'],
                      ['reserve'], ['helper', 'helper.1'], []]
        for reserve in [False, True]:
            plans = transactions(prepared, selections, reserve_entries=reserve)
            self.assertEqual(plans[0]['symbols'], ['caller'])
            self.assertEqual(plans[1]['refusals'][0]['reason'], 'ambiguous_source_function')
            self.assertEqual(plans[2]['refusals'][0]['reason'], 'unknown_source_function')
            self.assertEqual(plans[3]['symbols'], [])
            self.assertEqual(plans[4]['status'], 'prepared' if reserve else 'blocked')
            self.assertEqual(plans[5]['symbols'], ['caller'])
            self.assertEqual(plans[6], dict(functions=[], symbols=[], refusals=[], status='prepared'))
        rows = compare(prepared, prepared, ['helper', 'ambiguous', 'absent', 'blocked', 'reserve'],
                       reserve_entries=True)
        self.assertEqual([r['change'] for r in rows], ['retained', 'blocked', 'blocked', 'blocked', 'retained'])
        self.assertEqual(rows[0]['after']['symbols'], ['caller'])
        self.assertEqual(rows[1]['after']['refusals'][0]['reason'], 'ambiguous_source_function')
        self.assertEqual(compare(prepared, prepared, ['reserve'])[0]['change'], 'blocked')

    def test_new_discarded_container_is_a_loss_with_no_partial_selection(self):
        before = [unit('helper', ['caller'])]
        after = [unit('helper', ['caller', 'init'], [dict(symbol='init', reason='discarded_text')])]
        row, = compare(before, after, ['helper'])
        self.assertEqual(row['change'], 'lost')
        self.assertEqual(row['after']['symbols'], [])
        self.assertEqual(row['after']['refusals'], [dict(function='helper', symbol='init', reason='discarded_text')])
        recovered, = compare(after, before, ['helper'])
        self.assertEqual(recovered['change'], 'gained')
        self.assertEqual(recovered['after']['symbols'], ['caller'])

    def test_cli_retains_both_cohorts_and_unknown_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            before = dict(entries=[dict(symbol='a', entry_kind='ftrace')], functions=[dict(
                function='helper', source_name='helper', file='source.c', line=1,
                native_copies=['a'], unresolved_native_ranges=0)])
            after = dict(entries=[*before['entries'], dict(symbol='b', entry_kind='ftrace')],
                         functions=[dict(before['functions'][0], native_copies=['a', 'b'])])
            write(root/'before.gz', before)
            write(root/'after.gz', after)
            (root/'old.txt').write_text('helper\nunknown\n')
            (root/'new.txt').write_text('helper\n')
            main(['--before', str(root/'before.gz'), '--after', str(root/'after.gz'),
                  '--cohort', 'old='+str(root/'old.txt'), '--cohort', 'new='+str(root/'new.txt'),
                  '--out', str(root/'out')])
            with gzip.open(root/'out/functions.csv.gz', 'rt') as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]['added_entries'], '1')
            self.assertEqual(rows[1]['reason'], 'unknown_source_function')
            summary = json.loads((root/'out/summary.json').read_text())['cohorts']
            self.assertEqual(summary['old'], dict(names=2, retained=1, blocked=1))
            self.assertEqual(summary['new'], dict(names=1, retained=1))
            with (root/'out/results.csv').open() as stream:
                counts = {(r['cohort'], r['metric']): r['value'] for r in csv.DictReader(stream)}
            self.assertEqual(counts['old', 'lost'], '0')
            self.assertEqual(counts['old', 'after_prepared'], '1')


if __name__ == '__main__':
    unittest.main()
