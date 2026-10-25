"""Authority transport preserves original bytes and independent unit names."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from terminal_authority import declarations, publish_counts, supplement


HEADER = b'function\tbtf_id\toffset\tsize\n'


class Emitter:
    def __init__(self, emissions, fail=None):
        self.emissions, self.fail, self.calls = emissions, fail, []

    def image_btf(self):
        return Path('/unused-host-fixture-btf')

    def cached_command(self, kind, argv, log, inputs, outputs, timeout):
        index = int(inputs['unit'].parent.name)
        self.calls.append(index)
        self.asserted_source = inputs['unit'].read_bytes()
        for path in outputs.values():
            path.write_bytes(HEADER)
        outputs['fields'].write_bytes(HEADER+self.emissions[index])
        return (1, 'observed metadata-tool failure') if index == self.fail else (0, '')


class TerminalAuthority(unittest.TestCase):
    def setup_run(self, directory, original, indices):
        build, raw = Path(directory)/'build', Path(directory)/'raw'
        build.mkdir(); (raw/'units').mkdir(parents=True)
        (raw/'field-authority.tsv.gz').write_bytes(gzip.compress(HEADER+original))
        for index in indices:
            (raw/'units'/f'{index}.bc.gz').write_bytes(gzip.compress(b'actual-derived-input-fixture'))
        return build, raw

    def test_preserves_existing_row_order_and_excludes_other_unit_names(self):
        with tempfile.TemporaryDirectory() as directory:
            original = b'untouched\t4\t32\t8\nuntouched\t4\t8\t8\n'
            build, raw = self.setup_run(directory, original, [1])
            runner = Emitter({1:b'root\t9\t0\t8\nprivate_helper\t10\t0\t8\n'})
            rows = [dict(id=1, function='root', compiled=True)]
            summary = supplement(runner, build, raw, rows)
            body = gzip.decompress((raw/'field-authority.tsv.gz').read_bytes())
            self.assertEqual(body, HEADER+original+b'root\t9\t0\t8\n')
            self.assertEqual(summary['other_function_rows_omitted'], 1)
            self.assertEqual(summary['added_rows'], 1)
            self.assertEqual(supplement(runner, build, raw, rows), summary)
            self.assertEqual(gzip.decompress((raw/'field-authority.tsv.gz').read_bytes()), body)
            self.assertTrue((raw/'units/1.bc.gz').is_file())
            self.assertFalse((build/'terminal-authority').exists())

    def test_failed_scan_does_not_publish_partial_authority(self):
        with tempfile.TemporaryDirectory() as directory:
            original = b'existing\t4\t0\t8\n'
            build, raw = self.setup_run(directory, original, [1, 2])
            runner = Emitter({1:b'first\t9\t0\t8\n',2:b'second\t10\t0\t8\n'}, fail=2)
            with self.assertRaisesRegex(RuntimeError, 'metadata-tool failure'):
                supplement(runner, build, raw,
                    [dict(id=1,function='first',compiled=True),dict(id=2,function='second',compiled=True)], jobs=2)
            self.assertEqual(gzip.decompress((raw/'field-authority.tsv.gz').read_bytes()), HEADER+original)
            self.assertFalse((raw/'terminal-field-authority.json.gz').exists())

    def test_native_and_uncompiled_rows_supply_no_terminal_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            build, raw = self.setup_run(directory, b'', [1])
            runner = Emitter({1:b'root\t9\t0\t8\n'})
            rows = [dict(id=1,function='root',compiled=True),
                    dict(id=2,function='failed',compiled=False),
                    dict(id=3,function='native',compiled=True,native_entry='native')]
            summary = supplement(runner, build, raw, rows)
            self.assertEqual(runner.calls, [1])
            self.assertEqual(summary['units_analyzed'], 1)
            self.assertEqual(declarations(gzip.decompress((raw/'field-authority.tsv.gz').read_bytes())),
                             {('root','9','0','8')})
            self.assertEqual(json.loads(gzip.decompress((raw/'terminal-field-authority.json.gz').read_bytes()))['summary'], summary)
            output = Path(directory)/'out'; output.mkdir()
            counts = publish_counts(raw, output)
            self.assertIn('added_rows,1\n', counts.read_text())
            self.assertIsNone(publish_counts(Path(directory)/'absent', output))


if __name__ == '__main__':
    unittest.main()
