"""Translation-unit intake retains raw inputs and refuses incomplete extraction."""
import gzip
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from runtime.link.source_ir import extract_sources


class SourceIRTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('EBPFOS_TEST_SOURCE_UNITS'), 'needs the existing source extractor')
    def test_variadic_declaration_keeps_its_actual_source_prototype(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);source=root/'source.c'
            source.write_text('extern int format(char *, unsigned long, const char *, ...);\n'
                'int root(unsigned long x) { char buffer[32]; return format(buffer,32,"%lu",x); }\n')
            unit=root/'source.bc'
            subprocess.run(['clang-18','-O1','-g','-fno-inline','-Xclang','-disable-llvm-passes',
                '-emit-llvm','-c',source,'-o',unit],capture_output=True,check=True)
            native=root/'native.def';native.write_text('')
            args=SimpleNamespace(work=root/'work',out=root/'out',
                compiler_tools=Path(os.environ['EBPFOS_TEST_SOURCE_UNITS']).parent,
                native_set=native,btf=Path(os.environ['EBPFOS_TEST_SOURCE_BTF']))
            row,=extract_sources(args,[dict(id=1,function='root',source=str(unit))])
            self.assertNotIn('source_error',row,row)
            code=subprocess.check_output(['llvm-dis-18',row['source'],'-o','-'],text=True)
            declaration=next(line for line in code.splitlines()if line.startswith('declare ')and'@format('in line)
            self.assertIn('!dbg',declaration)
            self.assertIn('!ebpfos.source.value-abi',declaration)

    @unittest.skipUnless(os.environ.get('EBPFOS_TEST_SOURCE_UNITS'), 'needs the existing source extractor')
    def test_unbound_direct_source_bodies_survive_and_native_edges_stay_imports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.c'
            source.write_text('extern int absent(int);\n'
                'int native(int x) { return x + 100; }\n'
                'static int private_tail(int x) { return absent(x) + 3; }\n'
                'static int private_leaf(int x) { return private_tail(x) + 5; }\n'
                'int root(int x) { return private_leaf(x) + native(x); }\n')
            unit = root / 'source.bc'
            subprocess.run(['clang-18', '-O1', '-g', '-fno-inline', '-Xclang', '-disable-llvm-passes',
                            '-emit-llvm', '-c', source, '-o', unit], capture_output=True, check=True)
            image = root / 'native.o'
            # The actual code image has only the surviving native entry.
            native_source = root / 'native.c'
            native_source.write_text('int native(int x) { return x + 100; }\n')
            subprocess.run(['clang-18', '-c', native_source, '-o', image], capture_output=True, check=True)
            native = root / 'native.def'
            native.write_text('')
            args = SimpleNamespace(work=root / 'work', out=root / 'out',
                compiler_tools=Path(os.environ['EBPFOS_TEST_SOURCE_UNITS']).parent,
                native_set=native, btf=image, retain_unbound_callees=True)
            row, = extract_sources(args, [dict(id=1, function='root', source=str(unit))])
            self.assertNotIn('source_error', row, row)
            code = subprocess.check_output(['llvm-dis-18', row['source'], '-o', '-'], text=True)
            defined = subprocess.check_output(['llvm-nm-18', '--defined-only', row['source']], text=True)
            self.assertIn(' private_leaf', defined)
            self.assertIn(' private_tail', defined)
            self.assertNotIn(' native', defined)
            self.assertNotIn(' absent', defined)
            self.assertIn('i32 3', code)
            self.assertIn('i32 5', code)

    @unittest.skipUnless(os.environ.get('EBPFOS_TEST_SOURCE_UNITS'), 'needs the existing source extractor')
    def test_retained_tu_keeps_real_callee_in_component_and_provider(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.c'
            source.write_text('__attribute__((noinline)) int leaf(int x) { return x + 3; }\n'
                              'int root(int x) { return leaf(x); }\n')
            unit = root / 'source.bc'
            subprocess.run(['clang-18', '-O1', '-g', '-fno-inline', '-Xclang', '-disable-llvm-passes',
                            '-emit-llvm', '-c', source, '-o', unit], capture_output=True, check=True)
            retained = root / 'source.bc.gz'
            retained.write_bytes(gzip.compress(unit.read_bytes()))
            native = root / 'native.def'
            native.write_text('')
            args = SimpleNamespace(work=root / 'work', out=root / 'out',
                compiler_tools=Path(os.environ['EBPFOS_TEST_SOURCE_UNITS']).parent,
                native_set=native, btf=Path(os.environ['EBPFOS_TEST_SOURCE_BTF']), component_closure=True)
            row, = extract_sources(args, [dict(id=1, function='root', source=str(retained))])
            self.assertNotIn('source_error', row, row)
            self.assertTrue(row['component_closure'])
            for path in [row['source'], row['source_provider']]:
                names = subprocess.check_output(['llvm-nm-18', '--defined-only', path], text=True)
                self.assertIn(' root', names)
                self.assertIn(' leaf', names)
                code = subprocess.check_output(['llvm-dis-18', path, '-o', '-'], text=True)
                self.assertIn('i32 3', code)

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
            with patch('runtime.link.source_ir.subprocess.run', side_effect=extract) as command:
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
