"""Compare named admissions across both historical and current CSV formats."""
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('wk_verdicts', Path(__file__).with_name('wk-verdicts.py'))
verdicts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verdicts)


class VerdictComparison(unittest.TestCase):
    def test_consecutive_extracts_preserve_named_gains_and_losses(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            assembly = {'functions': [
                {'function': 'lost', 'status': 'lifted'},
                {'function': 'gained', 'status': 'lifted'},
                {'function': 'unchanged', 'status': 'lifted'},
                {'function': 'alias', 'status': 'assembly alias'},
            ]}
            checked = [
                {'function': 'lost', 'compiled': True, 'own_body_verdict': 'rejected'},
                {'function': 'gained', 'compiled': True, 'own_body_verdict': 'admitted'},
                {'function': 'unchanged', 'compiled': True, 'own_body_verdict': 'admitted'},
                # An alias's auxiliary row is not an independent body admission.
                {'function': 'alias', 'compiled': True, 'own_body_verdict': 'admitted'},
            ]
            with gzip.open(run / 'assembly-report.json.gz', 'wt') as stream:
                json.dump(assembly, stream)
            with gzip.open(run / 'auxiliary-functions.jsonl.gz', 'wt') as stream:
                for row in checked:
                    stream.write(json.dumps(row) + '\n')
            previous = run / 'legacy.csv'
            with previous.open('w', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(['kind', 'function', 'own_body_verdict'])
                writer.writerows([
                    ['body', 'lost', 'admitted'],
                    ['body', 'gained', 'rejected'],
                    ['body', 'unchanged', 'admitted'],
                    ['total', 'not_a_body', 'admitted'],
                ])
            first = run / 'first.csv'
            delta = verdicts.extract(run, previous, first)
            self.assertEqual(delta['admission_gains'], ['gained'])
            self.assertEqual(delta['admission_losses'], ['lost'])
            self.assertEqual(delta['counts']['admitted'], 2)
            second = run / 'second.csv'
            repeated = verdicts.extract(run, first, second)
            self.assertEqual(repeated['admission_gains'], [])
            self.assertEqual(repeated['admission_losses'], [])
            with second.open(newline='') as stream:
                rows = {row['function']: row for row in csv.DictReader(stream)}
            self.assertEqual(rows['lost']['previous_own_body_verdict'], 'rejected')
            self.assertEqual(rows['gained']['previous_own_body_verdict'], 'admitted')
            self.assertEqual(rows['alias']['own_body_verdict'], 'assembly alias')
            checked[0]['own_body_verdict'] = 'admitted'
            checked[1]['own_body_verdict'] = 'rejected'
            with gzip.open(run / 'auxiliary-functions.jsonl.gz', 'wt') as stream:
                for row in checked:
                    stream.write(json.dumps(row) + '\n')
            changed = verdicts.extract(run, second, run / 'third.csv')
            self.assertEqual(changed['admission_gains'], ['lost'])
            self.assertEqual(changed['admission_losses'], ['gained'])


if __name__ == '__main__':
    unittest.main()
