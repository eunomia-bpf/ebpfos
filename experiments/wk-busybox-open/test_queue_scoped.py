import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch

import queue_scoped
import scoped


class SerializedRerun(unittest.TestCase):
    def test_fixed_native_callback_cannot_hide_an_inside_original(self):
        def target(original,callback):
            return '__ebpfos_native_callback_5_'+str(len(original))+'_'+original+'_'+callback
        keep=target('outside_api','outside_callback')
        drop_api=target('inside','outside_callback')
        drop_callback=target('outside_api','inside')
        data={'entries':[dict(macro='NATIVE_FUNCTION',arguments=[n+'.source-callback',n,'0'])
                         for n in [keep,drop_api,drop_callback]],'sources':[],'contracts':[]}
        with tempfile.TemporaryDirectory() as directory:
            selected=scoped.definition(data,Path(directory)/'native.def',excluded={'inside'})
        self.assertEqual(selected,{keep})
        for bad in ['__ebpfos_native_callback_16_1_a_b','__ebpfos_native_callback_5_9_a_b']:
            with self.assertRaises(ValueError):
                scoped.native_callback_dependencies(bad)

    def test_module_preparation_uses_complete_boundary_before_specialization(self):
        data={'entries':[
            dict(macro='NATIVE_FUNCTION',arguments=[n,n,'KF_DESTRUCTIVE'])
            for n in ['inside','historical','outside']],
            'sources':[dict(source='source_alias',native='outside')],
            'contracts':[dict(macro='NATIVE_ARG',arguments=['outside','0','arg:nullable'])]}
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'native.def'
            selected=scoped.preparation_boundary(data,path,{'inside'},set(),{'historical'},module_mode=True)
            self.assertEqual(selected,{'historical','outside'})
            self.assertNotIn('inside',path.read_text())
            self.assertIn('NATIVE_ALIAS(source_alias, outside)',path.read_text())
            self.assertIn('NATIVE_ARG(outside, 0, "arg:nullable")',path.read_text())
            self.assertEqual(selected,scoped.definition(data,Path(directory)/'unit.def',excluded={'inside'}))
            self.assertEqual(path.read_bytes(),(Path(directory)/'unit.def').read_bytes())
            # BusyBox keeps its historical support exclusions and subset.
            selected=scoped.preparation_boundary(data,path,{'inside'},set(),{'historical'})
            self.assertEqual(selected,{'historical'})
            self.assertNotIn('source_alias',path.read_text())
            self.assertNotIn('arg:nullable',path.read_text())

    def test_historical_boundary_retains_registered_checked_substrate(self):
        support=['__ebpfos_checked_p7', '__ebpfos_checked_status_p8',
                 '__ebpfos_function_ref_callback']
        excluded={'compiled_root', support[0]}
        names=['ordinary', 'new_original', 'compiled_root', *support]
        data={'entries':[dict(macro='NATIVE_FUNCTION',arguments=[n,n,'0']) for n in names],
              'sources':[dict(source='compiled_root',native=support[1]),
                         dict(source='callback_alias',native=support[1])],
              'contracts':[dict(macro='NATIVE_ARG',arguments=[support[1],'0','arg:nullable']),
                           dict(macro='NATIVE_ARG',arguments=['new_original','0','arg:trusted'])]}
        # A registered adapter name does not exempt its different source
        # body. Only the exact checked-entry self binding is substrate.
        data['entries'].append(dict(macro='NATIVE_FUNCTION',
            arguments=['new_original','__ebpfos_checked_status_p9','0']))
        allowed={'ordinary'}
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/'native.def'
            selected=scoped.definition(data,target,excluded=excluded,allowed=allowed)
            text=target.read_text()
        self.assertEqual(selected,{'ordinary',*support[1:]})
        self.assertEqual(allowed,{'ordinary'})
        self.assertNotIn('new_original',text)
        self.assertNotIn('compiled_root',text)
        self.assertNotIn(support[0],text)
        self.assertIn('NATIVE_ALIAS(callback_alias, '+support[1]+')',text)
        self.assertIn('NATIVE_ARG('+support[1]+', 0, "arg:nullable")',text)

    def test_preparation_resume_retains_real_rows_edges_and_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)
            identity=dict(git='frozen',input=dict(image='kernel',btf='btf',**{'image.bzImage':'kernel','vmlinux.btf':'btf'}))
            inventory=[dict(id=str(i),function=n) for i,n in enumerate(['root','callee','failed'])]
            rows=[dict(id=i,function=n,compiled=i<2,verification='ready' if i==0 else 'pending')
                  for i,n in enumerate(['root','callee','failed'])]
            data={'identity.json.gz':gzip.compress(json.dumps(identity).encode()),
                  'per-function.jsonl.gz':gzip.compress(('\n'.join(map(json.dumps,rows))+'\n').encode()),
                  'source-functions.tsv.gz':gzip.compress(b'id\tfunction\tcallees\tindirect\n0\troot\tcallee,failed\t0\n1\tcallee\t\t0\n2\tfailed\t\t0\n')}
            for kind,suffix in [('objects','.o.gz'),('units','.bc.gz')]:
                (raw/kind).mkdir()
                for i in (0,1):(raw/kind/(str(i)+suffix)).write_bytes(gzip.compress(b'actual retained artifact'))
            for name,body in data.items():(raw/name).write_bytes(body)
            saved=scoped.compiled_checkpoint(raw)
            self.assertEqual(saved,data)
            accounting=json.loads(gzip.decompress((raw/'preparation-recovery/compiled-checkpoint/accounting-status.json.gz').read_bytes()))
            self.assertFalse(accounting['prior_cache_accounting_available'])
            restored,graph=scoped.restore_compiled_checkpoint(saved,identity,inventory,{'root'},raw)
            self.assertEqual(list(restored.values()),rows)
            self.assertEqual(graph[0]['callees'],'callee,failed')
            self.assertFalse(restored[2]['compiled'])
            for changed in [dict(git='different',input=identity['input']),dict(git='frozen',input=dict(image='other',btf='btf'))]:
                with self.assertRaisesRegex(ValueError,'same compiler'):
                    scoped.restore_compiled_checkpoint(data,changed,inventory,{'root'},raw)
            with self.assertRaisesRegex(ValueError,'function IDs'):
                scoped.restore_compiled_checkpoint(data,identity,[dict(id='9',function='root')],{'root'},raw)
            (raw/'units/1.bc.gz').unlink()
            with self.assertRaisesRegex(ValueError,'real compiled units: callee'):
                scoped.restore_compiled_checkpoint(data,identity,inventory,{'root'},raw)

    def test_retired_auxiliary_names_preserve_exact_preparation_exclusions(self):
        with tempfile.TemporaryDirectory() as directory:
            previous=Path(directory)
            data={'entries':[{'macro':'NATIVE_FUNCTION','arguments':[n,n,'0']}
                             for n in ['root','checked','failed']], 'sources':[], 'contracts':[]}
            queue_scoped.packed(previous/'candidate-definition.json.gz',data)
            native=previous/'native.def'
            scoped.definition(data,native,excluded={'root','checked'})
            (previous/'preparation-native.def.gz').write_bytes(gzip.compress(native.read_bytes()))
            excluded=scoped.previous_boundary_exclusions(previous,{'root','checked','failed'},{'root'})
            self.assertEqual(excluded,{'checked'})
            regenerated=previous/'regenerated.def'
            scoped.definition(data,regenerated,excluded=excluded|{'root'})
            self.assertEqual(regenerated.read_bytes(),native.read_bytes())

    def test_missing_old_boundary_coverage_cannot_add_native_exemptions(self):
        with tempfile.TemporaryDirectory() as directory:
            previous=Path(directory)
            queue_scoped.packed(previous/'candidate-definition.json.gz',{'entries':[]})
            with self.assertRaisesRegex(ValueError,'does not cover'):
                scoped.previous_boundary_exclusions(previous,{'unknown'},set())

    def test_compact_originals_and_previous_boundary_replace_missing_auxiliary_sidecar(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);previous=root/'previous';previous.mkdir()
            data={'entries':[{'macro':'NATIVE_FUNCTION','arguments':[n,n,'0']}
                             for n in ['checked','failed']], 'sources':[], 'contracts':[]}
            queue_scoped.packed(previous/'candidate-definition.json.gz',data)
            target=previous/'native.def';scoped.definition(data,target,excluded={'checked'})
            (previous/'preparation-native.def.gz').write_bytes(gzip.compress(target.read_bytes()))
            scoped.packed(previous/'per-function.jsonl.gz',b'{"function":"caller","input_ir_hash":"actual"}\n')
            (previous/'functions.tsv.gz').write_bytes(gzip.compress(
                b'function\tcallees\tnative_callees\ncaller\tchecked,failed\tfailed\n'))
            with patch('audit.previous_value',return_value=[{'function':'original','admitted':True}]):
                names,receipt=scoped.initial_support(root/'retired',previous,{'checked','failed'},set())
            self.assertEqual(names,{'original','checked'})
            self.assertFalse(receipt['recovered_all_legacy_auxiliary_names'])
            self.assertFalse(receipt['legacy_auxiliary_names_available'])
            self.assertEqual(receipt['observed_ebpf_callee_targets_retained'],1)

    def test_cold_missing_auxiliary_sidecar_is_explicitly_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch('audit.previous_value',return_value=[{'function':'original','admitted':True}]):
                with self.assertRaises(FileNotFoundError):
                    scoped.initial_support(Path(directory)/'retired',None,{'failed'},set())

    def test_superseded_plan_does_not_parse_or_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            plan = Path(directory) / 'plan.json'
            plan.write_text('unstarted plan need not be parsed after supersession')
            queue_scoped.packed(plan.with_name('plan-superseded.json.gz'),
                                {'replacement': 'fixed latest plan'})
            result = subprocess.run([sys.executable, '-P', queue_scoped.__file__, str(plan)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('superseded', result.stdout)
            self.assertFalse(plan.with_name('plan-launched.json.gz').exists())

    def test_new_named_admissions_leave_native_set_while_failed_bodies_stay(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = Path(directory)
            queue_scoped.packed(previous / 'audit.json.gz', {'own_body_evidence_matches': True})
            rows = [dict(function='newly_checked', admitted=True, own_body_verdict='admitted'),
                    dict(function='failed', admitted=False, own_body_verdict='rejected'),
                    dict(function='unchecked', admitted=True, own_body_verdict='not_checked'),
                    dict(function='provided', admitted=True, own_body_verdict='admitted', native_entry='provided'),
                    dict(function='metadata_only', admitted=True, own_body_verdict='admitted', compilation_attempted=False)]
            (previous / 'per-function.jsonl.gz').write_bytes(gzip.compress(
                '\n'.join(json.dumps(row) for row in rows).encode()))
            support = scoped.admitted_support(previous)
            self.assertEqual(support, {'newly_checked'})
            entries = [{'macro': 'NATIVE_FUNCTION', 'arguments': [name, name, '0']}
                       for name in ('newly_checked', 'failed')]
            definition = previous / 'next.def'
            remaining = scoped.definition({'entries': entries, 'sources': [], 'contracts': []},
                                          definition, excluded=support)
            self.assertEqual(remaining, {'failed'})
            self.assertNotIn('newly_checked', definition.read_text())

    def test_unfinished_admission_table_cannot_extend_ebpf_support(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                scoped.admitted_support(directory)

    def test_process_completion_without_audited_push_does_not_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = Path(directory) / 'previous'; previous.mkdir()
            (previous / 'result.json.gz').write_bytes(b'finished')
            with patch.object(queue_scoped.subprocess, 'Popen') as start:
                self.assertIsNone(queue_scoped.launch({'previous_raw': str(previous)}))
                start.assert_not_called()

    def test_following_queue_waits_for_actual_predecessor_and_its_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt = root / 'predecessor-launched.json.gz'
            plan = dict(previous_launch_receipt=str(receipt))
            with patch.object(queue_scoped, 'ready', return_value=False) as ready, \
                    patch.object(queue_scoped.subprocess, 'Popen') as start:
                self.assertIsNone(queue_scoped.launch(plan, root))
                ready.assert_not_called()
                queue_scoped.packed(receipt, {'raw': 'results/actual-predecessor'})
                self.assertIsNone(queue_scoped.launch(plan, root))
                ready.assert_called_once_with(str(root / 'results/actual-predecessor'), root)
                start.assert_not_called()
            self.assertNotIn('previous_raw', plan)
            self.assertFalse((root / 'results').exists())

    def test_retirement_receipt_must_refer_to_pushed_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = Path(directory)
            for name in ('result.json.gz', 'audit.json.gz'):
                (previous / name).write_bytes(b'finished')
            queue_scoped.packed(previous / 'intermediate-retirement.json.gz',
                                {'pushed_evidence': {'analysis.md': 'actual digest'}})
            with patch.object(queue_scoped, 'published', return_value=False) as check:
                self.assertFalse(queue_scoped.ready(previous))
                check.assert_called_once_with(queue_scoped.ROOT, {'analysis.md': 'actual digest'})

    def test_retired_or_replaced_candidate_cannot_allocate_a_run(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); image = root / 'image'; image.write_bytes(b'changed')
            plan = {'previous_raw': 'previous', 'inputs': {str(image): 'original digest'}}
            with patch.object(queue_scoped, 'ready', return_value=True):
                with self.assertRaisesRegex(ValueError, 'queued input changed'):
                    queue_scoped.launch(plan, root)
            self.assertFalse((root / 'results').exists())

    def test_published_predecessor_launches_one_fixed_compiler_and_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ('results', '.build', 'docs/history/wk-runs'):
                (root / path).mkdir(parents=True, exist_ok=True)
            metadata = root / 'definition.json.gz'
            metadata.write_bytes(gzip.compress(b'{"entries":[]}'))
            status = root / 'experiments/wk-whole-kernel/STATUS.md'
            status.parent.mkdir(parents=True)
            status.write_text('# Batch\nActive BusyBox `old`: old compiler. '
                              'Serial queue: fixed existing plans. Root compilation: **704/1012**; old checkpoint.\n'
                              'Scoped open boundary BusyBox: preceding measured result.\n')
            plan = dict(previous_raw=str(root / 'previous'), inputs={str(metadata):
                hashlib.sha256(metadata.read_bytes()).hexdigest()}, definition_json=str(metadata),
                kernel_build='image', native_set='native.def', revision='committed compiler',
                jobs=2, load_jobs=6, inventory_reader='metadata-only reader')
            with patch.object(queue_scoped, 'ready', return_value=True), \
                    patch.object(queue_scoped, 'submit') as publish, \
                    patch.object(queue_scoped.subprocess, 'Popen') as start:
                start.return_value.pid = 42
                record = queue_scoped.launch(plan, root)
                self.assertEqual(start.call_count, 2)
                compiler_argv = start.call_args_list[0].args[0]
                self.assertEqual(compiler_argv[compiler_argv.index('--revision') + 1], plan['revision'])
                self.assertEqual(compiler_argv[compiler_argv.index('--admitted-baseline') + 1], plan['previous_raw'])
                self.assertEqual(compiler_argv[compiler_argv.index('--jobs') + 1], '2')
                self.assertEqual(compiler_argv[compiler_argv.index('--load-jobs') + 1], '6')
                publisher_argv = start.call_args_list[1].args[0]
                self.assertEqual(publisher_argv[publisher_argv.index('--previous-scoped') + 1], plan['previous_raw'])
                self.assertEqual(record['compiled'], 'pending')
                self.assertTrue(record['whole_image_inputs_unchanged'])
                publish.assert_called_once()
                self.assertIn(Path(record['raw']).name.split('-')[-1], status.read_text())
                self.assertNotIn('Active BusyBox `old`', status.read_text())
                self.assertNotIn('Root compilation:', status.read_text())
                self.assertNotIn('old checkpoint', status.read_text())
                self.assertIn('Serial queue: fixed existing plans.', status.read_text())
                self.assertIn('Scoped open boundary BusyBox: preceding measured result.', status.read_text())
                self.assertIn('experiments/wk-whole-kernel/STATUS.md', publish.call_args.args[1])
                self.assertTrue((root / record['raw'] / 'launch-processes.json.gz').exists())
                self.assertEqual(gzip.decompress((root / record['raw'] / 'controller.py.gz').read_bytes()),
                                 Path(scoped.__file__).read_bytes())
            # A copied controller must resolve the intended repository
            # before parsing arguments, even with nested compiler builds.
            helpers=root/'experiments/wk-whole-kernel'
            helpers.mkdir(parents=True,exist_ok=True)
            (helpers/'hub_sources.py').write_text('snapshot = build_all = None\n')
            (helpers/'publication.py').write_text('submit = None\n')
            help_result=subprocess.run(compiler_argv+['--help'],capture_output=True,text=True)
            self.assertEqual(help_result.returncode,0,help_result.stderr)
            self.assertIn('--module-members',help_result.stdout)

    def test_following_queue_uses_actual_predecessor_for_support_and_delta(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ('results', '.build', 'docs/history/wk-runs'):
                (root / path).mkdir(parents=True, exist_ok=True)
            metadata = root / 'definition.json.gz'
            metadata.write_bytes(gzip.compress(b'{"entries":[]}'))
            receipt = root / 'predecessor-launched.json.gz'
            queue_scoped.packed(receipt, {'raw': 'results/actual-predecessor'})
            plan = dict(previous_launch_receipt=str(receipt),
                inputs={str(metadata): hashlib.sha256(metadata.read_bytes()).hexdigest()},
                definition_json=str(metadata), kernel_build='image', native_set='native.def',
                revision='committed compiler', jobs=2, load_jobs=6, inventory_reader='metadata-only reader')
            with patch.object(queue_scoped, 'ready', return_value=True), \
                    patch.object(queue_scoped, 'submit'), \
                    patch.object(queue_scoped.subprocess, 'Popen') as start:
                start.return_value.pid = 42
                record = queue_scoped.launch(plan, root)
                predecessor = str(root / 'results/actual-predecessor')
                for call, flag in zip(start.call_args_list, ('--admitted-baseline', '--previous-scoped')):
                    argv = call.args[0]
                    self.assertEqual(argv[argv.index(flag) + 1], predecessor)
                self.assertEqual(record['previous_raw'], predecessor)
                self.assertNotIn('previous_raw', plan)


if __name__ == '__main__':
    unittest.main()
