from tools import toolchain
import shutil
from tests.toolchain import build
"""Compiler-artifact dependencies, including cached and archived WK objects."""
import csv
import gzip
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
import compiled_calls as compiled_calls
from cache import Cache
from reachability import Reachability
import run as run


class CompiledCalls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.temp.name)
        cls.tool = cls.base/'compiled-calls'
        shutil.copy2(toolchain.path('test-whole_kernel-compiled_calls'), cls.tool)
        ir = cls.base/'calls.ll'
        ir.write_text('''target triple = "bpf"
@data = external global i64
declare i64 @actual(i64)
define internal i64 @local(i64 %x) noinline {
  %v = add i64 %x, 1
  ret i64 %v
}
define i64 @caller(i64 %x) {
  %d = load volatile i64, ptr @data
  %a = call i64 @actual(i64 %d)
  %b = call i64 @local(i64 %x)
  %r = add i64 %a, %b
  ret i64 %r
}
''')
        cls.obj = cls.base/'calls.o'
        subprocess.run(['llc-18', '-mcpu=v3', '-filetype=obj', str(ir),
                        '-o', str(cls.obj)], check=True)
        cls.object_bytes = cls.obj.read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.build = self.base/'build'
        self.build.mkdir()
        (self.build/'compiled-calls').symlink_to(self.tool)
        self.run = self.base/'run'
        (self.run/'objects').mkdir(parents=True)
        self.inventory = [dict(id='1', function='caller', callees='source,binding', native_callees='', indirect='1'),
                          dict(id='2', function='source', callees='', native_callees='', indirect='0')]
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(self.inventory[0]), delimiter='\t',
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(self.inventory)
        self.source = gzip.compress(stream.getvalue().encode(), mtime=0)
        (self.run/'functions.tsv.gz').write_bytes(self.source)
        self.object = gzip.compress(self.object_bytes, mtime=0)
        (self.run/'objects/1.o.gz').write_bytes(self.object)
        self.rows = {1: dict(id=1, function='caller', compiled=True, verification='pending'),
                     2: dict(id=2, function='source', compiled=False, verification='not_compiled')}

    def query(self, path):
        manifest = self.base/'objects.tsv'
        manifest.write_text(f'1\t{path}\n')
        table = self.base/'calls.tsv'
        result = subprocess.run([self.tool, manifest, table], capture_output=True)
        return result, table

    def retain(self):
        return compiled_calls.retain(run, self.build, self.run, self.inventory, self.rows)

    def test_only_unresolved_direct_calls_compressed_and_plain(self):
        for path in [self.obj, self.run/'objects/1.o.gz']:
            result, table = self.query(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(table.read_text(), 'id\tcallees\tnative_callees\n1\tactual\t\n')
        # Neither the undefined data symbol nor the defined local call is an edge.
        self.assertEqual(self.obj.read_bytes(), self.object_bytes)

    def test_bad_elf_and_wrong_architecture_are_failures(self):
        wrong = bytearray(self.object_bytes)
        wrong[18:20] = (62).to_bytes(2, 'little')
        for data in [b'not ELF', bytes(wrong), self.object[:-8]]:
            path = self.base/'bad.o'
            path.write_bytes(data)
            result, _ = self.query(path)
            self.assertNotEqual(result.returncode, 0)

    def test_exception_entries_remain_real_closure_dependencies(self):
        source=self.base/'exceptions.ll'
        source.write_text('''target triple="bpf"
@entries=private constant [35 x i8] c"asm_exc_invalid_op\\0Aexc_invalid_op\\0A\\00", section ".ebpfos.exceptions"
@llvm.compiler.used=appending global [1 x ptr] [ptr @entries], section "llvm.metadata"
define i64 @caller() { ret i64 0 }
''')
        obj=self.base/'exceptions.o'
        subprocess.run(['llc-18','-filetype=obj',source,'-o',obj],check=True)
        result,table=self.query(obj)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(table.read_text(),'id\tcallees\tnative_callees\n1\tasm_exc_invalid_op,exc_invalid_op\t\n')

    def test_linked_exception_records_keep_each_handler(self):
        # LLVM linking retains private records from separate source units.
        # Alignment can put NUL padding between their terminated strings.
        first=self.base/'first.ll'
        first.write_text('''target triple="bpf"
@first=private constant [35 x i8] c"asm_exc_invalid_op\\0Aexc_invalid_op\\0A\\00", section ".ebpfos.exceptions", align 8
@llvm.compiler.used=appending global [1 x ptr] [ptr @first], section "llvm.metadata"
define i64 @caller() { ret i64 0 }
''')
        second=self.base/'second.ll'
        second.write_text('''target triple="bpf"
@second=private constant [16 x i8] c"exc_page_fault\\0A\\00", section ".ebpfos.exceptions", align 8
@llvm.compiler.used=appending global [1 x ptr] [ptr @second], section "llvm.metadata"
define i64 @other() { ret i64 1 }
''')
        source=self.base/'linked-exceptions.bc'
        subprocess.run(['llvm-link-18',first,second,'-o',source],check=True)
        obj=self.base/'linked-exceptions.o'
        subprocess.run(['llc-18','-filetype=obj',source,'-o',obj],check=True)
        result,table=self.query(obj)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(table.read_text(),
            'id\tcallees\tnative_callees\n1\tasm_exc_invalid_op,exc_invalid_op,exc_page_fault\t\n')

    def test_union_retains_source_binding_and_unknown_target_obligations(self):
        with patch.object(run, 'CACHE', None):
            joined = self.retain()
        self.assertEqual(joined[0]['callees'], 'actual,binding,source')
        self.assertEqual(joined[0]['indirect'], '1')
        graph = {r['function']: r for r in joined}
        members, missing, indirect = Reachability(graph)('caller')
        self.assertEqual(members, {'caller', 'source'})
        self.assertEqual(missing, {'binding', 'actual'})
        self.assertTrue(indirect)
        self.assertEqual((self.run/'source-functions.tsv.gz').read_bytes(), self.source)
        self.assertEqual((self.run/'objects/1.o.gz').read_bytes(), self.object)
        with gzip.open(self.run/'functions.tsv.gz', 'rt') as stream:
            self.assertEqual(list(csv.DictReader(stream, delimiter='\t')), joined)

    def test_cache_and_archived_objects_retain_same_graph(self):
        cache = Cache(self.base/'cache', self.run)
        self.addCleanup(cache.close)
        cache.context = {'llvm': 'compiler artifact test'}
        with patch.object(run, 'CACHE', cache):
            cold = self.retain()
            with ZipFile(self.run/'objects.zip', 'w') as archive:
                archive.writestr('1.o.gz', self.object)
            (self.run/'objects/1.o.gz').unlink()
            with patch.object(run, 'invoke', wraps=run.invoke) as invoke:
                archived = self.retain()
                warm = self.retain()
                self.assertEqual(invoke.call_count, 0)
        self.assertEqual(cold, archived)
        self.assertEqual(cold, warm)
        self.assertEqual((self.run/'source-functions.tsv.gz').read_bytes(), self.source)
        self.assertFalse(list(self.build.glob('compiled-calls-*')))

    def test_changed_object_replaces_late_edges_but_keeps_source(self):
        with patch.object(run, 'CACHE', None):
            self.inventory = self.retain()  # A resumed run reads the joined graph.
            ir = self.base/'empty.ll'
            ir.write_text('target triple = "bpf"\ndefine i64 @caller() { ret i64 0 }\n')
            obj = self.base/'empty.o'
            subprocess.run(['llc-18', '-filetype=obj', ir, '-o', obj], check=True)
            (self.run/'objects/1.o.gz').write_bytes(gzip.compress(obj.read_bytes()))
            changed = self.retain()
        original = compiled_calls.join(list(csv.DictReader(
            io.StringIO(gzip.decompress(self.source).decode()), delimiter='\t')), {})
        self.assertEqual(changed, original)
        with gzip.open(self.run/'functions.tsv.gz', 'rt') as stream:
            self.assertEqual(list(csv.DictReader(stream, delimiter='\t')), original)

    def test_failed_scan_cannot_publish_closed_graph(self):
        (self.run/'objects/1.o.gz').write_bytes(b'bad ELF')
        with patch.object(run, 'CACHE', None), self.assertRaises(RuntimeError):
            self.retain()
        self.assertEqual((self.run/'functions.tsv.gz').read_bytes(), self.source)
        self.assertFalse((self.run/'compiled-calls.tsv.gz').exists())

    def test_duplicate_or_missing_scan_rows_fail_before_publication(self):
        for data in ['id\tcallees\n', 'id\tcallees\n1\tactual\n1\tactual\n']:
            def scan(kind, argv, log, inputs, outputs, **kwargs):
                outputs['calls'].write_text(data)
                return 0, ''
            with patch.object(run, 'cached_command', side_effect=scan), \
                 self.assertRaises(RuntimeError):
                self.retain()
            self.assertEqual((self.run/'functions.tsv.gz').read_bytes(), self.source)

    def test_missing_object_fails_and_frozen_missing_tool_keeps_recipe(self):
        (self.run/'objects/1.o.gz').unlink()
        with self.assertRaises(RuntimeError):
            self.retain()
        (self.build/'compiled-calls').unlink()
        self.assertIs(self.retain(), self.inventory)
        self.assertEqual((self.run/'functions.tsv.gz').read_bytes(), self.source)
