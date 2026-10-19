"""Orchestration controls; these fixtures are not admission/execution evidence."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from runtime import source, source_providers


class ProviderSelection(unittest.TestCase):
    def source_replay(self, *, join=True, compiled=True, accepted=False, prior=False, versions=False):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        root=Path(temporary.name);rows=[]
        for ident,name in [(1,'caller'),(2,'provider')]:
            unit=root/(name+'.bc');unit.write_bytes(name.encode())
            rows.append(dict(id=ident,function=name,source_provider=str(unit),source=str(unit),
                ready=True,verdict=dict(admitted=prior if name=='caller'else False,
                load_verification='admitted'if prior and name=='caller'else'verifier_failure')))
        if versions:
            other=root/'other-version.bc';other.write_bytes(b'other source version')
            rows.append(dict(rows[0],id=3,source_provider=str(other),source=str(other)))
        args=SimpleNamespace(work=root/'work',out=root/'out',btf=root/'image',
                             runtime_tools=root/'tools',jobs=2)
        commands=[]
        def command(argv,**kwargs):
            commands.append(argv)
            if argv[0]=='llvm-nm-18':text='provider U 0 0\n'if Path(argv[-1]).name=='caller.bc'else'';rc=0
            else:
                self.assertNotIn('--replace-native',argv)
                self.assertEqual(Path(argv[-1]),Path(rows[1]['source_provider']))
                text='compiled_import provider\n'if join else'source mismatch\n';rc=0 if join else 1
                if join:Path(argv[3]).write_bytes(b'host-only checked join')
            return SimpleNamespace(returncode=rc,stdout=text.encode(),stderr=b'')
        def compile(wk,args,row):
            self.assertNotIn('verdict',row)
            self.assertEqual(row['source_component_imports'],['provider'])
            return dict(row,ready=compiled,stage='ready'if compiled else'compiler-refusal')
        def verify(wk,args,candidates):
            return [dict(row,verdict=dict(admitted=accepted,load_verification=
                'admitted'if accepted else'verifier_failure'))for row in candidates]
        with patch.object(source_providers.subprocess,'run',side_effect=command),\
             patch.object(source,'compile_one',side_effect=compile)as compiler,\
             patch.object(source,'verify',side_effect=verify)as checker:
            result=source_providers.link_source_providers(None,args,rows)
        return rows,result,compiler.call_count,checker.call_count

    def test_source_graph_can_admit_without_independent_provider_admission(self):
        rows,result,compiles,checks=self.source_replay(accepted=True)
        self.assertEqual((compiles,checks),(1,1))
        self.assertTrue(source_providers.admitted(result[0]))
        self.assertFalse(source_providers.admitted(result[1]))

    def test_source_join_refusal_is_not_a_compiler_or_load_admission(self):
        rows,result,compiles,checks=self.source_replay(join=False)
        self.assertEqual((result,compiles,checks),(rows,0,0))

    def test_source_retry_leaves_an_admitted_caller_alone(self):
        rows,result,compiles,checks=self.source_replay(prior=True)
        self.assertEqual((result,compiles,checks),(rows,0,0))

    def test_failed_source_compile_preserves_earlier_product(self):
        rows,result,compiles,checks=self.source_replay(compiled=False)
        self.assertEqual((compiles,checks),(1,1))
        self.assertEqual(result,rows)

    def test_source_graph_failure_reports_its_actual_joined_graph(self):
        rows,result,compiles,checks=self.source_replay(accepted=False)
        self.assertFalse(source_providers.admitted(result[0]))
        self.assertEqual(result[0]['source_component_imports'],['provider'])
        self.assertNotEqual(result[0]['source'],rows[0]['source'])

    def test_source_retry_does_not_replace_another_explicit_version(self):
        rows,result,compiles,checks=self.source_replay(accepted=True,versions=True)
        self.assertEqual(result[2],rows[2])
        self.assertNotEqual(result[0]['source'],rows[0]['source'])
        self.assertEqual([r['id']for r in result],[1,2,3])

    def replay(self, provider_load, joined_load, caller_load=False):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        rows = []
        for ident, name, load in [(1, 'caller', caller_load), (2, 'provider', provider_load)]:
            terminal = root / (name + '.bc')
            terminal.write_bytes(name.encode())
            fields = root / (name + '.fields')
            fields.write_text('function\tbtf_id\toffset\tsize\n' + name + '\t9\t8\t8\n')
            rows.append(dict(id=ident, function=name, ready=True, terminal=str(terminal),
                source=str(terminal), fields=str(fields), verdict=dict(admitted=True,
                    load_verification='admitted' if load else 'verifier_failure')))
        args = SimpleNamespace(work=root/'work', out=root/'out', btf=root/'image',
                               runtime_tools=root/'tools')
        imports = []
        def command(argv, **kwargs):
            if argv[0] == 'llvm-nm-18':
                stdout = 'provider U 0 0\n' if Path(argv[-1]).name == 'caller.bc' else ''
            else:
                imports.append(argv)
                Path(argv[4]).write_bytes(b'joined host fixture')
                stdout = 'compiled_import provider\n'
            return SimpleNamespace(returncode=0, stdout=stdout.encode(), stderr=b'')
        def load(args, row, source, terminal, work, logs, command, authorities):
            self.assertEqual(set(row['component_imports']), {'provider'})
            self.assertEqual(set(authorities), {r['fields'] for r in rows})
            return dict(row, ready=True, terminal=str(terminal))
        def verify(wk, args, candidates):
            return [dict(row, verdict=dict(admitted=joined_load,
                    load_verification='admitted' if joined_load else 'verifier_failure'))
                    for row in candidates]
        with patch.object(source_providers.subprocess, 'run', side_effect=command), \
             patch.object(source, 'load_unit', side_effect=load), \
             patch.object(source, 'verify', side_effect=verify) as checked:
            result = source_providers.link_verified_providers(None, args, rows)
        return rows, result, imports, checked.call_count

    def test_own_body_admission_with_failed_load_is_not_a_provider(self):
        rows, result, imports, checks = self.replay(False, True)
        self.assertEqual(result, rows)
        self.assertEqual((imports, checks), ([], 0))

    def test_linking_a_body_requires_a_fresh_complete_graph_check(self):
        rows, result, imports, checks = self.replay(True, True)
        self.assertEqual(len(imports), 1)
        self.assertEqual(checks, 1)
        self.assertEqual(result[0]['component_imports'], ['provider'])
        self.assertNotEqual(result[0]['terminal'], rows[0]['terminal'])

    def test_failed_graph_retains_previously_admitted_caller(self):
        rows, result, imports, checks = self.replay(True, False, caller_load=True)
        self.assertEqual(len(imports), 1)
        self.assertEqual(checks, 1)
        self.assertEqual(result, rows)

    def test_failed_joined_graph_reports_the_new_stop_for_a_refused_caller(self):
        rows, result, imports, checks = self.replay(True, False)
        self.assertEqual(len(imports), 1)
        self.assertEqual(checks, 1)
        self.assertFalse(source_providers.admitted(result[0]))
        self.assertEqual(result[0]['component_imports'], ['provider'])
        self.assertNotEqual(result[0]['terminal'], rows[0]['terminal'])


if __name__ == '__main__':
    unittest.main()
