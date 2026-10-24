"""Translation-unit intake retains raw inputs and refuses incomplete extraction."""
import gzip
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from runtime.source_ir import extract_sources


class SourceIRTests(unittest.TestCase):
    def run_case(self, *, compressed=False, rc=0, missing=False, emitted=True):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / ('unit.bc.gz' if compressed else 'unit.bc')
            raw = b'retained translation unit'
            source.write_bytes(gzip.compress(raw) if compressed else raw)
            args = SimpleNamespace(work=root/'work', out=root/'out',
                compiler_tools=root/'tools', native_set=root/'native.def', btf=root/'vmlinux')
            rows = [dict(id=1, function='first', source=str(source)),
                    dict(id=2, function='second', source=str(source)),
                    dict(id=3, function='from_c', source=str(root/'source.c'))]
            def extract(argv, **kwargs):
                self.assertEqual(argv[-1], 'first,second')
                self.assertEqual(kwargs['env']['EBPFOS_TYPE_BTF'], str(args.btf))
                self.assertEqual(Path(argv[argv.index('--input')+1]).read_bytes(), raw)
                output = Path(argv[argv.index('--out')+1])
                (output/'functions-0.tsv').write_text('id\tfunction\tnative_entry\n7\tfirst\t0\n' +
                    ('' if missing else '8\tsecond\t0\n'))
                if emitted:
                    (output/'7.bc').write_bytes(b'first body')
                    (output/'8.bc').write_bytes(b'second body')
                import subprocess
                return subprocess.CompletedProcess(argv, rc, b'', b'failed' if rc else b'')
            with patch('runtime.source_ir.subprocess.run', side_effect=extract) as command:
                result = extract_sources(args, rows)
            self.assertEqual(command.call_count, 1)
            self.assertEqual(result[2], dict(id=3, function='from_c', source=str(root/'source.c')))
            self.assertEqual(gzip.decompress((args.out/'ir-intake/0/source.bc.gz').read_bytes()), raw)
            for index, row in enumerate(result[:2]):
                failed = bool(rc or not emitted or (index == 1 and missing))
                self.assertEqual('source_error' in row, failed)
                if not failed:
                    self.assertEqual(row['source_ir'], str(source))
                    self.assertEqual(Path(row['source']).read_bytes(), b'first body' if index == 0 else b'second body')

    def test_grouped_names(self): self.run_case()
    def test_compressed_translation_unit(self): self.run_case(compressed=True)
    def test_failed_extractor(self): self.run_case(rc=1)
    def test_missing_definition(self): self.run_case(missing=True)
    def test_missing_artifact(self): self.run_case(emitted=False)


if __name__ == '__main__': unittest.main()
