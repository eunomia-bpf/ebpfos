"""A whole-module input handoff must retain failed bodies and required omissions."""
import gzip
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from zipfile import ZipFile

from module_inputs import capture


class ModuleInputs(unittest.TestCase):
    def test_failed_own_body_stays_in_complete_required_set_after_retirement(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            (raw / 'units').mkdir()
            for index, body in [(1, b'admitted final unit'), (2, b'rejected final unit')]:
                (raw / f'units/{index}.bc.gz').write_bytes(gzip.compress(body))
            rows = [dict(function='safe', id=1, compiled=True, admitted=True),
                    dict(function='writer_refused', id=2, compiled=True, admitted=False)]
            records, counts = capture(raw, rows, {'safe', 'writer_refused'})
            self.assertTrue(counts['complete_input_set'])
            self.assertEqual((counts['required'], counts['retained'], counts['own_body_admitted']), (2, 2, 1))
            self.assertFalse(counts['whole_module_link_attempted'])
            shutil.rmtree(raw / 'units')
            self.assertEqual(capture(raw, rows, {'safe', 'writer_refused'})[0], records)
            with ZipFile(raw / 'module-sources.zip') as archive:
                self.assertEqual(gzip.decompress(archive.read('units/2.bc.gz')), b'rejected final unit')

    def test_uncompiled_and_missing_are_explicit_without_substitute_bodies(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            rows = [dict(function='uncompiled', id=1, compiled=False, compiler_cause='indirect call'),
                    dict(function='compiled_missing', id=2, compiled=True)]
            records, counts = capture(raw, rows, {'uncompiled', 'compiled_missing'})
            self.assertEqual((counts['not_compiled'], counts['missing_compiled_inputs'], counts['retained']), (1, 1, 0))
            self.assertFalse(counts['complete_input_set'])
            with ZipFile(raw / 'module-sources.zip') as archive:
                self.assertEqual(archive.namelist(), ['manifest.json'])
            with self.assertRaisesRegex(ValueError, 'required module originals absent'):
                capture(raw, rows, {'uncompiled', 'compiled_missing', 'omitted_original'})

    def test_same_id_cannot_recover_a_different_function(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            (raw / 'units').mkdir()
            (raw / 'units/1.bc.gz').write_bytes(gzip.compress(b'first'))
            capture(raw, [dict(function='first', id=1, compiled=True)], {'first'})
            shutil.rmtree(raw / 'units')
            records, counts = capture(raw, [dict(function='second', id=1, compiled=True)], {'second'})
            self.assertEqual(counts['missing_compiled_inputs'], 1)
            self.assertEqual(records[0]['status'], 'missing')

    def test_native_body_is_not_a_compiled_module_original(self):
        with tempfile.TemporaryDirectory() as directory:
            records, counts = capture(Path(directory), [dict(function='native', id=1,
                compiled=False, admitted=True, closure_complete=True, native_entry='native')], {'native'})
            self.assertEqual((counts['compiled'], counts['own_body_admitted'], counts['closure_complete']), (0, 0, 0))
            self.assertEqual(records[0]['status'], 'not_compiled')


if __name__ == '__main__':
    unittest.main()
