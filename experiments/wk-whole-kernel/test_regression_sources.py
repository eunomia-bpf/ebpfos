import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from regression_sources import capture


class RegressionInputs(unittest.TestCase):
    def setup_inputs(self, directory):
        root = Path(directory)
        raw, previous = root/'current', root/'previous'
        (raw/'units').mkdir(parents=True)
        previous.mkdir()
        return raw, previous

    def test_failed_input_survives_unit_retirement_without_admission_credit(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, previous = self.setup_inputs(directory)
            unit = raw/'units/7.bc.gz'
            unit.write_bytes(gzip.compress(b'actual retained typed input fixture'))
            rows = [dict(id=7, function='lost', compiled=True, admitted=False)]
            prior = [dict(function='lost', admitted=True)]
            records, summary = capture(raw, previous, rows, prior)
            expected = hashlib.sha256(b'actual retained typed input fixture').hexdigest()
            self.assertEqual(records[0]['ir_sha256'], expected)
            self.assertEqual(records[0]['previous_retained_status'], 'unavailable')
            self.assertEqual(summary['admission_credit'], 0)
            self.assertFalse(rows[0]['admitted'])
            unit.unlink()
            replay, replay_summary = capture(raw, previous, rows, prior)
            self.assertEqual(replay, records)
            self.assertEqual(replay_summary['retained'], 1)
            with ZipFile(raw/'regression-typed-inputs.zip') as archive:
                self.assertEqual(gzip.decompress(archive.read('units/7.bc.gz')),
                                 b'actual retained typed input fixture')

    def test_prebody_regression_is_kept_even_without_a_previous_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, previous = self.setup_inputs(directory)
            (raw/'units/8.bc.gz').write_bytes(gzip.compress(b'prebody fixture'))
            rows = [dict(id=8, function='blocked', compiled=True, admitted=False)]
            records, summary = capture(raw, previous, rows,
                [dict(function='blocked', admitted=False)], {'blocked'})
            self.assertEqual(records[0]['triggers'], 'earlier first stop')
            self.assertEqual(summary['lost_own_admissions'], 0)
            self.assertEqual(summary['retained'], 1)

    def test_missing_failed_input_stays_missing_and_does_not_use_prior_source(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, previous = self.setup_inputs(directory)
            with ZipFile(previous/'admitted-sources.zip', 'w') as archive:
                archive.writestr('manifest.json', json.dumps([
                    dict(function='lost', status='retained', ir_sha256='prior source hash')]))
            records, summary = capture(raw, previous,
                [dict(id=9, function='lost', compiled=False, admitted=False)],
                [dict(function='lost', admitted=True)])
            self.assertEqual(records[0]['status'], 'missing')
            self.assertEqual(records[0]['ir_sha256'], '')
            self.assertEqual(records[0]['previous_retained_admitted_ir_sha256'], 'prior source hash')
            self.assertEqual(summary['missing'], 1)

    def test_no_regression_does_not_archive_an_unrelated_unit(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, previous = self.setup_inputs(directory)
            (raw/'units/10.bc.gz').write_bytes(gzip.compress(b'unrelated fixture'))
            records, summary = capture(raw, previous,
                [dict(id=10, function='same', compiled=True, admitted=True)],
                [dict(function='same', admitted=True)])
            self.assertEqual(records, [])
            self.assertEqual(summary['selected'], 0)
            with ZipFile(raw/'regression-typed-inputs.zip') as archive:
                self.assertEqual(archive.namelist(), ['manifest.json'])


if __name__ == '__main__':
    unittest.main()
