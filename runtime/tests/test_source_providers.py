"""Orchestration controls; these fixtures are not admission/execution evidence."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from runtime.link import source; from runtime.link import source_providers


class ProviderSelection(unittest.TestCase):
    def test_failed_local_source_provider_does_not_fall_back_to_shared(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);rows=[]
            for ident,name,version in [(1,'caller','a'),(2,'provider','')]:
                unit=root/(name+'.bc');unit.write_bytes(name.encode())
                rows.append(dict(id=ident,function=name,version=version,source_provider=str(unit),ready=True))
            rows.append(dict(id=3,function='provider',version='a',ready=False,source_error='frontend refusal'))
            args=SimpleNamespace(work=root/'work',out=root/'out',btf=root/'image',runtime_tools=root/'tools',jobs=1)
            def command(argv,**kwargs):
                self.assertEqual(argv[0],'llvm-nm-18')
                return SimpleNamespace(returncode=0,stdout=b'provider U\n'if Path(argv[-1]).name=='caller.bc'else b'',stderr=b'')
            with patch.object(source_providers.subprocess,'run',side_effect=command),patch.object(source,'compile_one')as compile:
                self.assertEqual(source_providers.link_source_providers(None,args,rows),rows)
            compile.assert_not_called()

    def test_bpf_join_keeps_both_same_name_versions_and_ids(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);rows=[]
            for ident,name,version in [(1,'caller','a'),(2,'caller','b'),(3,'provider','')]:
                terminal=root/(str(ident)+'.bc');terminal.write_bytes(str(ident).encode())
                fields=root/(str(ident)+'.fields');fields.write_text('function\tbtf_id\toffset\tsize\n')
                rows.append(dict(id=ident,function=name,version=version,ready=True,source=str(terminal),
                                 terminal=str(terminal),fields=str(fields),verdict=dict(admitted=True,load_verification='admitted')))
            args=SimpleNamespace(work=root/'work',out=root/'out',btf=root/'image',runtime_tools=root/'tools')
            def command(argv,**kwargs):
                if argv[0]=='llvm-nm-18':
                    text='provider U 0 0\n'if Path(argv[-1]).name in ['1.bc','2.bc']else''
                else:Path(argv[4]).write_bytes(b'checked host fixture');text='compiled_import provider\n'
                return SimpleNamespace(returncode=0,stdout=text.encode(),stderr=b'')
            def load(args,row,source,terminal,*unused):return dict(row,ready=True,terminal=str(terminal))
            with patch.object(source_providers.subprocess,'run',side_effect=command),\
                 patch.object(source,'load_unit',side_effect=load),\
                 patch.object(source,'verify',side_effect=lambda wk,args,rows:rows):
                result=source_providers.link_verified_providers(None,args,rows)
            self.assertEqual([r['id']for r in result],[1,2,3])
            self.assertEqual([r['version']for r in result],['a','b',''])
            self.assertNotEqual(result[0]['terminal'],result[1]['terminal'])
            self.assertTrue(all(r.get('component_imports')==['provider']for r in result[:2]))

    def source_replay(self, *, join=True, compiled=True, accepted=False, prior=False, versions=False,
                      provider_admitted=False):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        root=Path(temporary.name);rows=[]
        for ident,name in [(1,'caller'),(2,'provider')]:
            unit=root/(name+'.bc');unit.write_bytes(name.encode())
            valid = prior if name == 'caller' else provider_admitted
            rows.append(dict(id=ident,function=name,source_provider=str(unit),source=str(unit),
                ready=True,verdict=dict(admitted=valid,
                load_verification='admitted'if valid else'verifier_failure')))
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

    def test_admitted_provider_grows_admitted_caller_after_complete_check(self):
        rows,result,compiles,checks=self.source_replay(prior=True,provider_admitted=True,accepted=True)
        self.assertEqual((compiles,checks),(1,1))
        self.assertTrue(source_providers.admitted(result[0]))
        self.assertEqual(result[0]['component_imports'],['provider'])
        self.assertNotEqual(result[0]['source'],rows[0]['source'])

    def test_failed_growth_preserves_admitted_caller(self):
        for compiled in (False,True):
            with self.subTest(compiled=compiled):
                rows,result,compiles,checks=self.source_replay(prior=True,provider_admitted=True,
                                                             compiled=compiled,accepted=False)
                self.assertEqual((compiles,checks),(1,1))
                self.assertEqual(result,rows)

    def test_failed_source_compile_replaces_a_refused_callers_stale_stop(self):
        rows,result,compiles,checks=self.source_replay(compiled=False)
        self.assertEqual((compiles,checks),(1,1))
        self.assertFalse(result[0]['ready'])
        self.assertFalse(source_providers.admitted(result[0]))
        self.assertEqual(result[0]['stage'],'compiler-refusal')
        self.assertEqual(result[0]['source_component_imports'],['provider'])
        self.assertNotEqual(result[0]['source'],rows[0]['source'])
        self.assertEqual(result[1],rows[1])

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

    def nested_source_replay(self, *, mismatch=False, cycle=False):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        rows = []
        for ident, name in enumerate(['caller', 'provider', 'leaf'], 1):
            unit = root / (name + '.bc'); unit.write_bytes(name.encode())
            rows.append(dict(id=ident, function=name, source_provider=str(unit),
                             source=str(unit), ready=False))
        args = SimpleNamespace(work=root/'work', out=root/'out', btf=root/'image',
                               runtime_tools=root/'tools', jobs=1)
        joins = []
        def command(argv, **kwargs):
            if argv[0] == 'llvm-nm-18':
                name = Path(argv[-1]).stem
                dependency = {'caller': 'provider', 'provider': 'leaf',
                              'leaf': 'caller' if cycle else ''}[name]
                return SimpleNamespace(returncode=0, stdout=(dependency+' U\n').encode()
                                       if dependency else b'', stderr=b'')
            ident = Path(argv[3]).parent.name
            joins.append(ident)
            if ident == '1':
                # The root must consume the checked provider graph, not its
                # original unresolved source unit.
                self.assertEqual(Path(argv[4]), args.work/'source-providers/join/2/component.bc')
                self.assertEqual(Path(argv[4]).read_bytes(), b'checked leaf edge')
            refused = mismatch and ident == '2'
            if not refused: Path(argv[3]).write_bytes(b'checked leaf edge')
            return SimpleNamespace(returncode=int(refused), stdout=(
                'compiled_import '+('leaf' if ident == '2' else 'provider')+'\n').encode()
                if not refused else b'', stderr=b'source mismatch' if refused else b'')
        def compile(wk, args, row):
            if row['id'] == 1:
                self.assertEqual(row['source_component_imports'], ['leaf', 'provider'])
            return dict(row, ready=True)
        with patch.object(source_providers.subprocess, 'run', side_effect=command), \
             patch.object(source, 'compile_one', side_effect=compile) as compiler, \
             patch.object(source, 'verify', side_effect=lambda wk, args, rows: rows):
            result = source_providers.link_source_providers(None, args, rows)
        return root, rows, result, joins, compiler.call_count

    def test_nested_source_edges_are_checked_before_caller_join(self):
        root, rows, result, joins, compiles = self.nested_source_replay()
        self.assertEqual((joins, compiles), (['2', '1'], 2))
        self.assertTrue(result[0]['ready'])

    def test_nested_source_mismatch_blocks_dependent_join(self):
        root, rows, result, joins, compiles = self.nested_source_replay(mismatch=True)
        self.assertEqual((result, joins, compiles), (rows, ['2'], 0))

    def test_source_cycle_refuses_without_coalescing_unchecked_edges(self):
        root, rows, result, joins, compiles = self.nested_source_replay(cycle=True)
        self.assertEqual((result, joins, compiles), (rows, [], 0))
        import gzip, json
        attempts = json.load(gzip.open(root/'out/source-providers/attempts.json.gz', 'rt'))
        self.assertTrue(any(row['stage'] == 'source-cycle' for row in attempts))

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
