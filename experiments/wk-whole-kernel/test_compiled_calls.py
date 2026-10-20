"""Stop only real unresolved calls; preserve exception and native load paths."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from compiled_calls import join, refuse_missing_calls, retain
from report import cause, complete_functions, dependency_rank
from subprograms import collect_evidence
from run import packed


class MissingCalls(unittest.TestCase):
    def setUp(self):
        self.inventory = [dict(id='0', function='caller', callees='missing',
                               native_callees='', indirect='0'),
                          dict(id='1', function='missing', callees='',
                               native_callees='', indirect='0')]
        self.rows = {i: dict(id=i, function=record['function'], compiled=i == 0,
                            admitted=False, verification='pending')
                     for i, record in enumerate(self.inventory)}

    def screen(self, targets=('missing',), obj=b'object'):
        return refuse_missing_calls(self.inventory, self.rows, {0: set(targets)},
                                    lambda index: obj)

    def test_known_uncompiled_direct_call_has_no_verifier_claim(self):
        self.assertEqual(self.screen(), [dict(id=0, function='caller', callees=['missing'],
            object_sha256=hashlib.sha256(b'object').hexdigest())])
        row = self.rows[0]
        self.assertEqual(row['verification'], 'dependency_not_compiled')
        self.assertEqual(row['own_body_verdict'], 'not_checked')
        self.assertFalse(row['stock_verifier_attempted'])
        graph = {record['function']: record for record in self.inventory}
        self.assertEqual(dependency_rank(list(self.rows.values()), graph)[0]['callee'], 'missing')
        self.assertEqual(cause(row), 'dependency not compiled')
        self.assertEqual(complete_functions(list(self.rows.values()), graph), set())

    def test_source_only_dependency_keeps_load_path(self):
        self.assertEqual(self.screen(targets=()), [])
        self.assertEqual(self.rows[0]['verification'], 'pending')

    def test_closed_census_cannot_exempt_native_spelling_from_closure(self):
        self.inventory[0]['native_callees'] = 'missing'
        joined = join(self.inventory, {0: {'missing'}}, {0: {'missing'}}, allow_native=False)
        self.assertEqual(joined[0]['native_callees'], '')
        rows = [dict(function='caller', admitted=True), dict(function='missing', admitted=False)]
        self.assertEqual(complete_functions(rows, {r['function']: r for r in joined}), set())

    def test_native_edges_and_declarations_keep_load_path(self):
        self.inventory[0]['native_callees'] = 'missing'
        self.assertEqual(self.screen(), [])
        self.inventory[0]['native_callees'] = ''
        self.rows[1]['native_entry'] = 'missing'
        self.assertEqual(self.screen(), [])

    def test_compiled_or_unknown_target_keeps_load_path(self):
        self.rows[1]['compiled'] = True
        self.assertEqual(self.screen(), [])
        self.assertEqual(self.screen(targets=('external',)), [])

    def test_invalid_elf_markers_do_not_supply_call_evidence(self):
        for marker in (b'.ebpfos.exceptions\0', b'.ksyms\0'):
            with self.subTest(marker=marker):
                with self.assertRaises(ValueError):
                    self.screen(obj=b'ELF'+marker)
                self.assertEqual(self.rows[0]['verification'], 'pending')

    def test_terminal_state_is_not_overwritten(self):
        self.rows[0]['verification'] = 'admitted'
        self.rows[0]['admitted'] = True
        self.assertEqual(self.screen(), [])
        self.assertTrue(self.rows[0]['admitted'])

    def test_other_load_named_checks_override_screen_without_closing_dependency(self):
        for verdict in ('rejected', 'admitted'):
            with self.subTest(verdict=verdict):
                self.setUp()
                self.screen()
                context = dict(id=2, function='context', compiled=True, admitted=False,
                    subprogram_verdicts=[dict(function='caller', subprogram=1,
                        verdict=verdict, message='infinite loop detected at insn 3', instruction=3)])
                collect_evidence([*self.rows.values(), context])
                graph = {record['function']: record for record in self.inventory}
                dependency_rank(list(self.rows.values()), graph)
                self.assertEqual(self.rows[0]['own_body_verdict'], verdict)
                self.assertNotIn('dependency_status', self.rows[0])
                self.assertEqual(self.rows[0]['admitted'], verdict == 'admitted')
                self.assertEqual(complete_functions(list(self.rows.values()), graph), set())


class EmittedObjects(unittest.TestCase):
    setUp = MissingCalls.setUp
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.build = cls.root/'build'; cls.build.mkdir()
        source = Path(__file__).resolve().parents[2]/'tools/componentizer/whole_kernel/compiled_calls.cpp'
        subprocess.run(['g++', '-std=c++17', '-O2', str(source), '-o',
                        str(cls.build/'compiled-calls'), '-I'+str(source.parents[3]/'kernel/tools/lib'),
                        '-l:libbpf.so.1', '-lelf', '-lz'], check=True)
        fixture = cls.root/'call.c'
        fixture.write_text('extern int missing(int); int caller(int x) { return missing(x); }\n')
        cls.obj = cls.root/'call.o'
        subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', str(fixture),
                        '-o', str(cls.obj)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_real_call_survives_event_metadata_but_event_only_keeps_load(self):
        for direct in (False, True):
            with self.subTest(direct=direct), tempfile.TemporaryDirectory(dir=self.root) as folder:
                work=Path(folder);source=work/'events.c';obj=work/'events.o'
                source.write_text('extern int missing(int);\n'
                    'const char events[] __attribute__((section(".ebpfos.exceptions"),used))="missing\\n";\n'
                    'int caller(int x) { return '+('missing(x)' if direct else 'x')+'; }\n')
                subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',source,'-o',obj],check=True)
                manifest=work/'objects.tsv';table=work/'calls.tsv'
                manifest.write_text('0\tevents.o\n')
                subprocess.run([self.build/'compiled-calls',manifest,table],check=True)
                with table.open() as stream:
                    records=list(csv.DictReader(stream,delimiter='\t'))
                self.assertEqual(records,[dict(id='0',callees='missing',native_callees='')])
                self.setUp()
                refused=refuse_missing_calls(self.inventory,self.rows,{0:{'missing'}},lambda index:obj.read_bytes())
                self.assertEqual(len(refused),int(direct))
                self.assertEqual(self.rows[0]['verification'],'dependency_not_compiled' if direct else 'pending')

    def test_unrelated_ksym_import_does_not_hide_missing_ordinary_call(self):
        with tempfile.TemporaryDirectory(dir=self.root) as folder:
            work=Path(folder);source=work/'mixed.c';obj=work/'mixed.o'
            source.write_text('extern int missing(int);\n'
                'extern int native(int) __attribute__((section(".ksyms")));\n'
                'int caller(int x) { return missing(x)+native(x); }\n')
            subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',source,'-o',obj],check=True)
            self.setUp()
            self.inventory[0]['native_callees']='native'
            refused=refuse_missing_calls(self.inventory,self.rows,{0:{'missing','native'}},lambda index:obj.read_bytes())
            self.assertEqual(refused[0]['callees'],['missing'])

    def test_actual_kfunc_edge_keeps_ordinary_same_name_source_body(self):
        from native_dependencies import available_compiled_members
        with tempfile.TemporaryDirectory(dir=self.root) as folder:
            work = Path(folder)
            source = work/'ksym.c'
            source.write_text('extern int missing(int) __attribute__((section(".ksyms")));\n'
                              'extern int unused(int) __attribute__((section(".ksyms")));\n'
                              'int caller(int x) { return missing(x); }\n')
            obj = work/'ksym.o'
            subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',source,'-o',obj],check=True)
            manifest=work/'objects.tsv';table=work/'calls.tsv'
            manifest.write_text('0\tksym.o\n')
            subprocess.run([self.build/'compiled-calls',manifest,table],check=True)
            with table.open() as stream:
                records=list(csv.DictReader(stream,delimiter='\t'))
            self.assertEqual(records,[dict(id='0',callees='missing',native_callees='missing')])
            inventory=[dict(id='0',function='caller',callees='missing,unused',native_callees='',indirect='0'),
                       dict(id='1',function='ordinary',callees='missing',native_callees='',indirect='0'),
                       dict(id='2',function='missing',callees='',native_callees='',indirect='0')]
            joined=join(inventory,{0:{'missing'},1:{'missing'}},{0:{'missing','unused'}})
            graph={r['function']:r for r in joined}
            rows={int(r['id']):dict(compiled=True) for r in joined}
            self.assertEqual(graph['caller']['native_callees'],'missing')
            self.assertEqual(available_compiled_members('caller',graph,rows),{'caller'})
            self.assertEqual(available_compiled_members('ordinary',graph,rows),{'ordinary','missing'})
            self.assertEqual(join(inventory,{0:{'missing'}})[0]['native_callees'],'')
            # The actual closed runner has no selected import set. Reuse this
            # real ELF, not a guessed relocation list: native spelling cannot
            # remove the uncompiled provider from its closure obligations.
            raw=work/'raw';(raw/'objects').mkdir(parents=True)
            packed(raw/'objects/0.o.gz',obj.read_bytes())
            packed(raw/'functions.tsv.gz',b'id\tfunction\tcallees\tnative_callees\tindirect\n'
                   b'0\tcaller\tmissing\t\t0\n1\tmissing\t\t\t0\n')
            class ClosedRunner:
                packed=staticmethod(packed)
                @staticmethod
                def cached_command(name,argv,log,inputs,outputs,timeout):
                    result=subprocess.run(argv,capture_output=True,text=True,timeout=timeout)
                    packed(log,result.stdout.encode()+result.stderr.encode())
                    return result.returncode,result.stdout+result.stderr
            self.setUp()
            actual=retain(ClosedRunner(),self.build,raw,self.inventory,self.rows)
            self.assertEqual(actual[0]['native_callees'],'')
            self.assertEqual(self.rows[0]['emitted_uncompiled_callees'],['missing'])

    def test_real_elf_relocation_and_retained_refusal(self):
        with tempfile.TemporaryDirectory(dir=self.root) as folder:
            run = Path(folder); (run/'objects').mkdir()
            packed(run/'objects/0.o.gz', self.obj.read_bytes())
            packed(run/'functions.tsv.gz', b'id\tfunction\tcallees\tnative_callees\tindirect\n'
                   b'0\tcaller\t\t\t0\n1\tmissing\t\t\t0\n')
            class Runner:
                packed = staticmethod(packed)
                @staticmethod
                def cached_command(name, argv, log, inputs, outputs, timeout):
                    result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
                    packed(log, result.stdout.encode()+result.stderr.encode())
                    return result.returncode, result.stdout+result.stderr
            actual = retain(Runner(), self.build, run, self.inventory, self.rows)
            with gzip.open(run/'compiled-calls.tsv.gz', 'rt') as stream:
                self.assertEqual(list(csv.DictReader(stream, delimiter='\t')),
                                 [dict(id='0', callees='missing', native_callees='')])
            self.assertEqual(actual, join(self.inventory, {0: {'missing'}}))
            data = json.loads(gzip.decompress((run/'load-dependency-refusals.json.gz').read_bytes()))
            self.assertEqual(data['functions'], 1)
            self.assertEqual(data['rows'][0]['object_sha256'], hashlib.sha256(self.obj.read_bytes()).hexdigest())
            self.assertEqual(self.rows[0]['verification'], 'dependency_not_compiled')
            self.assertIn(b'def refuse_missing_calls', gzip.decompress((run/'load-dependency-screen.py.gz').read_bytes()))


if __name__ == '__main__':
    unittest.main()
