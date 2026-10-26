import copy
import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from scope_rank import Pending, compare, measure


def packed(path, data, lines=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = ''.join(json.dumps(row)+'\n' for row in data) if lines else json.dumps(data)
    path.write_bytes(gzip.compress(text.encode()))


def fixture(root, baseline=None, originals=None):
    baseline = baseline or {
        1: dict(id=1, function='old', compiled=True, admitted=True, closure_complete=True),
        2: dict(id=2, function='new', compiled=True, admitted=False, closure_complete=False),
        3: dict(id=3, function='helper', compiled=True, admitted=False, closure_complete=False)}
    originals = set(baseline) if originals is None and len(baseline) != 3 else originals
    if originals is None:
        originals = {1, 2}
    source = root/'source'; source.mkdir()
    packed(source/'summary.json.gz', dict(measured=len(originals), denominator=len(originals), diagnostic=False))
    packed(source/'per-function.jsonl.gz', [r for i, r in baseline.items() if i in originals], True)
    packed(source/'auxiliary-functions.jsonl.gz', [r for i, r in baseline.items() if i not in originals], True)
    with (source/'functions.tsv.gz').open('wb') as raw:
        with gzip.open(raw, 'wt') as stream:
            writer = csv.DictWriter(stream, ['id', 'function', 'callees', 'native_callees', 'indirect'], delimiter='\t')
            writer.writeheader()
            for row in baseline.values():
                writer.writerow(dict(id=row['id'], function=row['function'], callees='', native_callees='', indirect=0))
    options = {}
    for option in 'ABC':
        directory = root/option; options[option] = str(directory)
        packed(directory/'identity.json.gz', dict(baseline=str(source)))
        after = copy.deepcopy(baseline)
        if len(baseline) == 3:
            # A gains an original and helper but loses the old original.
            # B gains only the original. Both have net gain one.
            if option == 'A':
                after[1].update(admitted=False, closure_complete=False)
                after[3].update(admitted=True, closure_complete=True)
            if option in 'AB':
                after[2].update(admitted=True, closure_complete=True)
        packed(directory/'outcomes.jsonl.gz', list(after.values()), True)
        result = compare(baseline, after, originals, option)
        summaries = [dict(scope=r['scope'], functions=r['functions'], before_compiled=r['before_compiled'],
            compiled=r['compiled'], before_own_admitted=r['own_before'], own_admitted=r['own_after'],
            own_gains=r['own_gains'], own_losses=r['own_losses'], before_closure=r['closure_before'],
            closure=r['closure_after']) for r in result[:2]]
        packed(directory/'summary.json.gz', dict(option=option, whole_image_admission_gain_measured=True,
                                               summaries=summaries))
    table = root/'D.csv'
    with table.open('w') as stream:
        writer = csv.DictWriter(stream, ['id', 'function', 'same_verifier_input'])
        writer.writeheader()
        for row in baseline.values():
            if row['compiled']:
                writer.writerow(dict(id=row['id'], function=row['function'], same_verifier_input=True))
    frozen = root/'frozen.json.gz'
    packed(frozen, dict(old=[r['function'] for r in baseline.values()], new=[baseline[min(baseline)]['function']]))
    return dict(source=str(source), options=options, D_input_tables=[str(table)], frozen=str(frozen))


class ScopeRanking(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir='/var/tmp')
        self.root = Path(self.directory.name)
        self.config = fixture(self.root)

    def tearDown(self):
        self.directory.cleanup()

    def test_helpers_and_losses_contribute_and_equal_gains_share_rank(self):
        result, frozen = measure(self.config)
        totals = {r['option']: r for r in result if r['scope'] == 'all'}
        self.assertEqual((totals['A']['own_gains'], totals['A']['own_losses']), (2, 1))
        self.assertEqual((totals['B']['own_gains'], totals['B']['own_losses']), (1, 0))
        self.assertEqual([totals[o]['gain_rank'] for o in 'ABCD'], [1, 1, 2, 2])
        self.assertEqual(totals['D']['own_net_gain'], 0)
        self.assertEqual(frozen, dict(old=3, new=1))
        self.assertTrue(all(not r['default_enabled'] and not r['final_tiers_recorded'] for r in result))

    def test_partial_option_does_not_produce_a_ranking(self):
        packed(self.root/'B/summary.json.gz', dict(option='B', whole_image_admission_gain_measured=False))
        with self.assertRaises(Pending): measure(self.config)

    def test_missing_helper_is_not_a_whole_image(self):
        path = self.root/'C/outcomes.jsonl.gz'
        rows = [json.loads(line) for line in gzip.open(path, 'rt')]
        packed(path, rows[:-1], True)
        with self.assertRaisesRegex(ValueError, 'inventory'): measure(self.config)

    def test_d_requires_every_identical_compiled_input(self):
        table = self.root/'D.csv'
        table.write_text(table.read_text().replace('3,helper,True\n', ''))
        with self.assertRaisesRegex(ValueError, 'compiled body'): measure(self.config)

    def test_summary_and_named_outcomes_must_agree(self):
        path = self.root/'A/summary.json.gz'
        saved = json.loads(gzip.decompress(path.read_bytes()))
        saved['summaries'][0]['own_admitted'] += 1
        packed(path, saved)
        with self.assertRaisesRegex(ValueError, 'named rows'): measure(self.config)

    def test_different_baseline_cannot_be_joined(self):
        packed(self.root/'B/identity.json.gz', dict(baseline=str(self.root/'other')))
        with self.assertRaisesRegex(ValueError, 'different baseline'): measure(self.config)


if __name__ == '__main__':
    unittest.main()
