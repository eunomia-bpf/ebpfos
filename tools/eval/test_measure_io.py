"""Result-I/O assertions reused by the existing measurement test node."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

from tools.eval import measure


class MeasurementIOAssertions:
    def _retained_baseline_reports(self):
        """The retained reporters render the original archived calculations."""
        import ast
        import importlib
        from types import SimpleNamespace
        archive = Path(__file__).resolve().parents[2]/'archive/tools/eval/baselines'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def packed(path, text):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(gzip.compress(text.encode(), mtime=0))
            for arm in ('native', 'livepatch', 'trampoline'):
                prefix = root/'calls/raw/calls'/('c00-'+arm)
                packed(prefix.with_name(prefix.name+'-elapsed.gz'), ','.join(['131072']*16))
                packed(prefix.with_name(prefix.name+'-checksums.gz'), ','.join(['42']*16))
                prefix = root/'tty/raw/tty'/('c00-'+arm+'-measure-fixed')
                packed(prefix.with_name(prefix.name+'-job.csv.gz'),
                       'child_pid,wait_status,cpu_ns,wall_ns\n1,0,100,110\n')
                packed(prefix.with_name(prefix.name+'.csv.gz'),
                       'mismatches,syscall_errors\n0,0\n')
                if arm != 'native':
                    packed(prefix.with_name('c00-'+arm+'-install.csv.gz'),
                           'operation,errno,syscall_ns,completion_ns\ninstall,0,10,20\n')
            for cycle in range(6):
                for arm in ('native', 'sched_ext'):
                    prefix = root/'sched_ext/raw/sched-ext'/(f'c{cycle:02d}-'+arm)
                    packed(prefix.with_name(prefix.name+'-job.csv.gz'),
                           'wait_status,wall_ns,cpu_ns\n0,110,100\n')
                    packed(prefix.with_name(prefix.name+'-state.gz'),
                           'enabled' if arm == 'sched_ext' else 'disabled')
                    packed(prefix.with_name(prefix.name+'-digests.gz'), 'fixture\n'*32)
            for name in ('calls', 'tty', 'sched_ext'):
                module = importlib.import_module('tools.eval.baselines.'+name)
                original = next(node for node in ast.parse((archive/(name+'.py')).read_text()).body
                                if isinstance(node, ast.FunctionDef) and node.name == 'report')
                namespace = dict(vars(module), ROOT=root)
                exec(compile(ast.Module(body=[original], type_ignores=[]),
                             str(archive/(name+'.py')), 'exec'), namespace)
                args = SimpleNamespace(out=root/name/'raw', report=root/name/'before',
                                       cycles=1, repeats=128, image_build=root/'record-image',
                                       source=root/'record-source')
                # Only report functions run: the archived build/guest handlers
                # are not imported or executed, and these paths hold no image.
                with patch.object(module, 'ROOT', root), \
                     patch.object(subprocess, 'run', side_effect=AssertionError('unexpected report subprocess')), \
                     patch.object(subprocess, 'Popen', side_effect=AssertionError('unexpected report process')):
                    namespace['report'](args)
                    expected = {path.name: path.read_bytes() for path in args.report.iterdir()}
                    args.report = root/name/'after'
                    module.report(args)
                self.assertEqual({path.name: path.read_bytes() for path in args.report.iterdir()}, expected)

    def _shared_scope_io_contracts(self):
        from tools.eval.whole_image import (scope_body_records, scope_failures,
                                           scope_interval, scope_records, scope_report)
        from tools.eval.whole_image import hint_triage, hub_checks, scope_rank
        from tools.eval.whole_image import kernel_comparison
        from tools.eval.whole_image import (scope_snapshot, scope_native_report,
            scope_callx_report, module_readiness)
        from tools.eval.whole_image import component_census, running_coverage, regression_matrix
        writers = [scope_report.table, scope_records.table,
                   scope_body_records.table, scope_interval.table,
                   scope_snapshot.write, scope_native_report.write,
                   scope_callx_report.write_csv, module_readiness.table, hint_triage.write]
        rows = [dict(name='a,\n"b"', value=2)]
        expected = 'name,value\n"a,\n""b""",2\n'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, writer in enumerate(writers):
                path = root/(str(index)+'.csv')
                writer(path, rows)
                self.assertEqual(path.read_text(), expected)
                with self.assertRaises(ValueError):
                    writer(path, [*rows, dict(name='extra', value=3, unexpected=4)])
                self.assertEqual(path.read_text(), expected)
                if writer is scope_interval.table:
                    writer(path, [])
                    self.assertEqual(path.read_text(), 'observations\n')
                elif writer is module_readiness.table:
                    writer(path, [])
                    self.assertEqual(path.read_text(), 'module\n')
                else:
                    with self.assertRaises(IndexError):
                        writer(path, [])
                    self.assertEqual(path.read_bytes(), b'')
            header = root/'header.csv'
            scope_failures.write(header, [], ['value', 'name'])
            self.assertEqual(header.read_text(), 'value,name\n')
            for writer in (scope_records.table,scope_body_records.table,scope_native_report.write,
                           scope_callx_report.write_csv,module_readiness.table,hint_triage.write):
                writer(header,[dict(value='x'*1_048_577)])
                self.assertGreater(header.stat().st_size,1_000_000)
            for writer in (scope_snapshot.write, hint_triage.write):
                writer(header, rows, [])
                self.assertEqual(header.read_text(), expected)
            module_readiness.table(header, [], [])
            self.assertEqual(header.read_text(), '\n')
            nested = root/'new'/'nested.csv'
            hint_triage.write(nested, rows)
            self.assertEqual(nested.read_text(), expected)
            packed = root/'saved.json.gz'
            value = dict(text='μ', numbers=[1, None, False])
            packed.write_bytes(gzip.compress(json.dumps(value).encode(), mtime=0))
            for reader in (hint_triage.read, hub_checks.read, scope_interval.read,
                           scope_report.packed, scope_rank.read):
                self.assertEqual(reader(packed), value)
            self.assertEqual(kernel_comparison.read(root, packed.name), value)
            # Binary JSON decoding accepts UTF-16; the existing text readers
            # keep their UTF-8 contract rather than silently changing it.
            packed.write_bytes(gzip.compress(json.dumps(value).encode('utf-16'), mtime=0))
            self.assertEqual(hint_triage.read(packed), value)
            with self.assertRaises(UnicodeDecodeError):
                scope_report.packed(packed)
            with self.assertRaises(UnicodeDecodeError):
                scope_rank.read(packed)
            with self.assertRaises(UnicodeDecodeError):
                kernel_comparison.read(root, packed.name)
            packed.write_bytes(gzip.compress(b'{', mtime=0))
            with self.assertRaises(json.JSONDecodeError):
                scope_report.packed(packed)
            with self.assertRaises(scope_rank.Pending) as pending:
                scope_rank.read(packed)
            self.assertIsInstance(pending.exception.__cause__, json.JSONDecodeError)
            with self.assertRaises(scope_rank.Pending) as pending:
                scope_rank.read(root/'absent.json.gz')
            self.assertIsInstance(pending.exception.__cause__, FileNotFoundError)
            for suffix in ('.json', '.gz'):
                source = root/('binary'+suffix)
                data = json.dumps(value).encode('utf-16')
                source.write_bytes(gzip.compress(data, mtime=0) if suffix == '.gz' else data)
                self.assertEqual(component_census.read(str(source)), data)
                self.assertEqual(regression_matrix.read(str(source)), value)
                self.assertEqual(running_coverage.read(source), data.decode(errors='replace'))
                with self.assertRaises(UnicodeDecodeError):
                    measure.read(source)
            source.write_bytes(b'not gzip')
            for reader in (component_census.read, regression_matrix.read, running_coverage.read):
                with self.assertRaises(gzip.BadGzipFile):
                    reader(source)
                with self.assertRaises(FileNotFoundError):
                    reader(root/'missing.gz')
            retained = root/'retained'/'matrix.json.gz'
            regression_matrix.packed(retained, value)
            self.assertEqual(regression_matrix.read(retained), value)
            self.assertGreater(int.from_bytes(retained.read_bytes()[4:8], 'little'), 0)
            scope_interval.packed(retained, value)
            self.assertEqual(retained.read_bytes()[4:8], b'\0'*4)
        self._retained_csv_pages_survive_republication()
        self._shared_packed_output_contracts()
        self._shared_json_lines_contracts()
        self._extra_field_csv_contracts()
        self._buffered_csv_contracts()
        self._partitioned_csv_contracts()
        self._evaluation_help_contracts()
        self._application_image_contracts()
        self._matrix_child_environments()

    def _matrix_child_environments(self):
        from concurrent.futures import ThreadPoolExecutor
        import os
        from types import SimpleNamespace
        from tools.eval.whole_image import regression_matrix as matrix, scratch_space
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, inherited in enumerate((None, '', 'parent-tmp')):
                captured = []
                def child(argv, **options):
                    captured.append((argv, options['env']['TMPDIR']))
                    return SimpleNamespace(pid=73, stdout=io.BytesIO(b'fixture output\n'),
                                           returncode=0, wait=lambda: 0)
                def launch(mode):
                    here = root/str(index)/mode
                    matrix.main(['--config', str(root/'unused.json'), '--work', str(here/'work'),
                        '--out', str(here/'out'), '--report', str(here/'report'), '--'+mode])
                with patch.dict(os.environ, {'PYTHONPATH': 'fixture-python'}), \
                        patch.object(matrix.subprocess, 'Popen', side_effect=child), \
                        patch('sys.stdout', io.StringIO()):
                    if inherited is None:
                        os.environ.pop('TMPDIR', None)
                    else:
                        os.environ['TMPDIR'] = inherited
                    with ThreadPoolExecutor(max_workers=2) as workers:
                        list(workers.map(launch, ('detach', 'supervise-worker')))
                    self.assertEqual(os.environ.get('TMPDIR'), inherited)
                    self.assertEqual(len(captured), 2)
                    self.assertEqual({value for _, value in captured},
                        {str(root/str(index)/mode/'work/tmp') for mode in ('detach', 'supervise-worker')})
                    for argv, _ in captured:
                        self.assertNotIn('--detach', argv)
                        self.assertIn('--config', argv)
                    with patch.object(matrix.subprocess, 'Popen', side_effect=InterruptedError):
                        with self.assertRaises(InterruptedError):
                            launch('detach')
                    self.assertEqual(os.environ.get('TMPDIR'), inherited)
            for number, temporary in enumerate((None, root/'selected tmp')):
                with patch.object(matrix.subprocess, 'check_output', return_value=b'[]') as command:
                    self.assertEqual(matrix.recipe(root/'source', root/'image', None, temporary=temporary), [])
                environment = command.call_args.kwargs['env']
                if temporary is None:
                    self.assertIsNone(environment)
                else:
                    self.assertEqual(environment['TMPDIR'], str(temporary))
                out = root/('census-control-'+str(number));out.mkdir()
                result = SimpleNamespace(stdout='{"fixture":true}', check_returncode=lambda: None)
                with patch.object(matrix, 'evaluation_command', return_value=['fixture-census']), \
                        patch.object(matrix.subprocess, 'run', return_value=result) as command:
                    receipt = matrix.start_census(dict(images={'new': 'fixture-image'}), out, 3,
                                                  temporary=temporary)
                self.assertEqual(receipt['launch'], {'fixture': True})
                environment = command.call_args.kwargs['env']
                if temporary is None:
                    self.assertIsNone(environment)
                else:
                    self.assertEqual(environment['TMPDIR'], str(temporary))
            out = root/'worker';out.mkdir()
            process = SimpleNamespace(pid=74, stdout=io.BytesIO(b'run fixture-source;\n'),
                                      returncode=0, wait=lambda: 0)
            state = dict(out=out, libbpf='fixture-archive')
            with patch.dict(os.environ, {'PYTHONPATH': 'fixture-python'}), \
                    patch.object(scratch_space, 'ROOT', root/'scratch'), \
                    patch.object(scratch_space, 'allocated', return_value=0), \
                    patch.object(matrix.subprocess, 'Popen', return_value=process) as command:
                self.assertEqual(matrix.execute(['fixture-worker'], out, 'worker', state), 0)
            environment = command.call_args.kwargs['env']
            self.assertEqual(environment['TMPDIR'], str(root/'scratch/tmp'))
            self.assertEqual(environment['PYTHONPATH'], str(matrix.ROOT)+os.pathsep+'fixture-python')
            self.assertEqual(environment['EBPFOS_LIBBPF_ARCHIVE'], 'fixture-archive')
            self.assertEqual(state['source_run'], 'fixture-source')

    def _evaluation_help_contracts(self):
        from tools.common import thread_map
        def help_command(arguments):
            return subprocess.run([sys.executable, '-m', 'tools.eval', *arguments],
                cwd=measure.ROOT, text=True, capture_output=True)
        with thread_map(help_command, [['--help'], ['tiers', '--help'],
                ['cache', '--help'], ['context-report', '--help']], jobs=4) as results:
            root, active, retired, historical = list(results)
        self.assertEqual(root.returncode, 0, root.stderr)
        self.assertEqual(active.returncode, 0, active.stderr)
        self.assertIn('--source', active.stdout)
        self.assertEqual(retired.returncode, 2, retired.stderr)
        self.assertIn('invalid choice', retired.stderr)
        self.assertNotIn('Traceback', retired.stderr)
        self.assertEqual(historical.returncode, 0, historical.stderr)
        self.assertIn('RAW OUT', historical.stdout)
        from tools.eval.whole_image import context_report
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            raw, out = directory/'raw', directory/'out'
            (raw/'body-admission-3').mkdir(parents=True); out.mkdir()
            (out/'preparation.csv').write_text('function,stage,reason\n')
            (raw/'body-admission-3/verified.json.gz').write_bytes(gzip.compress(b'[]', mtime=0))
            state = directory/'.build/wk-whole-kernel/context-readmission-current.json'
            state.parent.mkdir(parents=True)
            state.write_text(json.dumps(dict(raw=str(raw), out=str(out))))
            for args, selected_root in [([], directory), ([str(raw), str(out)], directory/'no-state')]:
                with patch.object(sys, 'argv', ['context-report', *args]), \
                        patch.object(context_report, 'ROOT', selected_root), \
                        patch.object(context_report, 'table', side_effect=RuntimeError('stop before output')) as emit:
                    with self.assertRaisesRegex(RuntimeError, 'stop before output'):
                        context_report.main()
                self.assertEqual(emit.call_args.args, (out, 'functions', []))

    def _application_image_contracts(self):
        import gzip
        from importlib import import_module
        from types import SimpleNamespace
        from runtime.link.components import Components
        from runtime.link.image import compiled_entry_records
        retained=[dict(component_id='operations:table',program='first',target='first',
            members=['first','second','helper'],text_target=True,operations_bindings=[]),
            dict(component_id='operations:table',program='first',target='alias',
            members=['first','second','helper'],text_target=True,operations_bindings=[]),
            dict(component_id='operations:table',program='second',target='second',
            members=['first','second','helper'],text_target=False,
            operations_bindings=[dict(function='second',table='table',slot='read',bit_offset=64)])]
        graph=Components.from_entries(retained).list()[0]
        recovered=compiled_entry_records([dict(function=name,target=name,component=graph)
                                         for name in graph['entry_points']],'object.o','load.bc')
        self.assertEqual([(r['program'],r['target'],r['text_target'],r['operations_bindings'])for r in recovered],
                         [(r['program'],r['target'],r['text_target'],r['operations_bindings'])for r in retained])
        self.assertEqual(graph['private_members'],['helper'])
        from runtime.measure import host_contention
        from tools.common import quiet_main
        with tempfile.TemporaryDirectory()as directory:
            lock=Path(directory)/'quiet.lock'
            def cohort():
                self.assertTrue(lock.is_file())
                self.assertEqual(json.loads(lock.read_text())['pid'],__import__('os').getpid())
                return 7
            def failed_cohort():
                raise RuntimeError('cohort failed')
            with patch.object(sys,'argv',['timed','--quiet-lock',str(lock)]):
                self.assertEqual(quiet_main(cohort),7)
                self.assertFalse(lock.exists())
                with self.assertRaisesRegex(RuntimeError,'cohort failed'):
                    quiet_main(failed_cohort)
                self.assertFalse(lock.exists())
            with patch.object(sys,'argv',['timed','--quiet-lock',str(lock),'--dry-run']):
                quiet_main(lambda:self.assertFalse(lock.exists()))
        # Retain a large immutable checkpoint with exact bytes while keeping
        # its copy compressed in the guest. All proc/bpftool reads are fixtures.
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);fixture=root/'guest';fixture.mkdir()
            receipt=root/'receipt.json';payload=b'{"checkpoint":"'+b'captured-values-'*150000+b'"}'
            receipt.write_bytes(payload);output=root/'capture'
            holder=fixture/'proc/700'
            (holder/'fd').mkdir(parents=True);(holder/'fdinfo').mkdir()
            (holder/'fd/9').symlink_to('anon_inode:bpf-prog')
            (holder/'fdinfo/9').write_text('prog_id:\t1\n')
            for name in ('comm','stat','statm'):(holder/name).write_text('holder fixture\n')
            def inventory(command,**options):
                rows=[dict(id=1,name='held',pids=[dict(pid=700)])]if command[-2:]==['prog','show']else[]
                return SimpleNamespace(stdout=json.dumps(rows).encode(),stderr=b'',returncode=0)
            def guest_path(value):
                selected=Path(value)
                return fixture/selected.relative_to('/') if selected.is_absolute() and not selected.is_relative_to(root) else selected
            with patch.object(host_contention,'Path',side_effect=guest_path), \
                    patch.object(host_contention.subprocess,'run',side_effect=inventory):
                host_contention.guest_loader_capture(output,'live','fixture-bpftool',receipt)
            captured=output/'live/transaction.json.gz'
            self.assertEqual(gzip.decompress(captured.read_bytes()),payload)
            self.assertEqual(receipt.read_bytes(),payload)
            self.assertLess(captured.stat().st_size,len(payload))
            with (output/'capture-index.csv').open() as stream:
                rows=list(csv.DictReader(stream))
            copied=next(row for row in rows if row['file']=='live/transaction.json.gz')
            self.assertEqual(copied['rc'],'0')
            self.assertEqual(gzip.decompress((output/'live/fdinfo/700/9.gz').read_bytes()),b'prog_id:\t1\n')
            self.assertEqual(gzip.decompress((output/'live/processes/700/statm.gz').read_bytes()),b'holder fixture\n')
        controller = import_module('tools.eval.workloads.application_cases')
        producer = import_module('tools.eval.composition.prepare')
        alternate = import_module('tools.eval.composition.alternate')
        from runtime.link.source_projection import project_files
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);original=root/'original.c'
            original.write_text('int value = 1;\n')
            patch_path=root/'change.patch'
            patch_path.write_text('--- a/test.c\n+++ b/test.c\n@@ -1 +1 @@\n-int value = 1;\n+int value = 2;\n')
            projected=project_files({'test.c':original},patch_path,root/'forward',directions=('forward',))
            self.assertEqual(projected['status'],'projected')
            self.assertEqual((root/'forward/new/test.c').read_text(),'int value = 2;\n')
            self.assertEqual(original.read_text(),'int value = 1;\n')
            reverse=project_files({'test.c':root/'forward/new/test.c'},patch_path,root/'reverse')
            self.assertEqual(reverse['direction'],'reverse')
            self.assertEqual((root/'reverse/old/test.c').read_text(),original.read_text())
            self.assertEqual((root/'forward/new/test.c').read_text(),'int value = 2;\n')
            original.write_text('int value = 3;\n')
            conflict=project_files({'test.c':original},patch_path,root/'conflict',directions=('forward',))
            self.assertEqual(conflict['status'],'patch_did_not_apply')
            self.assertEqual(original.read_text(),'int value = 3;\n')
            from runtime.link import source_proposal
            tree=root/'tree';(tree/'units').mkdir(parents=True)
            (tree/'units/compilation.json').write_text('[]')
            overlay=root/'overlay.json';overlay.write_text('{"version":0,"roots":[]}')
            proposal=root/'projection.json';proposal.write_text(json.dumps(dict(commit='retained',
                source_inputs={'fs/inode.c':str(original),'include/linux/fs.h':str(original)},
                overlay=str(overlay),unresolved_runtime_stages=[])))
            def lowered(*arguments,**options):
                self.assertEqual(options['source'],original)
                self.assertEqual(options['overlay'],overlay)
                self.assertTrue(options['lower_only'])
                return [dict(function='root',stage='compiled',unit=str(root/'root.bc'))]
            with patch.object(producer,'subsystem_sources',return_value={
                    'fs/inode.c':['root'],'fs/kernfs/inode.c':['unrelated']}), \
                    patch.object(producer.subprocess,'check_output',return_value='kernel\n'), \
                    patch.object(source_proposal,'prepare',side_effect=lowered)as compile_source:
                producer.release_units(tree,None,['retained'],root/'producer',jobs=2,source_projection=proposal)
            self.assertEqual(compile_source.call_count,1)
            self.assertNotIn('unrelated',(root/'producer/candidate-units.tsv').read_text())
            partial=root/'partial';(partial/'inputs/prepared').mkdir(parents=True)
            (partial/'inputs/prepared/source-providers.json').write_text(json.dumps(dict(
                source_root=str(partial/'units'),units={'unaffected':['0_9','.text.unaffected']})))
            with patch.object(producer,'subsystem_sources',return_value={'fs/inode.c':['root']}), \
                    patch.object(producer.subprocess,'check_output',return_value='kernel\n'), \
                    patch.object(source_proposal,'prepare',side_effect=lowered):
                producer.release_units(partial,None,['retained'],root/'partial-producer',jobs=2,source_projection=proposal)
            self.assertIn(str(partial/'units/0_9/lowered.bc'),(root/'partial-producer/candidate-units.tsv').read_text())
            from runtime.link.source_projection import canonical_overlay
            real=root/'real';real.mkdir();(real/'defs.h').write_text('#define VALUE 3\n')
            alias=root/'alias';alias.symlink_to(real,target_is_directory=True)
            proposed_header=root/'proposed.h';proposed_header.write_text('#define VALUE 7\n')
            requested=root/'requested.json';requested.write_text(json.dumps(dict(version=0,roots=[dict(
                type='file',name=str(alias/'defs.h'),**{'external-contents':str(proposed_header)})])))
            effective=canonical_overlay(requested,root)
            projected_text=subprocess.run(['clang-18','-E','-P','-x','c','-I'+str(real),
                '-ivfsoverlay',str(effective),'-'],input='#include <defs.h>\nVALUE\n',
                text=True,check=True,capture_output=True).stdout
            self.assertEqual(projected_text.strip(),'7')
            self.assertEqual((real/'defs.h').read_text(),'#define VALUE 3\n')
        # Keep line-dependent generated entry names stable after shorter and
        # longer replacement bodies. Preprocessing emits no object/image.
        original = ('#define STUB(name) int name(void) { return __LINE__; }\n\n'
                    'int shorter(void) {\n return 1;\n}\nSTUB(first);\n'
                    'int longer(void) { return 2; }\nSTUB(second);\n')
        changed = 'int shorter(void) { return 3; }\nint longer(void) {\n\n return 4;\n}\n'
        spliced, _, _ = alternate.splice(original, changed, ['shorter','longer'],
                                           whole=True, preserve_lines=True)
        preprocessed = subprocess.run(['clang-18','-E','-P','-x','c','-'], input=spliced,
            text=True, check=True, capture_output=True).stdout
        self.assertIn('int first(void) { return 6; }', preprocessed)
        self.assertIn('int second(void) { return 8; }', preprocessed)
        # A whole subsystem includes every matching root/holder, including an
        # unbound root. Selection is not the former largest-holder heuristic.
        catalog = dict(components=[
            dict(id='small', root_function='fs_root', entry_points=[], replaceable=False),
            dict(id='holder', root_function='', entry_points=['fs_root']),
            dict(id='other', root_function='other', entry_points=['other'])])
        selected = subprocess.run(['jq', '-nc', '--stream', '--argjson', 'wanted',
            '[{"fs_root":true}]', producer.SUBSYSTEM_QUERY], input=json.dumps(catalog),
            text=True, check=True, capture_output=True)
        self.assertEqual({json.loads(line)['id'] for line in selected.stdout.splitlines()}, {'small', 'holder'})
        from runtime.measure.host_contention import positive_program_definitions
        names = [dict(program='one',function='one'),dict(program='zero',function='zero'),
                 dict(program='long_definition_a',function='a'),dict(program='long_definition_b',function='b')]
        programs = [dict(id=1,name='one',run_cnt=2),dict(id=2,name='zero',run_cnt=0),
                    dict(id=3,name='long_definition',run_cnt=3),dict(id=4,name='unknown',run_cnt=1)]
        positive, ambiguous = positive_program_definitions(programs,names)
        self.assertEqual(positive, {'one'})
        self.assertEqual([r['id'] for r in ambiguous], [3,4])
        self.assertEqual(ambiguous[0]['candidates'], ['a','b'])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            from runtime.native.native_entries import source_type_command
            source_argv=source_type_command(['clang-18','-Xclang',
                '-plugin-arg-ebpfos-source-declarations','-Xclang','abi-types'],
                ['root'],root/'kept-source-declarations.so',root/'source-types',declarations=True)
            self.assertNotIn('abi-types',source_argv)
            self.assertFalse(any(arg.startswith('defined-functions=') for arg in source_argv))
            self.assertEqual(source_argv.count('ebpfos-source-declarations'),1)
            retainer=import_module('tools.eval.defect_pairs')
            fix_tree=root/'fix-tree'; source=fix_tree/'inputs/real-fixes'
            package=source/'abc/current-admission/old-0/prepared/export'
            package.mkdir(parents=True)
            obj=package.parent/'program.o'; obj.write_bytes(b'retained compiled object')
            frames=package.parent/'frames.tsv'; frames.write_text('root\t32\n')
            image_plan=package/'image.tsv'; image_plan.write_text('object.o\tentry\troot\tauto\tframes.tsv\n')
            original={'object.o':str(obj),'frames.tsv':str(frames),'image.tsv':str(image_plan)}
            (package/'files.json').write_text(json.dumps(original))
            (source/'abc/source.c').write_text('historical source is not copied')
            archive_root=fix_tree/'raw/retained'
            preview=retainer.retain_inputs(fix_tree,archive_root,dry_run=True)
            self.assertEqual((preview['compiled_objects'],preview['loader_maps']),(1,1))
            self.assertFalse(archive_root.exists())
            retainer.retain_inputs(fix_tree,archive_root)
            copied=json.loads((archive_root/'real-fixes/abc/current-admission/old-0/prepared/export/files.json').read_text())
            self.assertTrue(all(Path(value).is_relative_to(archive_root) and Path(value).is_file() for value in copied.values()))
            self.assertEqual(Path(copied['object.o']).read_bytes(),obj.read_bytes())
            self.assertEqual(json.loads((package/'files.json').read_text()),original)
            self.assertFalse((archive_root/'real-fixes/abc/source.c').exists())
            from tools.aot.prepare import combine_load_files
            archived_map=archive_root/'real-fixes/abc/current-admission/old-0/prepared/export/files.json'
            requests=[dict(pair='1',version=version,functions=['root'],files=str(archived_map)) for version in ('old','new')]
            merged=combine_load_files(requests,archive_root/'loads',dry_run=True)
            self.assertEqual(merged[0]['entries'],2)
            self.assertFalse((archive_root/'loads').exists())
            merged=combine_load_files(requests,archive_root/'loads')
            mapped=json.loads(Path(merged[0]['files']).read_text())
            lines=Path(mapped['image.tsv']).read_text().splitlines()
            self.assertEqual([line.split('\t')[0] for line in lines],['part-0000/object.o','part-0001/object.o'])
            self.assertEqual([line.split('\t')[1:4] for line in lines],[['entry','root','auto']]*2)
            origins=json.loads(Path(merged[0]['origins']).read_text())
            self.assertEqual([row['version'] for row in origins],['old','new'])
            self.assertEqual(Path(mapped['part-0000/object.o']).read_bytes(),obj.read_bytes())
            half=dict(pair='1',commit='abc',function='root',version='old',files=[str(archived_map),str(package/'files.json')])
            chosen=retainer.retained_load_requests(dict(inputs=str(archive_root/'real-fixes'),halves=[dict(half,files=[str(archived_map)])]))
            self.assertEqual(len(chosen),1)
            import gzip
            kselftest = import_module('tools.eval.correctness.kselftest')
            (root/'kst').mkdir()
            (root/'kst/retained').write_bytes(b'retained binary input')
            packed = subprocess.run(['cpio', '-o', '-H', 'newc', '--quiet'], cwd=root,
                input=b'kst/retained\n', capture_output=True, check=True).stdout
            archive = root/'retained.gz'
            archive.write_bytes(gzip.compress(packed + bytes(1024*1024)))
            self.assertEqual(kselftest.retained_archive(archive), ['kst/retained'])
            destination = root/'extracted'
            destination.mkdir()
            kselftest.retained_archive(archive, destination)
            self.assertEqual((destination/'kst/retained').read_bytes(), b'retained binary input')
            from tools.aot import export
            plan = root/'image.tsv'; plan.write_text('object.o\troot\troot\tauto\t-\n')
            args = SimpleNamespace(run=root/'export-run', driver=root/'retained-exporter',
                kernel_image=root/'retained-kernel', verify_only=True,
                load_cpu_seconds=60, load_jobs=4, memory_mib=6144, timeout_seconds=600)
            with patch.object(export, 'guest', side_effect=RuntimeError('preview only')) as transport, \
                    patch('tools.eval.workloads.applications.python_runtime_files',return_value={}):
                for explicit, level, expected in ((False, None, None), (False, 0, 0), (False, 15, 15),
                                                  (True, None, 21), (True, 15, 15)):
                    args.syscall_loader, args.verifier_log_level = explicit, level
                    with self.assertRaisesRegex(RuntimeError, 'preview only'):
                        export.export_units({'image.tsv':plan,'object.o':root/'object.o'}, args)
                    supplied, launch = transport.call_args.args[3:5]
                    self.assertEqual('census-load.py' in supplied, expected is not None)
                    self.assertNotIn('--verifier-log-level', launch)
                    prefix = '' if expected is None else f'--level {expected} --cpu-seconds 60 -- '
                    self.assertIn(prefix+'/image_export --verify-only --load-cpu-seconds 60', launch)
                    subprocess.run(['sh','-n'],input=launch,text=True,check=True)
            from runtime.measure.census_load import Load, copy_load, trace_loads
            import ctypes as C
            import struct
            insns = (struct.pack('<BBhi',0x18,0x10,0,7)+bytes(8)+
                     struct.pack('<BBhi',0x18,0x30,0,42)+struct.pack('<BBhi',0,0,0,8)+
                     struct.pack('<BBhi',0x85,0x20,2,99)+
                     struct.pack('<BBhi',0x18,0x50,0,1)+bytes(8))
            source = Load(prog_type=28,insn_cnt=7,insns=100,license=200,prog_flags=123,
                prog_btf_fd=12,expected_attach_type=24,attach_btf_id=45,attach_btf_obj_fd=13,
                func_info=300,func_info_rec_size=8,func_info_cnt=1,fd_array=400,fd_array_cnt=3,
                ebpfos_field_accesses=500,ebpfos_field_access_cnt=1)
            blobs={100:insns,200:b'GPL',300:bytes(range(8)),400:struct.pack('<3i',9,10,11),500:bytes(range(16))}
            retained, copied, keep = copy_load(bytes(source),lambda address,size:blobs[address],lambda fd:fd+100)
            self.assertEqual((Load.fd_array.offset,Load.ebpfos_field_accesses.offset,Load.native_seqs.offset),(120,168,200))
            self.assertEqual((copied.prog_type,copied.expected_attach_type,copied.attach_btf_id,copied.prog_flags),(28,24,45,123))
            self.assertEqual((copied.prog_btf_fd,copied.attach_btf_obj_fd),(112,113))
            actual=C.string_at(copied.insns,len(insns))
            self.assertEqual(struct.unpack_from('<i',actual,4)[0],107)
            self.assertEqual(struct.unpack_from('<i',actual,28)[0],108)
            self.assertEqual(C.string_at(copied.func_info,8),bytes(range(8)))
            self.assertEqual(C.string_at(copied.fd_array,12),struct.pack('<3i',109,110,111))
            self.assertEqual(C.string_at(copied.ebpfos_field_accesses,16),bytes(range(16)))
            self.assertEqual(trace_loads(['/bin/sh','-c','/bin/true & /bin/true & wait'],plan,root/'trace-control',level=0),0)
            summary = json.loads((root/'trace-control/summary.json').read_text())
            self.assertEqual((summary['captured_loads'],summary['log_level'],summary['log_bytes']),(0,0,0))
            from tools.aot.elf import ELF
            image=ELF.empty(); image.header[2]=247; image.write(root/'object.o')
            captured=root/'export-run/run'
            (captured/'objects').mkdir(parents=True)
            (captured/'verbose').mkdir()
            (captured/'objects/loads.csv.gz').write_bytes(gzip.compress(
                b'program,tier,load_error,verified_error,bodies,rejection,verifier_log_level\n'
                b'entry-0,verified,0,0,1,stats only,0\nentry-1,verified,0,0,1,stats only,0\n'))
            plan.write_text('object.o\troot\troot\tauto\t-\nobject.o\tabsent\tabsent\tauto\t-\n')
            (captured/'verbose/attempt-000001.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                candidates=[dict(object='object.o',program='root',function='root')],status='verified',
                load_error=0,log_level=15,log_truncated=False,syscall_executed=True,func_info_cnt=1,
                diagnostic="func#0 relies on verifier option B; name='root'\n")).encode()))
            joined=export.collect_verification(root/'export-run',root/'joined',
                {'image.tsv':str(plan),'object.o':str(root/'object.o')},syscall_loader=True)
            self.assertEqual((joined[0]['status'],joined[0]['log_level'],joined[0]['control_status']),('verified',15,'verified'))
            self.assertEqual((joined[1]['status'],joined[1]['load_error'],joined[1]['control_status']),('incomplete',None,'verified'))
            for image in ('native', 'aot'):
                args = SimpleNamespace(tree=root, run='discovery', image=image,
                    witness_function='function:fixture', switch_source='/fs/ramfs/file-mmu.c')
                with patch('tools.aot.tree.modules', return_value=[root/'module.bc']), \
                        patch.object(Components, 'discover') as discover, patch('sys.stdout', io.StringIO()):
                    controller.discover_switch_components(args)
                self.assertEqual(discover.call_args.args[1], root/'inputs'/(image+'.vmlinux'))
                self.assertEqual(discover.call_args.kwargs['report_source'], args.switch_source)
            (root/'files.json').write_text(json.dumps({'image.tsv': str(root/'image.tsv')}))
            args = SimpleNamespace(tree=root, run='file-only', image='aot',
                switch_package=root, switch_observer=root/'existing-observer.ko',
                switch_probe_peer_same_filesystem=False)
            with patch.object(controller, 'current_loader', return_value=root/'image-link'), \
                    patch('tools.toolchain.path', return_value=root/'file-choice-probe'), \
                    patch.object(controller, 'record_inputs') as inputs, patch('sys.stdout', io.StringIO()):
                controller.file_switch_workload(args)
                args.run = 'file-only-same'
                args.switch_probe_peer_same_filesystem = True
                controller.file_switch_workload(args)
            out = root/'raw/usecase-applications/file-only'
            script = (out/'launch.sh').read_text()
            self.assertIn('--objects /switch/image.tsv', script)
            self.assertIn('mount -t ramfs', script)
            self.assertIn('mount -t tmpfs', script)
            self.assertNotIn('--cgroup', script)
            self.assertNotIn('ip link', script)
            self.assertIn('file-choices.withdrawn\nwait "$probe"', script)
            self.assertIn(args.switch_observer, inputs.call_args.kwargs['extra'])
            same = (root/'raw/usecase-applications/file-only-same/launch.sh').read_text()
            self.assertIn('/case4-ramfs/peer same-filesystem', same)
            self.assertNotIn('mount -t tmpfs', same)

        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            applications=import_module('tools.eval.workloads.applications')
            samples=[dict(pair=i,image='native',system='stock Linux',mode='nginx.requests',
                          unit='requests/s',value=value,rate=True)for i,value in enumerate([10,14])]
            summary=applications.checkpoint(root,samples)
            self.assertEqual(summary[0]['value_median'],12)
            self.assertEqual(summary[0]['system'],'stock Linux')
            self.assertNotIn('cost_ratio_median',summary[0])
            self.assertTrue((root/'arms.csv').is_file())
            self.assertFalse((root/'pairs.csv').exists())
            paired=applications.checkpoint(root,[dict(pair=0,mode='nginx.requests',
                unit='requests/s',cost_ratio=1.25)])
            self.assertEqual(paired[0]['cost_ratio_median'],1.25)
            triple=applications.checkpoint(root,[dict(pair=0,mode='nginx.requests',
                unit='requests/s',stock=100,native=80,aot=40,cost_ratio=2,
                aot_over_stock=.4,native_over_stock=.8,aot_over_native=.5,stock_http_errors=1)])
            self.assertEqual(triple[0]['aot_over_stock_median'],.4)
            self.assertEqual(triple[0]['native_over_stock_median'],.8)
            self.assertEqual(triple[0]['aot_over_native_median'],.5)
            self.assertEqual(triple[0]['request_error_pairs'],1)
            stock_launch=applications.observed_launch('echo workload',describe_system=True)
            subprocess.run(['bash','-n'],input=stock_launch,text=True,check=True)
            self.assertLess(stock_launch.index('/output/system'),stock_launch.index('CASE_APPLICATIONS_START'))
            self.assertNotIn('/output/system',applications.observed_launch('echo workload'))
        with tempfile.TemporaryDirectory() as directory:
            import tarfile
            stock=import_module('tools.eval.baselines.stock')
            root=Path(directory);tree=root/'tree';(tree/'inputs').mkdir(parents=True)
            slot=tree/'inputs/native.bzImage';slot.write_bytes(b'previous slot')
            commands=root/'commands.json';commands.write_text(json.dumps(dict(table_commands=[
                dict(name='sample',command=['false'])])))
            archive=io.BytesIO()
            with tarfile.open(fileobj=archive,mode='w')as packed:
                member=tarfile.TarInfo('./boot/vmlinuz-test');member.size=8
                packed.addfile(member,io.BytesIO(b'new slot'))
            args=SimpleNamespace(tree=tree,out=root/'run',table_commands=commands,
                                 restore_request=root/'restore.request')
            decoded=subprocess.CompletedProcess([],0,stdout=archive.getvalue())
            with patch.object(stock,'read_url',return_value=b'package'),patch.object(
                    stock.subprocess,'run',side_effect=[decoded,subprocess.CompletedProcess([],7)]), \
                    patch('sys.stdout',io.StringIO()):
                self.assertEqual(stock.run_stock_table(args,dict(image='official',release='test')),1)
            self.assertEqual(slot.read_bytes(),b'new slot')
            self.assertTrue(args.restore_request.is_file())
            self.assertEqual(list((tree/'inputs').iterdir()),[slot])
            slot.write_bytes(b'c642 stays')
            with patch.object(stock,'read_url',return_value=b'package'),patch.object(
                    stock.subprocess,'run',return_value=decoded),patch('sys.stdout',io.StringIO()):
                stock.stage_kernel(args,dict(image='official',release='test'))
            self.assertEqual((tree/'inputs/stock.vmlinuz').read_bytes(),b'new slot')
            self.assertEqual(slot.read_bytes(),b'c642 stays')
            args.restore_request=root/'exception.request'
            with patch.object(stock,'read_url',return_value=b'package'),patch.object(
                    stock.subprocess,'run',side_effect=[decoded,RuntimeError('cohort failed')]):
                with self.assertRaisesRegex(RuntimeError,'cohort failed'):
                    stock.run_stock_table(args,dict(image='official',release='test'))
            self.assertTrue(args.restore_request.is_file())
        with tempfile.TemporaryDirectory() as directory:
            compiler=import_module('tools.eval.workloads.compilation')
            root=Path(directory);stock_path=root/'stock.vmlinuz';module=root/'overlay.ko'
            calls=[]
            def compile_arm(*args):
                calls.append(args)
                return dict(returncode=0,validation_returncode=0,wall_ns=100,
                            library_bytes=10,elf_returncode=0)
            argv=['compilation','--tree',str(root),'--disk',str(root/'disk'),
                '--out',str(root/'run'),'--stock-kernel',str(stock_path),
                '--stock-module',str(module),'--pairs','2']
            with patch.object(sys,'argv',argv),patch.object(compiler,'one',side_effect=compile_arm):
                compiler.main()
            self.assertEqual([r[3]for r in calls],['stock','native','aot']*2)
            self.assertEqual([r[-2]for r in calls],[stock_path,None,None]*2)
            self.assertEqual([r[-3]for r in calls],[[module],[],[]]*2)
            self.assertTrue(all(r[-1]for r in calls))
            with (root/'run/results.csv').open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),6)
        with tempfile.TemporaryDirectory() as directory:
            stream=import_module('tools.eval.composition.update_stream')
            root=Path(directory);evidence=root/'evidence/commits';evidence.mkdir(parents=True)
            (evidence/'revision.json').write_text(json.dumps(dict(files=[dict(filename='fs/example.c')])))
            plan=root/'plan.csv';plan.write_text('order,commit\n1,revision\n')
            original=root/'tree/kernel/fs/example.c';original.parent.mkdir(parents=True)
            original.write_bytes(b'original')
            from contextlib import closing
            with patch('urllib.request.urlopen',side_effect=lambda *a,**k:closing(io.BytesIO(b'/*\xff*/'))), \
                    patch.object(stream.subprocess,'check_output',return_value='image\n'):
                result=stream.source_snapshot(root/'tree',plan,root/'proposal','owner/repo','revision',jobs=2)
            self.assertEqual(result['source_files_read'],1)
            self.assertEqual(original.read_bytes(),b'original')
            self.assertEqual((root/'proposal/stage-01/inputs/0000-example.c').read_bytes(),b'/*\xff*/')
            record=json.loads((root/'proposal/stage-01/projection.json').read_text())
            self.assertFalse(record['candidate_is_complete_prefix'])
            self.assertEqual(record['source_records'][0]['url'],
                             'https://raw.githubusercontent.com/owner/repo/revision/fs/example.c')
            original.write_text('baseline fix\nsecond\nthird\n')
            ancestor=root/'ancestor.c';ancestor.write_text('first\nsecond\nthird\n')
            proposed=root/'proposed.c';proposed.write_text('first\nsecond\nseries change\n')
            base=root/'base.json';base.write_text(json.dumps(dict(source_inputs={'fs/example.c':str(ancestor)})))
            projection=root/'proposal/stage-01/projection.json'
            record['source_inputs']={'fs/example.c':str(proposed)}
            projection.write_text(json.dumps(record))
            merged=stream.rebase_source_projection(root/'tree',projection,base,root/'merged',jobs=2)
            self.assertEqual(merged['merged'],1)
            merged_source=next((root/'merged/stage-01/inputs').iterdir())
            self.assertEqual((root/'merged/stage-01/inputs/0000-example.c').read_text(),
                             'baseline fix\nsecond\nseries change\n')
            proposed.write_text('conflicting change\nsecond\nthird\n')
            conflict=stream.rebase_source_projection(root/'tree',projection,base,root/'conflict',jobs=2)
            self.assertEqual(conflict['unresolved'][0]['status'],'merge_conflict')
            self.assertIn('<<<<<<< image',(root/'conflict/stage-01/inputs/0000-example.c').read_text())
            self.assertEqual(original.read_text(),'baseline fix\nsecond\nthird\n')
        with tempfile.TemporaryDirectory() as directory:
            network=import_module('tools.eval.workloads.network')
            from unittest.mock import Mock
            socket=Mock();socket.getsockname.return_value=('127.0.0.1',1234)
            client=Mock(sock=socket)
            good=Mock(status=200,will_close=False)
            good.read.return_value=b'x'*4096;good.getheader.return_value='same connection'
            closed=Mock(status=200,will_close=True)
            closed.read.return_value=b'x'*4096;closed.getheader.return_value='same connection'
            client.getresponse.side_effect=[good,good,closed]
            barrier=Mock();window=dict(start=network.time.monotonic(),continuous=True,
                measured_window=True,segmented=True,events=[])
            with patch.object(network.http.client,'HTTPConnection',return_value=client):
                result=network.worker('http','selected',8080,0,barrier,window,Mock(is_set=lambda:False),Path(directory))
            self.assertEqual(result['requests'],1)
            self.assertEqual(len(result['errors']),1)
            self.assertTrue(result['http_failure']['will_close'])
            self.assertTrue(result['http_failure']['body_matches_expected'])
            kept=json.loads(gzip.decompress((Path(directory)/result['raw_latencies']).read_bytes()))
            self.assertEqual(len(kept),1)
            self.assertIn('segment_samples',result)

    def _partitioned_csv_contracts(self):
        from tools.common import write_csv_stream
        from tools.eval.whole_image import module_readiness, source_dependency_frontier
        stream = io.StringIO()
        write_csv_stream(stream, [dict(value='a,\n"b"')], ['value'], header=False)
        self.assertEqual(stream.getvalue(), '"a,\n""b"""\n')
        stream = io.StringIO(newline='')
        write_csv_stream(stream, [dict(name='a\t"b"', value='μ\nend')],
                         ['name', 'value'], delimiter='\t', lineterminator='\r\n')
        self.assertEqual(stream.getvalue(), 'name\tvalue\r\n"a\t""b"""\t"μ\nend"\r\n')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            module, source = root/'modules', root/'source'
            module.mkdir(); source.mkdir()
            rows = [dict(value='μ'*240_000), dict(value='y'*480_000)]
            module_readiness.table_parts(module, 'parts', rows)
            source_dependency_frontier.parts(source, 'parts', rows)
            self.assertEqual(sorted(p.name for p in module.iterdir()),
                             ['parts-01.csv', 'parts-02.csv'])
            self.assertEqual(sorted(p.name for p in source.iterdir()), ['parts-01.csv'])
            for path, row in zip(sorted(module.iterdir()), rows):
                self.assertEqual(path.read_bytes(), ('value\n'+row['value']+'\n').encode())
            self.assertEqual((source/'parts-01.csv').read_bytes(),
                             ('value\n'+''.join(row['value']+'\n' for row in rows)).encode())
            oversized = [dict(value='μ'*500_000)]
            module_readiness.table_parts(module, 'oversized', oversized)
            self.assertGreater((module/'oversized-01.csv').stat().st_size, 1_000_000)
            source_dependency_frontier.parts(source, 'oversized', oversized)
            self.assertEqual((source/'oversized-01.csv').read_bytes(),('value\n'+oversized[0]['value']+'\n').encode())
            # The module report validates every row before writing a page;
            # the dependency report retains pages finished before a later error.
            invalid = [dict(value='a'*500_000), dict(value='b'*500_000),
                       dict(value='bad', extra='unexpected')]
            for writer, destination in [(module_readiness.table_parts, module),
                                        (source_dependency_frontier.parts, source)]:
                with self.assertRaises(ValueError):
                    writer(destination, 'invalid', invalid)
            self.assertFalse(list(module.glob('invalid-*.csv')))
            self.assertEqual((source/'invalid-01.csv').read_bytes(),
                             b'value\n'+b'a'*500_000+b'\n')
            self.assertFalse((source/'invalid-02.csv').exists())
            module_readiness.table_parts(module, 'empty', [])
            self.assertFalse(list(module.glob('empty-*.csv')))
            with self.assertRaises(IndexError):
                source_dependency_frontier.parts(source, 'empty', [])
            # Equal-to-limit stays on the page. Module sizes exclude the
            # header; dependency sizes include its existing six-byte estimate.
            for writer, destination, width in [
                    (module_readiness.table_parts, module, 449_999),
                    (source_dependency_frontier.parts, source, 494_996)]:
                writer(destination, 'boundary', [dict(value='a'*width),
                                               dict(value='b'*width), dict(value='c')])
                self.assertEqual((destination/'boundary-01.csv').read_bytes(),
                                 b'value\n'+b'a'*width+b'\n'+b'b'*width+b'\n')
                self.assertEqual((destination/'boundary-02.csv').read_bytes(), b'value\nc\n')

    def _buffered_csv_contracts(self):
        from tools.common import write_csv
        from tools.eval.whole_image import source_dependency_frontier, whole_open
        rows = [dict(name='a,\n"b"', value=2)]
        expected = b'name,value\n"a,\n""b""",2\n'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            direct, buffered = root/'direct.csv', root/'buffered.csv'
            write_csv(direct, rows)
            source_dependency_frontier.write(buffered, rows, [])
            self.assertEqual(direct.read_bytes(), expected)
            self.assertEqual(buffered.read_bytes(), expected)
            self.assertEqual(whole_open.csv_bytes(['name', 'value'], rows), expected)
            self.assertEqual(whole_open.csv_bytes([], []), b'\n')
            with self.assertRaises(TypeError):
                whole_open.csv_bytes(None, rows)
            oversized = [dict(value='μ'*500_000)]
            missing = root/'missing.csv'
            for target in (buffered, missing):
                source_dependency_frontier.write(target, oversized)
                self.assertEqual(target.read_bytes(),('value\n'+oversized[0]['value']+'\n').encode())
            self.assertEqual(whole_open.csv_bytes(['value'],oversized),missing.read_bytes())
            extra = [*rows, dict(name='later', value=3, unexpected=4)]
            buffered.write_bytes(b'prior buffered output')
            with self.assertRaises(ValueError):
                source_dependency_frontier.write(buffered, extra)
            self.assertEqual(buffered.read_bytes(), b'prior buffered output')
            direct.write_bytes(b'prior direct output')
            with self.assertRaises(ValueError):
                write_csv(direct, extra)
            self.assertEqual(direct.read_bytes(), expected)

    def _extra_field_csv_contracts(self):
        from tools.common import write_csv
        from tools.eval.whole_image import scope_saved, scope_ready
        from tools.eval.whole_image import linked_authority
        from tools.aot.tasks import struct_members
        from tools.aot.elf import ELF
        import struct
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);image=ELF.empty()
            strings=b'\0word\0task_struct\0comm\0'
            records=struct.pack('<IIII',1,1<<24,8,64)
            records+=struct.pack('<IIIIII',6,(4<<24)|1,16,18,1,64)
            # This is a transport-parser diagnostic, not BTF verification.
            header=struct.pack('<HBBIIIII',0,1,0,24,0,len(records),len(records),len(strings))
            image.add_section('.BTF',header+records+strings)
            path=root/'metadata.o';image.write(path)
            self.assertEqual(struct_members(path,{'task_struct':['comm']}),{'task_struct.comm':8})
        from tools.aot import native_sequence_probe
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);output=root/'capture'
            memory='total used free shared buff/cache available\nMem: 1 1 0 0 0 0\n'
            class BackendError(RuntimeError):
                pass
            # A controlled backend failure stops this host diagnostic before
            # a guest or module starts; resource observations do not refuse it.
            with patch.object(native_sequence_probe.subprocess,'check_output',return_value=memory), \
                    patch.object(native_sequence_probe,'guest',side_effect=BackendError('backend')) as launch, \
                    patch.object(native_sequence_probe,'record_run') as record:
                with self.assertRaises(BackendError):
                    native_sequence_probe.run(root/'inputs',root/'image',output)
            self.assertEqual((output/'memory.txt').read_text(),memory)
            launch.assert_called_once()
            record.assert_called_once_with(output,'runtime')
        from tools.eval.whole_image import trusted
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source';source.mkdir()
            (source/'compilation-only.jsonl.gz').write_bytes(gzip.compress(
                b'{"id":"1","function":"f","compiled":false}\n'))
            frozen=root/'frozen.json';frozen.write_text('{"cohort":["f"]}')
            raw=root/'raw';summary=root/'summary.csv'
            argv=['trusted','--source',str(source),'--frozen',str(frozen),
                  '--codegen',str(root/'unused-codegen'),'--raw',str(raw),
                  '--out',str(root/'out'),'--summary',str(summary),
                  '--scratch',str(root/'scratch'),'--jobs','8']
            memory='total used free shared buff/cache available\nMem: 1 1 0 0 0 0\n'
            with patch.object(sys,'argv',argv), \
                    patch.object(trusted.subprocess,'check_output',return_value=memory), \
                    patch.object(trusted.subprocess,'run',side_effect=AssertionError('unexpected compiler')):
                trusted.main()
            self.assertEqual((raw/'memory.txt').read_text(),memory)
            with summary.open() as stream:records=list(csv.DictReader(stream))
            self.assertEqual(records[0]['saved_compiled'],'0')
            self.assertEqual(records[0]['before'],'0')
            self.assertEqual(records[0]['after'],'0')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);objects=root/'objects';objects.mkdir()
            (objects/'1.o.gz').write_bytes(b'incomplete transport')
            self.assertEqual(scope_ready.ready_objects(objects),[1])
            self.assertEqual(scope_ready.ready_objects(objects,requested=[9,1]),[9,1])
            header=b'function\tbtf_id\toffset\tsize\n'
            (root/'field-authority.tsv.gz').write_bytes(gzip.compress(header+b'f\t1\t0\t8\n'))
            local=root/'link/3';local.mkdir(parents=True)
            (local/'field-authority.tsv.gz').write_bytes(gzip.compress(
                header.rstrip(b'\n')+b'\r\ng\t2\t8\t8\n'))
            self.assertEqual(linked_authority.table(root,3),header+b'f\t1\t0\t8\ng\t2\t8\t8\n')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root/'saved.csv'
            rows = [dict(name='a,b', hidden='kept in raw')]
            scope_saved.write(path, rows, ['name'])
            self.assertEqual(path.read_text(), 'name\n"a,b"\n')
            with self.assertRaises(ValueError):
                write_csv(path, rows, ['name'])
            self.assertEqual(path.read_text(), 'name\n')
            raw, source, report = (root/name for name in ('raw', 'source', 'report'))
            raw.mkdir(); source.mkdir()
            (raw/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                image={'image.bzImage': 'image'}, compiler=dict(loader='loader'))).encode()))
            (source/'function-debug-names.tsv.gz').write_bytes(gzip.compress(b'f\tf\n'))
            (source/'compilation-only.jsonl.gz').write_bytes(gzip.compress(
                b'null\n{}\n{"id":1,"function":"f"}\n{"id":2,"function":"g"}\n'))
            excluded, selected = root/'excluded.jsonl.gz', root/'selected.jsonl.gz'
            excluded.write_bytes(gzip.compress(b'{"id":2}\n'))
            selected.write_bytes(gzip.compress(b'{"id":1}\n{"id":2}\n{"id":9}\n'))
            def verified(build, raw, selection, rows, work, **options):
                rows[1].update(own_body_verdict='admitted', rc=0, hidden='original detail')
                return dict(reused=0, fresh_verdicts=1)
            argv = ['scope-ready', '--raw', str(raw), '--source', str(source),
                    '--report', str(report), '--work', str(root/'scratch-data'),
                    '--build', str(root/'prepared-inputs'),
                    '--kernel-build', str(root/'kernel-observation'),
                    '--exclude', str(excluded), '--selection', str(selected)]
            with patch.object(sys, 'argv', argv), \
                    patch.object(scope_ready.runner, 'KERNEL_BUILD', root/'original-kernel'), \
                    patch.object(scope_ready.runner, 'file_path', side_effect=['image', 'loader']), \
                    patch.object(scope_ready, 'ready_objects', return_value=[1]) as ready, \
                    patch.object(scope_ready, 'configure_names'), \
                    patch.object(scope_ready, 'verify', side_effect=verified), \
                    patch.object(scope_ready, 'collect_evidence'):
                scope_ready.main()
            ready.assert_called_once_with(raw/'load-objects', {2}, 128, [1, 2, 9])
            self.assertEqual((report/'functions.csv').read_text(),
                'id,function,compiled,verification,admitted,own_body_verdict,verdict_cached\n'
                '1,f,True,ready,False,admitted,\n')

    def _shared_json_lines_contracts(self):
        from tools.common import json_lines
        from tools.eval.whole_image import (scope_interval, scope_arguments,
                                            scope_context_inventory, scope_rank, retention)
        records = [dict(id='2', function='f', compiled=True, extra='μ'),
                   dict(id='3', function='g', compiled=False)]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root/'records.jsonl.gz'
            data = ''.join(json.dumps(row)+'\n' for row in records).encode()
            path.write_bytes(gzip.compress(data, mtime=0))
            buffer = io.BytesIO(path.read_bytes())
            self.assertEqual(list(json_lines(buffer)), records)
            self.assertFalse(buffer.closed)
            compact = retention.comparison_table(path.read_bytes(), ('function', 'compiled'))
            self.assertEqual(gzip.decompress(compact), b''.join(json.dumps(
                {key:row[key] for key in ('function', 'compiled')},
                separators=(',', ':')).encode()+b'\n' for row in records))
            self.assertEqual(compact[4:8], b'\0'*4)
            # Flat imports are used by retained readers outside the repository
            # working directory; pytest's project paths must not mask them.
            subprocess.run([sys.executable, '-I', '-c',
                'import sys; sys.path.insert(0, sys.argv[1]); import retention, gzip; '
                'assert gzip.decompress(retention.comparison_table('
                'gzip.compress(b\'{"function":"f","compiled":true}\\n\'))) '
                '== b\'{"function":"f","compiled":true}\\n\'',
                str(measure.ROOT/'tools/eval/whole_image')], cwd=root, check=True)
            self.assertEqual(scope_interval.rows(path), records)
            self.assertEqual(scope_arguments.read_rows(path, []), records)
            self.assertEqual(scope_arguments.read_rows(path, ['function']),
                             [dict(function='f'), dict(function='g')])
            scans=[dict(id='9',function='extra',status='recorded',A_candidates=1)]*2
            observed=scope_arguments.summarize(records,scans)
            self.assertEqual(observed['compiled'],1)
            self.assertEqual(observed['statuses'],dict(recorded=2))
            self.assertEqual(observed['A_candidate_functions'],2)
            self.assertFalse(observed['admission_gain_measured'])
            baseline=root/'rank-source';baseline.mkdir()
            def packed_rows(path,values):
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(gzip.compress(''.join(json.dumps(row)+'\n' for row in values).encode()))
            base=dict(id='1',function='f',compiled=True,admitted=True,closure_complete=True)
            packed_rows(baseline/'per-function.jsonl.gz',[base])
            packed_rows(baseline/'auxiliary-functions.jsonl.gz',[])
            (baseline/'functions.tsv.gz').write_bytes(gzip.compress(b'function\tcallees\tindirect\nf\t\t0\n'))
            options={option:str(root/option) for option in 'ABC'}
            for option in 'ABC':
                packed_rows(Path(options[option])/'outcomes.jsonl.gz',
                    [dict(base,admitted=False)] if option=='A' else [])
            equal=root/'D.csv';equal.write_text('id,function,same_verifier_input\n1,f,False\n')
            frozen=root/'requested.json.gz';frozen.write_bytes(gzip.compress(b'{"cohort":["f","absent"]}'))
            config=dict(source=str(baseline),options=options,D_input_tables=[str(equal)],frozen=str(frozen))
            ranked,requested=scope_rank.measure(config)
            self.assertEqual(requested,dict(cohort=2))
            d=next(row for row in ranked if row['option']=='D' and row['scope']=='all')
            self.assertFalse(d['verifier_inputs_equal'])
            self.assertEqual((d['own_after'],d['gain_rank']),('',''))
            self.assertEqual(next(row for row in ranked if row['option']=='B' and row['scope']=='all')['functions'],0)
            config_path=root/'rank.json';config_path.write_text(json.dumps(config))
            with patch.object(sys,'argv',['scope-rank','--config',str(config_path),'--out',str(root/'rank-out')]):
                scope_rank.main()
            with (root/'rank-out/results.csv').open() as stream:rendered=list(csv.DictReader(stream))
            self.assertEqual(next(row for row in rendered if row['option']=='D')['gain_rank'],'')
            equal.write_text('id,function,same_verifier_input\n1,f,True\n1,f,True\n')
            ranked,_=scope_rank.measure(config)
            d=next(row for row in ranked if row['option']=='D' and row['scope']=='all')
            self.assertEqual(d['own_after'],1)
            self.assertTrue(d['verifier_inputs_equal'])
            self.assertEqual(scope_context_inventory.load_rows(path),
                             {int(row['id']): row for row in records})
            self.assertEqual(scope_rank.rows([path]), {int(row['id']):
                {key: row[key] for key in ('id', 'function', 'compiled')} for row in records})
            path.write_bytes(gzip.compress(b'null\n{}\nfalse\n0\n'+data, mtime=0))
            self.assertEqual(scope_context_inventory.load_rows(path),
                             {int(row['id']): row for row in records})
            # Repeated IDs use the dictionary's existing last observation;
            # later malformed JSON still comes from the actual decoder.
            path.write_bytes(gzip.compress(data+json.dumps(records[0]).encode()+b'\n{', mtime=0))
            with self.assertRaises(scope_rank.Pending) as pending:
                scope_rank.rows([path])
            self.assertIsInstance(pending.exception.__cause__, json.JSONDecodeError)
            path.write_bytes(gzip.compress(json.dumps(records[0]).encode()+b'\n{', mtime=0))
            stream = json_lines(path)
            self.assertEqual(next(stream), records[0])
            with self.assertRaises(json.JSONDecodeError):
                next(stream)
            with self.assertRaises(scope_rank.Pending) as pending:
                scope_rank.rows([path])
            self.assertIsInstance(pending.exception.__cause__, json.JSONDecodeError)
            with self.assertRaises(scope_rank.Pending) as pending:
                scope_rank.rows([root/'missing.gz'])
            self.assertIsInstance(pending.exception.__cause__, FileNotFoundError)
            scope_interval.packed(root/'summary.json.gz', dict(denominator=2, measured=2))
            for name, row in zip(('per-function', 'auxiliary-functions'), records):
                (root/(name+'.jsonl.gz')).write_bytes(gzip.compress(
                    (json.dumps(row)+'\n').encode(), mtime=0))
            self.assertEqual(scope_interval.load_completed_baseline(root,
                {int(row['id']): row for row in records}), {int(row['id']):
                {key: row[key] for key in ('id', 'function', 'compiled')} for row in records})
            scope_interval.packed(root/'summary.json.gz',dict(diagnostic=True,denominator=99,measured=1))
            changed=dict(records[0],function='observed-other-name')
            (root/'auxiliary-functions.jsonl.gz').write_bytes(gzip.compress(
                (json.dumps(changed)+'\n').encode(),mtime=0))
            saved=scope_interval.load_completed_baseline(root,{999:dict(function='unobserved',compiled=True)})
            self.assertEqual(saved[int(changed['id'])]['function'],'observed-other-name')
            observed=root/'observed-loads.jsonl.gz'
            observed.write_bytes(gzip.compress(('\n'.join(map(json.dumps,[records[0],changed]))+'\n').encode()))
            baseline,repeats=scope_interval.load_baseline([observed])
            self.assertEqual(repeats,1)
            self.assertEqual(baseline[int(changed['id'])]['function'],'observed-other-name')
            state=scope_interval.before_state(999,{999:dict(compiled=True)},{},{},{},saved)
            self.assertFalse(state['own_known']);self.assertIsNone(state['own'])
        self._report_json_lines_contracts()
        self._tier_projection_stream_contracts()
        self._terminal_authority_metadata_contract()
        self._record_storage_observations()
        self._partial_source_dependencies()
        self._partial_compiler_checkpoint()
        self._closure_decoder_observations()

    def _partial_source_dependencies(self):
        from tools.eval.whole_image import source_dependency_frontier as frontier
        rows=[dict(id='1',function='root',internal_callees='2,3,99',indirect_calls='0',donor_calls='0',asm_sites='0'),
              dict(id='2',function='failed',internal_callees='',indirect_calls='0',donor_calls='0',asm_sites='0'),
              dict(id='3',function='unobserved',internal_callees='',indirect_calls='0',donor_calls='0',asm_sites='0')]
        verdicts=dict(root=dict(after_compiled='1',after_own='admitted',after_cause=''),
                      failed=dict(after_compiled='0',after_own='not_admitted',after_cause='recorded compiler failure'),
                      outside=dict(after_compiled='1',after_own='admitted',after_cause=''))
        graph,ranking,roots=frontier.project(rows+[rows[1]],verdicts,set(),set(),set())
        self.assertEqual(len(graph),3)
        self.assertEqual([row['callee'] for row in ranking],['failed'])
        self.assertEqual(roots[0]['source_internal_callees_uncompiled'],1)
        self.assertEqual(roots[0]['source_internal_callees_unobserved'],1)
        self.assertEqual(roots[0]['unresolved_source_internal_targets'],1)
        self.assertIsNone(next(row for row in roots if row['function']=='unobserved')['compiled'])

    def _closure_decoder_observations(self):
        from tools.eval.whole_image.call_free_closure import elf_root,scan_code
        from tools.aot.elf import ELF
        import struct
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'root.ll';source.write_text('define i64 @root() { ret i64 7 }')
            output=root/'root.o'
            subprocess.run(['llc-18','-march=bpf','-filetype=obj',source,'-o',output],check=True)
            image=ELF(output,machine=None)
            symbol=next(symbol for symbol in image.symbols if image.symbol_name(symbol)=='root')
            image.add_global('root',symbol[3],symbol[4],size=symbol[5])
            image.symbols[-1][1]=0x12
            image.header[2]=62  # Header observation differs; payload remains BPF bytes.
            image.add_section('.ebpfos.exceptions',b'event\tname\npartial-without-newline')
            image.write(output)
            from tools.eval.whole_image.closure_events import exception_names
            events=exception_names(output.read_bytes())
            self.assertEqual(events['targets'],['event\tname','partial-without-newline'])
            view=elf_root(output.read_bytes(),'root')
            self.assertEqual(view['call_instructions'],0)
            self.assertGreater(view['root_bytes'],0)
            continuation=bytes([0x18,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0])
            self.assertEqual(scan_code(continuation)['call_instructions'],0)
            with self.assertRaises(struct.error):scan_code(b'\x18')

    def _partial_compiler_checkpoint(self):
        from tools.eval.whole_image import compiler_checkpoint as checkpoint
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);current=root/'current';current.mkdir();prior=root/'prior';prior.mkdir()
            (current/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(input={
                'linked-ir.bc':'source','vmlinux.btf':'btf','image.bzImage':'image'})).encode()))
            before=[dict(function=name,compiled=True,admitted=False,closure_complete=False) for name in ['root','unobserved']]
            (prior/'per-function.jsonl.gz').write_bytes(gzip.compress(b''.join(json.dumps(row).encode()+b'\n' for row in before)))
            inventory=[dict(function='root',callees='unobserved',indirect='0'),
                       dict(function='unobserved',callees='',indirect='0')]
            rows={1:dict(id=1,function='root',compiled=True),2:dict(id=2,function='outside',compiled=True),
                  3:dict(id=3,function='outside',compiled=True)}
            with patch.object(checkpoint,'previous_reports',return_value=[dict(raw='prior')]):
                summary,saved=checkpoint.record(current,{'root','unobserved'},inventory,rows,
                    dict(elapsed_seconds=1,operations=2))
            self.assertEqual(summary['unobserved_originals'],1)
            self.assertEqual(summary['source_roots_with_unobserved_callees'],1)
            self.assertEqual(summary['auxiliary_total'],2)
            self.assertEqual(summary['repeated_observed_names'],1)
            self.assertEqual(summary['delta']['lost'],[])
            self.assertEqual(summary['unmatched_observed_names'],['outside'])
            self.assertEqual(len(saved),3)

    def _record_storage_observations(self):
        from tools.eval.whole_image import scope_log_storage as storage
        import tarfile
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source';source.mkdir()
            (source/'compilation-only.jsonl.gz').write_bytes(gzip.compress(b'{"id":7,"function":"first"}\n'))
            frozen=root/'frozen.json.gz';frozen.write_bytes(gzip.compress(b'{"selected":["first"]}'))
            raw,report=root/'raw',root/'report'
            def retained_guest(work,output,image,inputs,launch,label,**options):
                # Write synthetic saved observations only; execute no guest or loader.
                leaf=output/'record-storage';leaf.mkdir(parents=True)
                (leaf/'stress.rc.gz').write_bytes(gzip.compress(b'7'))
                (leaf/'storage-kib.gz').write_bytes(gzip.compress(b'12 records'))
                data=storage.packed_record(7,dict(json=b'{"transport_only":false}',
                    verifier=b'bad',libbpf=b'xx',
                    **{'log-8388608.verifier.gz':gzip.compress(b'\0'*5)}))
                with tarfile.open(output/'record-storage-output.tar.gz','w:gz') as archive:
                    item=tarfile.TarInfo('7.records.tar.gz');item.size=len(data)
                    archive.addfile(item,io.BytesIO(data))
            original=storage.load_records
            def observations(path):
                for index,rows in original(path):
                    if path.name.endswith('-transport.tar.gz'):
                        rows=dict(rows,verifier=b'changed transport observation')
                    yield index,rows
            args=['record-storage','--raw',str(raw),'--work',str(root/'work'),
                '--report',str(report),'--image',str(root/'image'),
                '--frozen',str(frozen),'--source',str(source)]
            with patch.object(sys,'argv',args),patch.object(storage,'guest',side_effect=retained_guest) as guest, \
                    patch.object(storage,'load_records',side_effect=observations),patch('sys.stdout',io.StringIO()):
                storage.main()
            guest.assert_called_once()
            summary=json.loads(gzip.decompress((raw/'summary.json.gz').read_bytes()))
            self.assertEqual(summary['writer_returncode'],7)
            self.assertEqual(summary['synthetic_records'],1)
            self.assertEqual(summary['missing_records'],47)
            self.assertEqual(summary['uncompressed_log_bytes'],10)
            self.assertFalse(summary['all_payload_bytes_equal'])
            with (report/'frozen.csv').open() as stream:transport=next(csv.DictReader(stream))
            self.assertEqual(transport['changed_rows'],'1')
            self.assertEqual(transport['transport_rows_equal'],'0')
            retry=storage.check_retry_records(raw/'kvm/record-storage-output.tar.gz',64*1024*1024)
            self.assertEqual(retry,[dict(index=7,bytes=5,bytes_equal=False)])
            self.assertTrue((raw/'selected-transport.tar.gz').exists())

    def _terminal_authority_metadata_contract(self):
        from tools.eval.whole_image import scope_terminal_authority as terminal
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root/'source'; source.mkdir()
            header = b'function\tbtf_id\toffset\tsize\n'
            (source/'terminal-field-authority.json.gz').write_bytes(
                gzip.compress(b'{"units": []}', mtime=0))
            (source/'compilation-only.jsonl.gz').write_bytes(gzip.compress(
                b'{"id": 7, "function": "unfinished", "compiled": false}\n', mtime=0))
            actual = root/'actual.tsv.gz'; actual.write_bytes(gzip.compress(header, mtime=0))
            frozen = root/'frozen.json'; frozen.write_text('{"saved": ["unfinished"]}')
            config = root/'config.json'
            config.write_text(json.dumps(dict(source=str(source), functions=['unfinished'],
                prepared_before=str(actual), prepared_after=str(actual),
                actual_before=str(actual), frozen_names=str(frozen))))
            raw, report = root/'raw', root/'report'
            with patch.object(sys, 'argv', ['terminal-authority', '--config', str(config),
                    '--work', str(root/'work'), '--raw', str(raw), '--report', str(report)]), \
                 patch.object(subprocess, 'run', side_effect=AssertionError('unexpected collector')), \
                 patch.object(subprocess, 'Popen', side_effect=AssertionError('unexpected guest')):
                terminal.main()
            summary = json.loads((raw/'summary.json').read_text())
            self.assertEqual(summary, dict(class_functions=1, terminal_units=0,
                before_common_rows=0, after_common_rows=0, added_rows=0, removed_rows=0,
                new_KVM_runs=0, whole_terminal_replay=False, available_load_objects=0,
                changed_bound_tables=0,changed_bound_row_sets=0,projected_load_objects=0))
            self.assertEqual((raw/'summary.json').read_text(), json.dumps(summary, indent=2)+'\n')
            self.assertEqual(gzip.decompress((raw/'after.tsv.gz').read_bytes()), header)
            with (report/'F-terminal-units.csv').open() as stream:
                self.assertEqual(next(csv.DictReader(stream))['terminal_available'], 'False')
            with (report/'F-bound-fields.csv').open() as stream:
                self.assertEqual(next(csv.DictReader(stream))['load_object_available'], 'False')
            with (report/'F-frozen-fields.csv').open() as stream:
                self.assertEqual(next(csv.DictReader(stream))['verifier_binding_replay'], 'False')

            # Terminal metadata differences remain observations; source
            # projection failure stays unknown rather than a fabricated table.
            actual.write_bytes(gzip.compress(header+b'unfinished\t1\t0\t4\n'))
            prepared_after=root/'prepared-after.tsv.gz';prepared_after.write_bytes(gzip.compress(header))
            config_data=json.loads(config.read_text());config_data.update(prepared_after=str(prepared_after),collector_before='before-collector',collector_after='after-collector',BTF='unused')
            config.write_text(json.dumps(config_data))
            (source/'terminal-field-authority.json.gz').write_bytes(gzip.compress(b'{"units":[{"function":"unfinished"}]}'))
            (source/'compilation-only.jsonl.gz').write_bytes(gzip.compress(b'{"id":7,"function":"unfinished","compiled":true}\n'))
            (source/'units').mkdir();(source/'units/7.bc.gz').write_bytes(gzip.compress(b'synthetic collector input'))
            (source/'load-objects').mkdir();(source/'load-objects/7.o.gz').write_bytes(gzip.compress(b'unknown ELF metadata'))
            from types import SimpleNamespace
            def collect(argv,**kwargs):
                arm=argv[0].split('-')[0]
                Path(argv[argv.index('--table')+1]).write_text(arm+' scalar facts\n')
                Path(argv[argv.index('--report')+1]).write_text(arm+' site facts\n')
                Path(argv[argv.index('--load-table')+1]).write_bytes(header+(b'unfinished\t2\t8\t4\n' if arm=='before' else b''))
                return SimpleNamespace(returncode=0,stdout='',stderr='',check_returncode=lambda:None)
            with patch.object(sys,'argv',['terminal-authority','--config',str(config),'--work',str(root/'work'),'--raw',str(raw),'--report',str(report)]),patch.object(subprocess,'run',side_effect=collect),patch('sys.stdout',io.StringIO()):
                terminal.main()
            with (report/'F-terminal-class.csv').open() as stream:comparison=next(csv.DictReader(stream))
            self.assertEqual(comparison['before_matches_actual'],'False')
            self.assertEqual(comparison['removed_rows'],'2')
            with (report/'F-terminal-units.csv').open() as stream:observed=next(csv.DictReader(stream))
            self.assertEqual(observed['same_scalar_facts'],'False');self.assertEqual(observed['same_site_facts'],'False')
            summary=json.loads((raw/'summary.json').read_text())
            self.assertEqual(summary['removed_rows'],1);self.assertEqual(summary['projected_load_objects'],0)
            with (report/'F-bound-fields.csv').open() as stream:projection=next(csv.DictReader(stream))
            self.assertEqual(projection['load_object_available'],'True');self.assertEqual(projection['projection_available'],'False')
        from tools.eval.whole_image.scope_fields import ONE,FieldTables
        import tarfile
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);output=root/'output';output.mkdir()
            loader=root/'loader'
            loader.write_text(r'''#!/bin/sh
printf '{"rc":0}\n' > "$2.json"
printf 'verifier raw bytes' > "$2.verifier"
printf 'retry raw bytes' > "$2.log-8.verifier"
printf '{"rc":0}\n' > "$2.log-8.json"
printf 'libbpf raw bytes\n'
''')
            loader.chmod(0o755)
            script=root/'one.sh';script.write_text(ONE.replace('/output',str(output)).replace('/loader',str(loader)))
            subprocess.run(['/bin/busybox','sh','-n',str(script)],check=True)
            subprocess.run(['/bin/busybox','sh',str(script),'7','1'],check=True)
            self.assertEqual((output/'7.verifier').read_bytes(),b'verifier raw bytes')
            self.assertEqual((output/'7.log-8.verifier').read_bytes(),b'retry raw bytes')
            self.assertEqual(gzip.decompress((output/'7.log-8.verifier.gz').read_bytes()),b'retry raw bytes')
            with tarfile.open(output/'7.records.tar.gz','r:gz') as archive:
                self.assertEqual(archive.extractfile('7.verifier').read(),b'verifier raw bytes')
                self.assertEqual(archive.extractfile('7.log-8.verifier').read(),b'retry raw bytes')
            fields=root/'field-authority.tsv.gz';fields.write_bytes(gzip.compress(b'function\tbtf_id\toffset\tsize\n'))
            linked=root/'link/7';linked.mkdir(parents=True)
            (linked/'field-authority.tsv.gz').write_bytes(gzip.compress(b'wrong header\nrow retained for actual parser\n'))
            table=FieldTables(root)
            self.assertIn(b'wrong header',table.suffix(7))

    def _tier_projection_stream_contracts(self):
        from tools.eval.whole_image import tiers
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, entries = root/'source.jsonl.gz', root/'entries.jsonl.gz'
            row = dict(function='μ,f', compiled=True, admitted=True,
                closure_complete=True, verifier_scope_options=['A'], verifier_tier_complete=False)
            def lines(path, records):
                path.write_bytes(gzip.compress(''.join(json.dumps(r)+'\n' for r in records).encode(), mtime=0))
            def table(path):
                with path.open() as stream:
                    return list(csv.DictReader(stream))
            lines(source, [row, dict(function='g', compiled=False)])
            lines(entries, [dict(function='μ,f', linked=False), dict(function='μ,f', linked=True)])
            frozen = root/'frozen.json'
            frozen.write_text(json.dumps(dict(cohort=['μ,f', 'g', 'absent'])))
            result = tiers.project(source, entries, root/'out', frozen)
            self.assertEqual(result['groups'], dict(
                A=dict(functions=1, compiled=1, own_body_admitted=1,
                       closure_complete=1, verified_linked=1),
                unrecorded=dict(functions=1, compiled=0, own_body_admitted=0,
                                closure_complete=0, verified_linked=0)))
            self.assertEqual(table(root/'out/functions-01.csv')[0]['recorded_scope_options'], 'A')
            self.assertEqual(table(root/'out/functions-01.csv')[0]['scope_record_complete'], '0')
            self.assertEqual(table(root/'out/frozen-cohort.csv')[-1], dict(
                function='absent', present_in_census='0', verified_linked='0'))
            # Unmatched entry rows do not suppress the source projection.
            lines(entries, [dict(function='outside', linked=True)])
            tiers.project(source, entries, root/'outside')
            self.assertEqual(len(table(root/'outside/functions-01.csv')), 2)
            self.assertTrue((root/'outside/results.csv').exists())
            # Duplicate source records remain in their page; an actual later
            # malformed JSON record still reports the decoder's own failure.
            source.write_bytes(gzip.compress((json.dumps(row)+'\n').encode()*2+b'{\n', mtime=0))
            with self.assertRaises(json.JSONDecodeError):
                tiers.project(source, None, root/'duplicate')
            self.assertEqual(len(table(root/'duplicate/functions-01.csv')), 2)
            lines(source, [row, row])
            result = tiers.project(source, None, root/'repeated')
            self.assertEqual(result['functions'], 1)
            self.assertEqual(result['groups']['A']['functions'], 2)
            lines(source, [dict(function='f'+str(i)) for i in range(4001)])
            result = tiers.project(source, None, root/'pages')
            self.assertEqual(result['functions'], 4001)
            self.assertEqual([len(table(path)) for path in sorted((root/'pages').glob('functions-*.csv'))], [4000, 1])
            census = root/'census'; census.mkdir()
            (census/'diagnostics.json').write_text(json.dumps([
                dict(object='quiet.o', function='quiet', status='verified', log_level=0,
                     diagnostic='verification time 1 usec\nprocessed 2 insns\n',
                     source_invariant_metadata=True),
                dict(object='named.o', function='named', status='verified', log_level=2,
                     diagnostic="func#0 relies on verifier option C; name='named'\n"),
                dict(object='failed.o', function='failed', status='rejected', log_level=2,
                     diagnostic="func#0 relies on verifier option B; name='failed'\n")]))
            summary = tiers.project_census_scopes('retained', census, root/'scope')
            self.assertEqual(summary['verified_entries'], 2)
            self.assertEqual(summary['verified_without_named_notes'], 1)
            self.assertIsNone(summary['exact_reliance_counts'])
            options = {r['option']: r for r in table(root/'scope/retained/options.csv')}
            self.assertEqual(options['C']['observed_entry_uses'], '1')
            self.assertEqual(options['B']['observed_entry_uses'], '0')
            self.assertEqual(options['B']['metadata_present_entries'], '1')
            self.assertEqual(options['B']['exact_reliance_count'], '')
            invoked = subprocess.run([sys.executable, '-m', 'tools.eval', 'tiers',
                '--census', 'retained='+str(census), '--out', str(root/'cli-scope')],
                check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(invoked.stdout)[0]['verified_entries'], 2)
            (census/'diagnostics.json').write_text(json.dumps([
                dict(object='none.o',function='none',status='verified',log_level=15,
                     diagnostic='processed 1 insns\n',log_truncated=False),
                dict(object='used.o',function='used',status='verified',log_level=15,
                     diagnostic="func#0 relies on verifier option C; name='used'\n"
                                'relies on verifier option A: probe-safe scalar read\n',log_truncated=False)]))
            complete = tiers.project_census_scopes('verbose', census, root/'scope')
            self.assertEqual(complete['zero_option_entries'], 1)
            self.assertEqual(complete['complete_option_records'], 2)
            self.assertEqual(complete['exact_reliance_counts'], dict(A=1,B=0,C=1,D=0,E=0,F=0))
            partial = tiers.project_census_scopes('logged-five', census, root/'scope', 'ABCDE')
            self.assertEqual(partial['exact_reliance_counts'], dict(A=1,B=0,C=1,D=0,E=0,F=None))
            self.assertEqual(partial['zero_logged_option_entries'], 1)
            self.assertIsNone(partial['zero_option_entries'])
            # LEVEL1 is a valid proof request, but success pops its history.
            # Its statistics cannot establish zero option reliance.
            (census/'diagnostics.json').write_text(json.dumps([
                dict(object='level1.o',function='level1',status='verified',log_level=13,
                     diagnostic='processed 1 insns\n',log_truncated=False)]))
            popped = tiers.project_census_scopes('popped', census, root/'scope')
            self.assertEqual(popped['complete_option_records'], 0)
            self.assertIsNone(popped['zero_option_entries'])
            self.assertIsNone(popped['exact_reliance_counts'])

    def _report_json_lines_contracts(self):
        from tools.eval.whole_image import (kernel_comparison, scope_follow,
            scope_results, scope_report, scope_compiler_report, scope_callx_report,
            scope_failures, scope_argument_records, object_closure,scope_interval,scope_records,scope_source_arguments)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def lines(path, values):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(gzip.compress(''.join(json.dumps(row)+'\n'
                    for row in values).encode(), mtime=0))
            def packed(path, value):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(gzip.compress(json.dumps(value).encode(), mtime=0))
            def table(path):
                with path.open() as stream:
                    return list(csv.DictReader(stream))
            source, raw, out = root/'source', root/'raw', root/'out'
            raw.mkdir(); out.mkdir()
            rows = [dict(id='2', function='μ,f', compiled=True, compiler_stage='compiled'),
                    dict(id='1', function='g', compiled=False, compiler_stage='backend',
                         compiler_cause='unsupported construct')]
            lines(source/'per-function.jsonl.gz', rows)
            expected = {r['function']: {key:r.get(key) for key in
                kernel_comparison.VERDICT_FIELDS} for r in rows}
            self.assertEqual(kernel_comparison.rows(source), expected)
            # Report inputs can differ; actual rows still supply each count.
            # A missing row stays null and cannot become a verdict gain/loss.
            other = root/'comparison'
            metric_row = dict(function='shared', compiled=True, admitted=False,
                              closure_complete=False, own_body_verdict='rejected')
            lines(source/'per-function.jsonl.gz', [metric_row, dict(metric_row,function='old-only')])
            lines(other/'per-function.jsonl.gz', [dict(metric_row,admitted=True), dict(metric_row,function='new-only')])
            packed(source/'identity.json.gz',dict(input={'image.bzImage':'old-image','vmlinux.btf':'old-btf'}))
            packed(other/'identity.json.gz',dict(input={'image.bzImage':'new-image','vmlinux.btf':'new-btf'}))
            # Summary and audit receipts are not prerequisites of this reader.
            result, joined = kernel_comparison.compare(source,other)
            self.assertEqual(result['stock_counts']['admitted'],0)
            self.assertEqual(result['l1_counts']['admitted'],1)
            self.assertEqual(result['changes']['admitted'],dict(net=1,gained=['shared'],lost=[]))
            by_name={row['function']:row for row in joined}
            self.assertIsNone(by_name['old-only']['l1'])
            self.assertIsNone(by_name['new-only']['stock'])
            lines(source/'per-function.jsonl.gz', rows)
            self.assertEqual(scope_follow.identifiers(source/'per-function.jsonl.gz'), {1, 2})
            self.assertEqual(object_closure.published_rows(source), (rows, None))
            snapshot = dict(batch=1, counts=dict(completed=2))
            packed(source/'stream-publication.json.gz', snapshot)
            lines(source/'batches/0000/per-function.jsonl.gz', rows[:1])
            lines(source/'batches/0001/per-function.jsonl.gz', rows[1:])
            lines(source/'batches/0002/per-function.jsonl.gz', [dict(function='unpublished')])
            self.assertEqual(object_closure.published_rows(source), (rows, snapshot))
            packed(source/'stream-publication.json.gz', dict(batch=1, counts=dict(completed=3)))
            observed, snapshot = object_closure.published_rows(source)
            self.assertEqual(observed, rows)
            self.assertEqual(snapshot['counts']['completed'], 3)
            packed(source/'summary.json.gz', dict(denominator=2, measured=2))
            projected, originals = scope_failures.census_rows(source)
            self.assertEqual(originals, {'μ,f', 'g'})
            self.assertEqual([r['rc'] for r in projected], [None, None])
            packed(source/'summary.json.gz', dict(denominator=2, measured=1))
            observations={}
            partial, names = scope_failures.census_rows(source, observations=observations)
            self.assertEqual(partial,projected)
            self.assertEqual(observations['summary']['measured'],1)
            lines(source/'auxiliary-functions.jsonl.gz',[rows[0]])
            helpers,_=scope_failures.census_rows(source,True,observations)
            self.assertEqual(len(helpers),3)
            self.assertIsNone(observations['inventory'])
            selected=source/'selected.jsonl.gz';lines(selected,rows)
            configuration=root/'scope-selection.json'
            configuration.write_text(json.dumps(dict(outcomes=str(selected),include_helpers=True,applied_options='')))
            with patch.object(sys,'argv',['scope-failures','--config',str(configuration),'--out',str(root/'selected-report')]):
                scope_failures.main()
            selected_counts=json.loads((root/'selected-report/counts.json').read_text())
            self.assertFalse(selected_counts['whole_image'])
            from tools.eval.whole_image import scope_compile_failures as compiler
            pairs=[dict(function='g',before_compiled='True',A_compiled='False',A_stage='stale'),
                   dict(function='new-name',before_compiled='False',A_compiled='False',A_stage='stale'),
                   dict(function='new-name',before_compiled='True',A_compiled='True',A_stage='compiled')]
            changed=compiler.apply_compiler_pairs(rows,pairs,'A',lambda pair:dict(compiled=True,stage='compiled',diagnostic='actual backend result'))
            self.assertEqual([row['function'] for row in changed],['μ,f','g','new-name'])
            self.assertTrue(all(row['compiled'] for row in changed))
            classes,projection,compiled=compiler.summarize(changed,{'μ,f','g','new-name','unobserved'}, {}, {})
            self.assertEqual(classes,[])
            self.assertEqual(next(row['functions'] for row in projection if row['compiler_state']=='not_recorded'),1)
            lines(source/'compilation-only.jsonl.gz',changed)
            packed(source/'compiler-checkpoint.json.gz',dict(original_denominator=99,inventory=999,compiled_originals=999))
            originals_csv=root/'requested-originals.tsv.gz'
            originals_csv.write_bytes(gzip.compress('function\nμ,f\ng\nnew-name\nunobserved\n'.encode()))
            writes=root/'writes.tsv.gz';writes.write_bytes(gzip.compress(b'function\tbtf_id\tsource\n'))
            loops=root/'loops.jsonl.gz';lines(loops,[])
            baseline_rows=root/'baseline.jsonl.gz';lines(baseline_rows,[*rows,dict(function='unobserved',compiled=True)])
            cohorts=root/'cohorts.json';cohorts.write_text(json.dumps(dict(requested=['μ,f','g','new-name','unobserved'])))
            compiler_configuration=root/'compiler-selection.json'
            compiler_configuration.write_text(json.dumps(dict(census=str(source),originals=str(originals_csv),
                write_types=str(writes),loop_contracts=str(loops),baseline=str(source),
                baseline_compilation=str(baseline_rows),names=str(cohorts))))
            compiler_out=root/'compiler-report'
            with patch.object(sys,'argv',['scope-compile-failures','--config',str(compiler_configuration),'--out',str(compiler_out)]):
                compiler.main()
            observed_counts=json.loads((compiler_out/'counts.json').read_text())
            self.assertEqual(observed_counts['unobserved_originals'],1)
            self.assertEqual(observed_counts['failed_originals'],0)
            self.assertEqual(observed_counts['compiler_gains'],1)
            self.assertEqual(observed_counts['compiler_losses'],0)
            self.assertEqual(table(compiler_out/'failure-classes.csv'),[])

            from tools.eval.whole_image.retention import bundle_raw
            from zipfile import ZipFile
            original_raw=root/'retain-raw';original_raw.mkdir()
            (original_raw/'first.log').write_bytes(b'first observation')
            bundle_raw(original_raw)
            self.assertEqual((original_raw/'first.log').read_bytes(),b'first observation')
            target=original_raw.with_suffix('.zip')
            with ZipFile(target) as archive:self.assertEqual(archive.read('first.log'),b'first observation')
            (original_raw/'second.log').write_bytes(b'second observation')
            bundle_raw(original_raw)
            with ZipFile(target) as archive:self.assertEqual(archive.read('second.log'),b'second observation')
            previous=list(root.glob('retain-raw-previous-*.zip'));self.assertEqual(len(previous),1)
            with ZipFile(previous[0]) as archive:self.assertEqual(archive.read('first.log'),b'first observation')
            (original_raw/'third.log').write_bytes(b'third observation')
            with patch.object(ZipFile,'write',side_effect=OSError('fixture archive write failure')):
                with self.assertRaisesRegex(OSError,'fixture archive write failure'):bundle_raw(original_raw)
            self.assertTrue(original_raw.with_suffix('.zip.tmp').exists())
            self.assertEqual((original_raw/'third.log').read_bytes(),b'third observation')
            from tools.eval.whole_image.retention import preserve_archived_metadata
            import tarfile
            archive_path=root/'diagnostic-run.tar.gz';history=root/'history';history.mkdir()
            with tarfile.open(archive_path,'w:gz') as archive:
                payload=gzip.compress(b'{"diagnostic":true,"measured":1}')
                member=tarfile.TarInfo('diagnostic-run/summary.json.gz');member.size=len(payload)
                archive.addfile(member,io.BytesIO(payload))
            self.assertTrue(preserve_archived_metadata(archive_path,history))
            self.assertTrue(archive_path.exists())
            with tarfile.open(history/archive_path.name,'r:gz') as archive:
                diagnostic=json.loads(gzip.decompress(archive.extractfile('summary.json.gz').read()))
            self.assertTrue(diagnostic['diagnostic']);self.assertEqual(diagnostic['measured'],1)

            interval_source=root/'interval-source'
            lines(interval_source/'compilation-only.jsonl.gz',[dict(id=1,function='observed',compiled=True)])
            (interval_source/'function-debug-names.tsv.gz').write_bytes(gzip.compress(b'observed\tobserved\n'))
            (interval_source/'source-names.gz').write_bytes(gzip.compress(b'observed\tsource.c\n'))
            packed(interval_source/'load-dependency-refusals.json.gz',dict(rows=[dict(id=1,callees=['callee'])]))
            baseline_path=root/'interval-baseline.jsonl.gz'
            lines(baseline_path,[dict(id=1,function='observed',compiled=True,rc=1,admitted=False,own_body_verdict='rejected')])
            frozen_path=root/'interval-frozen.json.gz';packed(frozen_path,dict(cohort=['observed','new-name']))
            interval_cases=root/'interval-cases'
            outcomes=[dict(id=1,function='observed',rc=0,own_body_verdict='admitted'),
                      dict(id=1,function='renamed',rc=None,own_body_verdict='not_checked'),
                      dict(id=99,function='new-name',rc=0,own_body_verdict='admitted')]
            for number,saved_rows in [(1,outcomes),(2,outcomes[:1])]:
                folder=interval_cases/'ready-verification'/f'A-follow-{number:04d}'
                lines(folder/'functions.jsonl.gz',saved_rows)
                lines(folder/'selection.jsonl.gz',[dict(id=123,function='requested-other')])
                packed(folder/'summary.json.gz',dict(programs=999,verification=dict(reused=0,fresh_verdicts=999)))
            interval_config=root/'interval.json';interval_config.write_text(json.dumps(dict(source=str(interval_source),
                baseline_inputs=[str(baseline_path)],frozen=str(frozen_path),options=dict(A=dict(raw=str(interval_cases),first=1,last=2)))))
            interval_raw=root/'interval-raw';interval_report=root/'interval-report'
            with patch.object(sys,'argv',['scope-interval','--config',str(interval_config),'--raw',str(interval_raw),'--report',str(interval_report)]):
                scope_interval.main()
            actual=table(interval_report/'results.csv')[0]
            self.assertEqual(actual['programs'],'4');self.assertEqual(actual['own_gains'],'2')
            self.assertEqual(actual['own_losses'],'0');self.assertEqual(actual['complete_load_gains'],'2')
            self.assertEqual(actual['newly_compiled_roots'],'0')
            interval_rows=table(interval_report/'functions.csv')
            renamed=next(row for row in interval_rows if row['function']=='renamed')
            self.assertEqual(renamed['before_compiled'],'');self.assertEqual(renamed['complete_load'],'')
            batches=scope_interval.read(interval_raw/'batches.json.gz')
            self.assertFalse(batches[0]['selection_matches']);self.assertEqual(batches[0]['programs'],999)
            self.assertEqual(batches[0]['observed_programs'],3);self.assertEqual(batches[0]['repeated_indices'],1)
            self.assertEqual(batches[1]['overlap_ids'],[1])
            # Actual tar/gzip records exercise mismatch reporting without
            # claiming that this synthetic host fixture ran a guest.
            archive_dir=root/'readback-cases';(archive_dir/'kvm').mkdir(parents=True)
            archive_path=archive_dir/'kvm/control-output.tar.gz'
            with tarfile.open(archive_path,'w:gz') as archive:
                for payload in [dict(json=b'{"rc":1}',verifier=b'',libbpf=b''),
                                dict(json=b'{"rc":0}',verifier=b"Func#0 ('observed') is safe for any args that match its prototype\n",libbpf=b'')]:
                    for kind,body in payload.items():
                        member=tarfile.TarInfo('1.'+kind);member.size=len(body);archive.addfile(member,io.BytesIO(body))
            packed(archive_dir/'kvm/control-command.json.gz',dict(argv=['synthetic-qemu','-smp','2','-m','2048']))
            readback_root=root/'interval-readback';readback_root.mkdir()
            decoded,archives=scope_interval.readback(dict(options=dict(A=dict(raw=str(archive_dir)))),
                [dict(option='A',id=1,function='observed',rc=1,own_body_verdict='rejected',load_class='fixture')],readback_root)
            self.assertEqual(archives,1);self.assertFalse(decoded[0]['outcomes_equal'])
            self.assertEqual(decoded[0]['raw_rc'],0)
            details=scope_interval.read(readback_root/'original-archives.json.gz')[0]
            self.assertEqual([row['matches_cache'] for row in details['payload_observations']],[False,True])
            self.assertEqual(details['unobserved_ids'],[])
            with patch.object(scope_results, 'context_records') as attach:
                self.assertFalse(scope_results.recover_context(source, {}))
                lines(source/'scope/context-records.jsonl.gz', rows)
                self.assertTrue(scope_results.recover_context(source, {}))
                attach.assert_called_once_with(rows, {})
                (source/'scope/context-records.jsonl.gz').write_bytes(gzip.compress(b'{\n', mtime=0))
                self.assertFalse(scope_results.recover_context(source, {}))
            lines(source/'per-function.jsonl.gz', [rows[0], rows[0]])
            self.assertEqual(kernel_comparison.rows(source), {'μ,f': expected['μ,f']})
            lines(source/'per-function.jsonl.gz', [None])
            with self.assertRaises(TypeError):
                kernel_comparison.rows(source)
            lines(source/'per-function.jsonl.gz', rows)
            saved = root/'saved'; batch = root/'batch'; batch.mkdir()
            outcomes = [dict(id=2, rc=0, verification='admitted'),
                        dict(id=1, rc=1, verification='rejected', own_body_verdict='rejected')]
            lines(saved/'functions.jsonl.gz', outcomes)
            summary = dict(programs=2, own_body_admitted=1, complete_loads=1,
                           verification=dict(reused=1, fresh_verdicts=1))
            packed(saved/'summary.json.gz', summary)
            self.assertEqual(scope_follow.publish('A', raw, batch, saved), (outcomes, summary))
            self.assertEqual(table(batch/'failures.csv'), [dict(rank='1',
                load_failure_class='rejected', own_body_verdict='rejected', programs='1', whole_image='False')])
            for mode in ('A', 'B'):
                lines(raw/(mode+'-source.jsonl.gz'), [dict(function=r['function'],
                    **{mode+'_candidates': r['compiled']}) for r in rows])
                packed(raw/(mode+'-source-structural-hash.json.gz'), dict(stdout='same', stderr=''))
            packed(raw/'original-source-structural-hash.json.gz', dict(stdout='same', stderr=''))
            packed(raw/'C-before-preparation/calls.json.gz', dict(
                defined_functions=[r['function'] for r in rows], calls=[
                    dict(function='μ,f', status='candidate_emitted')]))
            lines(raw/'D-0.jsonl.gz', [dict(function='μ,f', D_candidate=True)])
            packed(raw/'D-codegen-summary.json.gz', dict(compiled=1))
            packed(root/'frozen.json.gz', dict(cohort=['μ,f', 'g', 'absent']))
            config = root/'config.json'
            config.write_text(json.dumps(dict(source_run=str(source), raw=str(raw),
                frozen_names=str(root/'frozen.json.gz'), jobs=1)))
            with patch.object(sys, 'argv', ['scope-report', '--config', str(config), '--report', str(out)]), \
                    patch('sys.stdout', io.StringIO()):
                scope_report.main()
            status = table(out/'scope-status-00.csv')
            self.assertEqual([(r['id'], r['function'], r['D_compiled']) for r in status],
                             [('1', 'g', ''), ('2', 'μ,f', 'True')])
            candidates = table(out/'step2-candidates.csv')
            self.assertEqual([r['candidate_functions'] for r in candidates], ['1']*4)
            self.assertEqual([r['scanned_originals'] for r in candidates], ['2', '2', '2', '1'])
            lines(source/'compilation-only.jsonl.gz', [None, {}, *rows])
            (source/'source-names.gz').write_bytes(gzip.compress('μ,f\t2\ng\t1\n'.encode(), mtime=0))
            with patch.object(sys, 'argv', ['compiler-report', '--config', str(config),
                    '--unchanged', 'D', '--report', str(out)]), patch('sys.stdout', io.StringIO()):
                scope_compiler_report.main()
            whole = table(out/'compiler-whole-image.csv')
            self.assertEqual([(r['scope'], r['functions'], r['compiled']) for r in whole],
                             [('originals', '2', '1'), ('helpers', '0', '0')])
            lines(raw/'A-source.jsonl.gz',[dict(function='g',A_candidates=1)])
            lines(raw/'D-0.jsonl.gz',[dict(function='outside',D_candidate=True)])
            with patch.object(sys,'argv',['scope-report','--config',str(config),'--report',str(out)]),patch('sys.stdout',io.StringIO()):
                scope_report.main()
            candidates={row['option']:row for row in table(out/'step2-candidates.csv')}
            self.assertEqual(candidates['A']['scanned_originals'],'1')
            self.assertEqual(candidates['A']['unscanned_originals'],'1')
            self.assertEqual(candidates['D']['scanned_originals'],'0')
            self.assertEqual(candidates['D']['additional_observations'],'1')
            self.assertEqual(next(row['A_source'] for row in table(out/'scope-status-00.csv') if row['function']=='μ,f'),'')
            (source/'source-names.gz').write_bytes(gzip.compress('μ,f\t2\ng\t1\nunobserved\t99\n'.encode()))
            comparison=root/'compiler-pairs.csv';comparison.write_text('function,before_compiled,A_compiled\ng,True,True\nnew-helper,False,True\n')
            with patch.object(sys,'argv',['compiler-report','--config',str(config),'--comparison','A='+str(comparison),'--report',str(out)]),patch('sys.stdout',io.StringIO()):
                scope_compiler_report.main()
            whole={row['scope']:row for row in table(out/'compiler-whole-image.csv')}
            self.assertEqual(whole['originals']['functions'],'3')
            self.assertEqual(whole['originals']['before_observed'],'2')
            self.assertEqual(whole['originals']['compiler_gains'],'1')
            self.assertEqual(whole['originals']['compiler_losses'],'0')
            self.assertEqual(whole['originals']['before_label_disagreements'],'1')
            self.assertEqual(whole['unclassified']['compiled'],'1')
            self.assertEqual(whole['unclassified']['compiler_gains'],'0')
            from tools.eval.whole_image import scope_snapshot
            prior=[dict(id=1,function='same',compiled=True),dict(id=1,function='same',compiled=False)]
            latest=dict(id=1,function='same',compiled=True,own_body_verdict='admitted',load_verification='admitted',rc=0)
            self.assertEqual(scope_snapshot.extend(prior,[latest]),[latest])
            self.assertEqual(scope_snapshot.before_rows({'same':prior[0]},[dict(function='same',callees=['callee'])],[latest]),{'same':latest})
            unknown=dict(id=1,function='same',compiled=True,own_body_verdict='not_checked')
            delta=scope_snapshot.delta([unknown],{'same':latest})
            self.assertEqual(delta['own_loss'],0);self.assertEqual(delta['load_loss'],0)
            self.assertEqual(delta['own_known_pairs'],0)
            # Metadata reports preserve partial/outside observations without
            # declaring their source compilation or input bytes verified.
            lines(raw/'A-source.jsonl.gz',[dict(function='outside',status='observed',A_candidates=1)])
            with patch.object(sys,'argv',['source-arguments','--config',str(config),'--source',str(root/'unused.bc'),
                    '--tool','/usr/bin/true','--work',str(root/'metadata-work'),'--raw',str(raw),'--report',str(out),'--mode','A','--read-saved']),patch('sys.stdout',io.StringIO()):
                scope_source_arguments.main()
            metadata=scope_interval.read(raw/'A-source-summary.json.gz')
            self.assertEqual(metadata['originals'],0);self.assertEqual(metadata['unobserved_originals'],2)
            self.assertEqual(metadata['unclassified_rows'],1);self.assertEqual(metadata['compiled_originals'],0)
            unit_folder=root/'metadata-units';unit_folder.mkdir();(unit_folder/'1.bc.gz').write_bytes(gzip.compress(b'synthetic metadata input'))
            empty_units=root/'empty-units';empty_units.mkdir()
            from types import SimpleNamespace
            observed_rows=[dict(id=99,function='outside',scope_record_status='absent')]
            command=SimpleNamespace(stdout=(json.dumps(observed_rows[0])+'\n').encode(),stderr=b'',returncode=0,check_returncode=lambda:None)
            empty_command=SimpleNamespace(stdout=b'',stderr=b'',returncode=0,check_returncode=lambda:None)
            metadata_report=root/'metadata-report'
            with patch.object(sys,'argv',['scope-records','--tool','/usr/bin/true','--source',str(source),
                    '--frozen',str(root/'frozen.json.gz'),'--raw',str(root/'metadata-raw'),'--work',str(root/'metadata-work'),
                    '--out',str(metadata_report),'--units','same='+str(unit_folder),'--units','same='+str(empty_units)]),                    patch.object(scope_records.subprocess,'run',side_effect=[command,empty_command]),patch('sys.stdout',io.StringIO()):
                scope_records.main()
            observed=table(metadata_report/'same-functions-00.csv')[0]
            self.assertEqual(observed['function'],'outside');self.assertEqual(observed['input_bytes_unchanged'] if 'input_bytes_unchanged' in observed else '', '')
            self.assertEqual(table(metadata_report/'results.csv')[0]['input_bytes_unchanged'],'')
            self.assertTrue((root/'metadata-raw/same-1.jsonl.gz').exists())
            # The indirect-call report skips false records in both inventories.
            lines(source/'scope/context-records.jsonl.gz', [None, {},
                dict(function='μ,f', D_candidate=True)])
            class_raw, retained = root/'class', root/'retained'
            class_raw.mkdir(); retained.mkdir()
            facts = [dict(function=r['function'], source_id=r['id'], mode=mode,
                compiled=r['compiled'], stage=r['compiler_stage']) for mode in ('before', 'after') for r in rows]
            (class_raw/'compilation.json').write_text(json.dumps(facts))
            (root/'selection.json').write_text(json.dumps(rows))
            (root/'scope.jsonl').write_text(json.dumps(dict(function='μ,f', D_candidate=True))+'\n')
            (root/'frozen.json').write_text(json.dumps(dict(cohort=['μ,f', 'g'])))
            (retained/'functions.jsonl').write_text(json.dumps(dict(function='μ,f',
                source_id=2, compiled_after=True, ELF_equal=True, preserved_calls=1))+'\n')
            (retained/'summary.json').write_text(json.dumps([dict(cohort='all', names=1)]))
            config.write_text(json.dumps(dict(source=str(source), class_raw=str(class_raw),
                selection=str(root/'selection.json'), class_scope=str(root/'scope.jsonl'),
                frozen=str(root/'frozen.json'), retained_raw=str(retained),
                retained_new_backend_raw=str(retained))))
            with patch.object(sys, 'argv', ['callx-report', '--config', str(config), '--out', str(out)]), \
                    patch('sys.stdout', io.StringIO()):
                scope_callx_report.main()
            self.assertEqual([(r['function'],r['observed_tier']) for r in table(out/'functions.csv')],
                             [('g','uncompiled'),('μ,f','D')])
            self.assertEqual(table(out/'all_retained-functions-001.csv')[0]['observed_tier'],'D')
            (class_raw/'compilation.json').write_text(json.dumps([row for row in facts if row['mode']=='before']))
            (root/'scope.jsonl').write_text('')
            with patch.object(sys,'argv',['scope-callx-report','--config',str(config),'--out',str(out)]),patch('sys.stdout',io.StringIO()):
                scope_callx_report.main()
            partial=table(out/'functions.csv')
            self.assertTrue(all(row['after_compiled']=='' and row['observed_tier']=='unrecorded' for row in partial))
            self.assertEqual(table(out/'results.csv')[0]['losses'],'0')
            self.assertEqual(table(out/'failure-classes.csv'),[])

            from tools.eval.whole_image import scope_native_report
            native_raw=root/'native-reader';native_raw.mkdir()
            native_source=root/'native-source';lines(native_source/'compilation-only.jsonl.gz',rows)
            (native_raw/'selection.json').write_text(json.dumps([dict(function='g',native_caller=True),dict(function='μ,f',native_caller=False)]))
            (native_raw/'current-image-compile').mkdir();(native_raw/'native-abi').mkdir();(native_raw/'scope-records').mkdir()
            (native_raw/'current-image-compile/compilation.json').write_text(json.dumps([*facts[:2],facts[2]]))
            (native_raw/'current-image-registration.json').write_text(json.dumps(dict(existing=0,additional=1,entries=[dict(function='g',native_symbol='missing-abi',status='selected')])))
            for name in ('entry-owners','owner-retained-entries'):(native_raw/'native-abi'/f'{name}.json').write_text('[]')
            def native_record(label,leaf,body):
                path=native_raw/label/'fixture'/(leaf+'.gz');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(body.encode()))
            for label in ('callx-controls-final','abi-controls-final'):
                native_record(label,'launch.rc','7')
                native_record(label,'kernel.log','native kfunc set: count=999 registration=-1 replacement=0\n')
            native_record('callx-controls-final','results.csv','program,load_rc,passed\npartial,1,0\n')
            native_record('abi-controls-final','results.csv','oracle_errors,mismatches,native_comparisons\n1,2,3\n')
            native_record('callx-controls-final','probe.stderr','no completed fixture counter observation')
            native_config=root/'native-config.json';native_config.write_text(json.dumps(dict(source=str(native_source),frozen=str(root/'frozen.json'))))
            native_out=root/'native-report'
            with patch.object(sys,'argv',['native-report','--config',str(native_config),'--raw',str(native_raw),'--out',str(native_out)]),patch('sys.stdout',io.StringIO()):
                scope_native_report.main()
            self.assertEqual(table(native_out/'losses.csv'),[])
            observations=table(native_out/'kvm.csv')
            self.assertEqual(observations[0]['passed'],'0');self.assertEqual(observations[0]['fixture_rc'],'7')
            self.assertEqual(observations[-1]['passed'],'');self.assertEqual(observations[-1]['comparisons'],'')
            self.assertEqual(table(native_out/'registration.csv')[0]['count'],'999')
            self.assertEqual(table(native_out/'registration.csv')[0]['registration'],'-1')
            self.assertEqual(next(row['losses'] for row in table(native_out/'results.csv') if row['metric']=='compiled functions'),'0')
            from tools.eval.whole_image import scope_integer_record_report
            (native_raw/'all').mkdir();(native_raw/'family').mkdir()
            (native_raw/'all/compilation.json').write_text(json.dumps(facts[:2]));(native_raw/'all/pairs.json').write_text('[]')
            (native_raw/'family/compilation.json').write_text(json.dumps(facts[:1]))
            (native_raw/'before-scopes.json').write_text(json.dumps([dict(native_symbol='before-only',physical_type='i32')]))
            (native_raw/'after-scopes.json').write_text(json.dumps([dict(native_symbol='after-only',physical_type='i64')]))
            (native_raw/'native-physical.json').write_text('[]')
            for mode in ('before','after'):
                folder=native_raw/'record-fixture'/mode/'records';folder.mkdir(parents=True)
                for leaf,body in [('module.rc','3'),('probe.rc','4'),('results.csv','program,passed,mismatches\npartial,0,2\n')]:
                    (folder/(leaf+'.gz')).write_bytes(gzip.compress(body.encode()))
            integer_config=root/'integer-report.json';integer_config.write_text(json.dumps(dict(selection=str(native_raw/'selection.json'),
                scope_reader='/usr/bin/false',frozen=str(root/'frozen.json'),fixture='record-fixture')))
            integer_out=root/'integer-report'
            with patch.object(sys,'argv',['integer-report','--config',str(integer_config),'--raw',str(native_raw),'--out',str(integer_out)]),patch('sys.stdout',io.StringIO()):
                scope_integer_record_report.main()
            self.assertEqual(next(row['losses'] for row in table(integer_out/'results.csv') if row['metric']=='compiled functions'),'0')
            self.assertEqual(table(integer_out/'kvm.csv')[0]['module_rc'],'3')
            self.assertEqual(table(integer_out/'kvm.csv')[0]['probe_rc'],'4')
            self.assertEqual(table(integer_out/'kvm.csv')[0]['passed'],'0')
            self.assertEqual(table(integer_out/'preparation-order.csv')[0]['physical_signatures_observed'],'0')
            frozen_record=table(integer_out/'frozen.csv')[0]
            self.assertEqual(frozen_record['before_compiled'],'1');self.assertEqual(frozen_record['unobserved_after'],'2')
            from tools.eval.whole_image.read_call_free_closure import readback as closure_observations
            closure_raw=root/'closure-raw';closure_out=root/'closure-out';closure_raw.mkdir();closure_out.mkdir()
            (closure_out/'functions.csv').write_text('function,closure_complete\nx,1\ny,1\n')
            proof=dict(function='x',id=1,source_facts=dict(internal_callees=['callee'],donor_calls='1',indirect_calls='1',asm_sites='1'),
                source_dependencies=dict(callees=['callee'],indirect='1',assembly='1'),load=dict(rc=1,stage='failed'),
                verifier_global_name='other',verifier_global_line='',shape=dict(code_hex='90'),
                LLVM=dict(root=dict(Name=dict(Name='x'),Type=dict(Value=2),Size=99),exception_bytes=1,
                    root_relocations=[dict(function=True,executable=True)],disassembly=' 0:\tc3\tret'))
            packed(closure_raw/'proofs.json.gz',[proof,proof,dict(function='y',id=2)])
            observations=closure_observations(closure_raw,closure_out)
            self.assertFalse(observations['independent_proof_performed']);self.assertEqual(observations['unobserved_claims'],['y'])
            saved=table(closure_out/'independent-readback.csv')
            self.assertEqual(saved[0]['load_rc'],'1');self.assertEqual(saved[0]['source_call_free'],'False')
            self.assertEqual(saved[0]['size_matches'],'False');self.assertEqual(saved[0]['bytes_match'],'False')
            self.assertEqual(saved[1]['duplicate_observation'],'True');self.assertEqual(saved[2]['llvm_available'],'False')
            from tools.eval.whole_image import scope_body_records,scope_context_inventory
            scope_saved=root/'saved-body-observations';scope_saved.mkdir()
            source_rows={2:dict(id=2,function='known',compiled=True,admitted=True,verifier_tier='none',verifier_tier_complete=True),
                         3:dict(id=3,function='unobserved',compiled=True,admitted=False,verifier_tier='unrecorded',verifier_tier_complete=False)}
            preparation=dict(scope_record_status='absent',verifier_scope_options=None,scope_argument_contracts={})
            context=dict(id=2,function='known',D_candidate=False,D_context_sources=[],preparation_scope_record=preparation)
            observation=dict(id=2,function='changed-name',scope_record_status='recorded',verifier_scope_options=['D'],scope_argument_contracts={},
                scope_context_sources_observed=['cpu'],scope_closed_body_options=['D'],scope_closed_scalar_candidate=False,
                scope_closed_scalar_stop='observed stop',scope_closed_scalar_local_stop='local',scope_private_stack_accesses=0,scope_defined_calls=0)
            lines(scope_saved/'raw/cohort/0.jsonl.gz',[observation,dict(observation,id=99,function='outside')])
            lines(scope_saved/'raw/cohort/1.jsonl.gz',[])
            lines(scope_saved/'contexts.jsonl.gz',[context])
            packed(scope_saved/'rows.json.gz',source_rows);packed(scope_saved/'frozen.json.gz',dict(cohort=['known','unobserved']))
            scope_config=dict(frozen_file=str(scope_saved/'frozen.json.gz'),inputs=dict(cohort=dict(rows=str(scope_saved/'rows.json.gz'),
                context_records=str(scope_saved/'contexts.jsonl.gz'),units=str(scope_saved/'units'))))
            (scope_saved/'config.json').write_text(json.dumps(scope_config))
            with patch.object(sys,'argv',['scope-body-records','--config',str(scope_saved/'config.json'),'--raw',str(scope_saved/'raw'),
                '--out',str(scope_saved/'out'),'--work',str(scope_saved/'work'),'--tool',str(scope_saved/'unread-tool'),'--jobs','1','--report-only']),patch('sys.stdout',io.StringIO()):scope_body_records.main()
            report=table(scope_saved/'out/results.csv')[0]
            self.assertEqual(report['compiled'],'2');self.assertEqual(report['observed_records'],'1');self.assertEqual(report['unobserved_compiled'],'1')
            self.assertEqual(table(scope_saved/'out/cohort-unmatched-observations.csv')[0]['function'],'outside')
            self.assertEqual(table(scope_saved/'out/cohort-functions-00.csv')[0]['observed_function'],'changed-name')
            with patch('sys.stdout',io.StringIO()):scope_body_records.write_tiers(scope_config,scope_saved/'raw',scope_saved/'tiers',scope_saved/'tier-raw')
            tiers=table(scope_saved/'tiers/results.csv')[0]
            self.assertEqual(tiers['tier_losses'],'1');self.assertEqual(tiers['unobserved_compiled'],'1')
            self.assertFalse((scope_saved/'raw/scope-arguments.gz').exists());self.assertFalse((scope_saved/'tier-raw/formatter.py.gz').exists())
            with patch('sys.stdout',io.StringIO()):contexts=scope_context_inventory.run(scope_config,scope_saved/'unread-tool',scope_saved/'raw',scope_saved/'context-out',scope_saved/'context-work',jobs=1,report_only=True)
            self.assertEqual(contexts[0]['unobserved_compiled'],1);self.assertEqual(contexts[0]['unmatched_observations'],1)
            from tools.eval.whole_image import context_readmission,context_report,context_finish,context_retire
            import zipfile
            context_root=root/'saved-context';context_raw=context_root/'raw';context_out=context_root/'out';context_work=context_root/'work'
            for directory in [context_raw,context_out,context_work]:directory.mkdir(parents=True,exist_ok=True)
            marker=context_work/'fixture-input';marker.write_bytes(b'retained input observation')
            context_state=context_root/'.build/wk-whole-kernel/context-readmission-current.json';context_state.parent.mkdir(parents=True)
            context_state.write_text(json.dumps(dict(raw=str(context_raw),out=str(context_out),build=str(context_work),phase='saved')))
            (context_out/'preparation.csv').write_text('function,status,stage,reason\nfirst,refused,emit,recorded reason\nsecond,emitted,storage,recorded storage\n')
            packed(context_raw/'body-admission-3/verified.json.gz',[])
            archive=context_raw/'derived-inputs.zip'
            with zipfile.ZipFile(archive,'w') as saved:saved.writestr('observation.txt','saved observation')
            before_archive=archive.read_bytes()
            with patch.object(context_readmission,'ROOT',context_root),patch('sys.stdout',io.StringIO()):context_readmission.main()
            self.assertEqual(table(context_out/'counts.csv')[0]['selected'],'2')
            with patch.object(context_report,'ROOT',context_root),patch.object(sys,'argv',['context-report',str(context_raw),str(context_out)]),patch('sys.stdout',io.StringIO()):context_report.main()
            self.assertEqual(table(context_out/'counts.csv')[0]['selected_historical_names'],'2')
            self.assertEqual(table(context_out/'counts.csv')[0]['compiled_bodies'],'0')
            (context_out/'counts.csv').write_text('changed\n1\n')
            with patch.object(context_finish,'ROOT',context_root),patch('sys.stdout',io.StringIO()):context_finish.main()
            observed=table(context_out/'independent-readback.csv')
            self.assertTrue(observed);self.assertTrue(all(row['reader_rc']=='0' for row in observed))
            self.assertTrue(any(row['byte_identical']=='False' for row in observed))
            with patch.object(context_retire,'ROOT',context_root),patch('sys.stdout',io.StringIO()):context_retire.main()
            self.assertEqual(table(context_out/'build-retirement.csv')[0]['outputs_deleted'],'0')
            self.assertEqual(marker.read_bytes(),b'retained input observation');self.assertEqual(archive.read_bytes(),before_archive)
            self.assertFalse((context_out/'reader-observations/repository').exists())
            self.assertEqual(json.loads(context_state.read_text())['phase'],'saved')
            from tools.eval.whole_image import open_image_frontier
            frontier_raw=root/'frontier-raw';frontier_raw.mkdir()
            frontier_out=root/'archive/experiments/wk-whole-kernel/open-image/frontier-raw';frontier_out.mkdir(parents=True)
            packed(frontier_raw/'stream-publication.json.gz',dict(batch=0,counts=dict(completed=99,compiled=99)))
            packed(frontier_raw/'batches/0000/audit.json.gz',dict(own_body_evidence_matches=False))
            lines(frontier_raw/'batches/0000/per-function.jsonl.gz',[dict(id=1,function='known',compiled=True,admitted=False,rc=7,
                own_body_verdict='not_checked',compiler_stage='compiled',verification='load_entry',first_diagnostic='recorded load failure')])
            members=root/'experiments/wk-module-cut/large-members.csv';members.parent.mkdir(parents=True,exist_ok=True)
            members.write_text('function,module\nknown,kernel/sched\n')
            busybox=root/'experiments/m2-busybox-set/canonical-executed.tsv';busybox.parent.mkdir(parents=True,exist_ok=True);busybox.write_text('function\nknown\n')
            def alter_diagnostic(raw,rows):rows[0]['compiled']=False
            with patch.object(open_image_frontier,'ROOT',root),patch.object(open_image_frontier,'enrich_compiler_failures',side_effect=alter_diagnostic):
                open_image_frontier.render(frontier_raw)
            frontier_counts={row['metric']:row['value'] for row in table(frontier_out/'frontier-counts.csv')}
            self.assertEqual(frontier_counts['compiled'],'1');self.assertEqual(frontier_counts['published_compiled'],'99')
            self.assertEqual(frontier_counts['published_named_body_audit_mismatch_batches'],'1')
            self.assertEqual(table(frontier_out/'frontier-batch-0000.csv')[0]['load_rc'],'7')
            from tools.eval.whole_image import scope_fixture,function_selection
            fixture_root=root/'saved-C-fixture';fixture=(fixture_root/'C-fixture');fixture.mkdir(parents=True)
            for name,body in [('module.rc','7'),('load.rc','9'),('verifier.log','Error loading .BTF'),
                              ('verdict.csv','calls,mismatches,actual,expected,retval\n3,2,5,7,1\n4,1,6,8,2\n')]:
                (fixture/(name+'.gz')).write_bytes(gzip.compress(body.encode()))
            with patch('sys.stdout',io.StringIO()):observed=scope_fixture.result(fixture_root,rejection='owner',expect_mismatch=True)
            self.assertEqual((observed['module_rc'],observed['load_rc']),(7,9));self.assertEqual(len(observed['observations']),2)
            self.assertIsNone(observed['BTF_loaded']);self.assertTrue(observed['BTF_error_observed'])
            selected,members=function_selection.select([dict(function='unknown')],[],['unknown'])
            self.assertEqual(selected,[dict(function='unknown')]);self.assertEqual(members,[])
            from runtime.native import native_image_report
            image_raw=root/'native-image-records';image_raw.mkdir()
            def image_file(name,text,compressed=False):
                target=image_raw/name;target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(gzip.compress(text.encode()) if compressed else text.encode())
            image_file('versions/functions-ready.tsv','foo first second\nfoo first second\n')
            image_file('versions/functions.tsv','foo first second\n')
            image_file('versions/versions.json',json.dumps(dict(functions=[])))
            image_file('run/native-link/controller.rc.gz','7',True)
            image_file('run/native-link/lifecycle.csv.gz','result,actual,required\n5,2,3\n',True)
            image_file('run/native-link/transactions.csv.gz','step,from,to,result,state,begin_ns,end_ns,count\nswitch-0,0,1,-5,0,10,20,1\n',True)
            image_file('run/native-link/entry-bytes.csv.gz','function,round,generation,matched,actual,site,expected_target\nfoo,0,1,0,,0,0\n',True)
            image_file('run/native-link/workload0.stdout.gz','different',True)
            image_file('run/native-link/workloads.jsonl.gz','{"errno":5}\n',True)
            image_file('oracle/controller.rc.gz','9',True);image_file('oracle/workload.stdout.gz','expected',True)
            image_file('previous/native-link/transactions.csv.gz','step,count\n',True)
            image_file('after.json',json.dumps(dict(entries=[],functions=[])))
            image_file('before.json',json.dumps(dict(entries=[],functions=[])))
            image_file('image-build/native-entry-reservations.json.gz',json.dumps(dict(reservations=dict(functions=[]))),True)
            image_file('sources.json.gz','[]',True);image_file('callable-roots.json','{"functions":[]}')
            image_file('text-comparison.json','{"same_native_text":false,"text_bytes":99}')
            image_file('controls/native.log.gz','Ran 2 tests\nFAILED\n',True)
            image_file('syscalls.txt','')
            native_config=image_raw/'config.json';native_config.write_text(json.dumps(dict(versions='versions',run='run',oracle='oracle',
                after_inventory='after.json',before_inventory=str(image_raw/'before.json'),cohorts={},previous_run='previous',
                syscall_table=str(image_raw/'syscalls.txt'),require_system_running=True,require_direct_target_refusal=True,host_controls=dict(native=1))))
            native_csv=image_raw/'report.csv'
            with patch.object(native_image_report,'ROOT',root),patch('sys.stdout',io.StringIO()):
                native_image_report.main(['--config',str(native_config),'--raw',str(image_raw),'--csv',str(native_csv)])
            observed={row['metric']:row for row in table(native_csv)}
            self.assertEqual(observed['controller_rc']['value'],'7');self.assertEqual(observed['oracle_rc']['value'],'9')
            self.assertEqual(observed['native_entries_switched']['value'],'0')
            self.assertEqual(observed['workload_matches']['value'],'0');self.assertEqual(observed['workload_mismatches']['value'],'1')
            self.assertEqual(observed['recorded_suite_count']['value'],'2');self.assertIn('False',observed['recorded_suite_count']['detail'])
            self.assertEqual(observed['entries_gained_by_prototype_copy']['value'],'')
            from tools.eval.whole_image.helper_closure import audit_bodies,call_offsets
            from tools.eval.whole_image.read_helper_closure import readback as helper_observations
            self.assertEqual(call_offsets(bytes.fromhex('8500000000000000')),[0])
            body_source=root/'helper-observation.c';body_object=root/'helper-observation.o'
            body_source.write_text('__attribute__((noinline)) int helper(int x){return x+3;}int root(int x){return helper(x)*2;}')
            subprocess.run(['clang-18','-target','bpf','-O2','-c',body_source,'-o',body_object],check=True)
            captured=audit_bodies(body_object.read_bytes(),dict(function='root',source_facts={},source_dependencies={}),dict(rc=7,stage='failed'),'')
            self.assertFalse(captured['independent_proof_performed']);self.assertEqual(captured['load']['rc'],7)
            self.assertIn('root',captured['bodies']);self.assertIn('helper',captured['bodies'])
            self.assertEqual(captured['bodies']['root']['positive_global_message'],'')
            packed(closure_raw/'proofs.json.gz',[captured,captured,dict(function='missing',load=dict(rc=3,stage='open'))])
            observations=helper_observations(closure_raw,closure_out)
            self.assertEqual(len(observations),3);self.assertEqual(observations[0]['load_rc'],7)
            self.assertIsNone(observations[0]['closed_bodies']);self.assertFalse(observations[0]['independent_proof_performed'])
            self.assertEqual(observations[2]['observed_bodies'],0)
            from tools.componentizer.discovery import binding_domains
            binding_work=root/'binding-work';binding_out=root/'binding-out';binding_work.mkdir();binding_out.mkdir()
            (binding_work/'graph.json').write_text(json.dumps(dict(nodes=[dict(function='known',definition='definition',indirect_sites=0)],edges=[],root_evidence=[])))
            packed(binding_out/'commands.json.gz',[])
            binding_inventory=root/'binding-inventory.tsv';binding_inventory.write_text('function\nknown\nknown\n')
            binding_names=root/'binding-names.txt';binding_names.write_text('known\nmissing\n')
            binding_csv=binding_out/'rows.csv'
            with patch.object(sys,'argv',['binding-domains','--ir',str(root/'unused-binding.bc'),'--inventory',str(binding_inventory),
                    '--work',str(binding_work),'--out',str(binding_out),'--csv',str(binding_csv),'--resume','--cohort','requested='+str(binding_names)]),patch('sys.stdout',io.StringIO()):
                binding_domains.main()
            binding_summary=json.loads((binding_out/'summary.json').read_text())
            self.assertEqual(binding_summary['duplicate_inventory_rows'],1)
            self.assertEqual(binding_summary['frozen_name_coverage']['requested']['missing'],['missing'])
            self.assertEqual(len(table(binding_csv)),2)
            self.assertFalse((binding_out/'extractor.gz').exists())
            # Saved argument reports keep false filtering and sorted-shard
            # overwrite order, without applying a compiler scope or a tier.
            historical = dict(id=2, function='μ,f', compiled=True, admitted=True,
                verifier_tier='unrecorded', verifier_tier_complete=False,
                scope_preparation_status='absent', scope_preparation_options=None,
                scope_context_options=[])
            packed(root/'rows.json.gz', {'2': historical})
            context = dict(id=2, preparation_scope_record=dict(
                scope_record_status='absent', verifier_scope_options=None))
            lines(source/'scope/context-records.jsonl.gz', [None, {}, context])
            for shard, option in [('a', 'A'), ('z', 'B')]:
                lines(root/'facts/cohort'/(shard+'.jsonl.gz'), [None, {}, dict(
                    id=2, function='μ,f', scope_record_status='absent',
                    verifier_scope_options=None,
                    scope_argument_contracts=dict(options=[option], status='observed'))])
            config.write_text(json.dumps(dict(frozen_file=str(root/'frozen.json.gz'),
                inputs=dict(cohort=dict(rows=str(root/'rows.json.gz'),
                    context_records=str(source/'scope/context-records.jsonl.gz'))))))
            with patch.object(sys, 'argv', ['argument-report', '--config', str(config),
                    '--facts', str(root/'facts'), '--raw', str(root/'argument-raw'),
                    '--out', str(out)]), patch('sys.stdout', io.StringIO()):
                scope_argument_records.main()
            argument = table(out/'cohort-functions-00.csv')[0]
            self.assertEqual(argument['observed_argument_options'], 'B')
            self.assertEqual(argument['tier_after'], 'unrecorded')
            self.assertEqual(table(out/'results.csv')[0]['new_KVM_runs'], '0')
            # Partial, renamed and differing scope observations remain visible.
            packed(root/'rows.json.gz', {'2':historical,'3':dict(historical,id=3,function='g',admitted=False)})
            context.update(D_candidate=False,D_context_sources=[])
            lines(source/'scope/context-records.jsonl.gz',[context])
            observation=dict(id=2,function='different-observation-name',scope_record_status='recorded',
                verifier_scope_options=['D'],scope_argument_contracts=dict(options=['B'],status='observed'))
            lines(root/'facts/cohort/z.jsonl.gz',[observation,dict(observation,id=99,function='outside')])
            from tools.eval.whole_image import tiers
            def project_observations(source,unused,destination,frozen):
                destination.mkdir(parents=True,exist_ok=True)
                (destination/'frozen-source.csv').write_text(destination.name+'\n')
                return dict(groups=destination.name)
            with patch.object(sys,'argv',['argument-report','--config',str(config),'--facts',str(root/'facts'),
                    '--raw',str(root/'argument-raw'),'--out',str(out),'--apply']), \
                    patch.object(tiers,'project',side_effect=project_observations),patch('sys.stdout',io.StringIO()):
                scope_argument_records.main()
            summary=table(out/'results.csv')[0]
            self.assertEqual(summary['compiled'],'2');self.assertEqual(summary['unobserved_compiled'],'1')
            self.assertEqual(summary['new_admissions'],'0')
            saved=table(out/'cohort-functions-00.csv')
            self.assertEqual(saved[0]['function'],'μ,f');self.assertEqual(saved[0]['observed_function'],'different-observation-name')
            self.assertEqual(saved[1]['contract_status'],'not_recorded')
            self.assertEqual(table(out/'cohort-unmatched-observations.csv')[0]['function'],'outside')
            projection=table(out/'normal-projection.csv')[-1]
            self.assertEqual(projection['complete_tier_groups_unchanged'],'False')
            self.assertEqual(projection['frozen_source_counts_unchanged'],'False')
            self.assertFalse((root/'argument-raw/reader.py.gz').exists())
            self.assertFalse((root/'argument-raw/formatter.py.gz').exists())

    def _shared_packed_output_contracts(self):
        from tools.common import run_logged
        # A library consumer must not depend on another report setting sys.path.
        for module in ('component_census', 'regression_matrix', 'module_readiness',
                       'scope_native_report', 'scope_callx_report', 'scope_report',
                       'scope_body_records', 'kernel_comparison', 'scope_interval'):
            subprocess.run([sys.executable, '-c',
                'import tools.eval.whole_image.' + module], cwd=measure.ROOT, check=True)
        from tools.eval.whole_image import (scope_interval, scope_records, scope_body_records,
            hub_checks, component_census, open_image_watch, scope_follow)
        value = dict(z='μ', a=[1, None, False])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, (writer, sorted_keys, parents) in enumerate([
                    (scope_interval.packed, False, True), (scope_records.packed, False, False),
                    (scope_body_records.packed, False, True), (hub_checks.packed, True, True),
                    (open_image_watch.write_packed, True, False), (scope_follow.packed, False, True)]):
                path = root/str(index)/'value.gz'
                if not parents:
                    with self.assertRaises(FileNotFoundError):
                        writer(path, value)
                    self.assertFalse(path.parent.exists())
                    path.parent.mkdir()
                writer(path, value)
                self.assertEqual(path.read_bytes(), gzip.compress(
                    json.dumps(value, sort_keys=sorted_keys).encode(), mtime=0))
                self.assertFalse(path.with_suffix('.tmp').exists())
            argv = [sys.executable, '-c', "import sys; sys.stdout.buffer.write(bytes([65,0,255])); sys.stderr.write('bad'); sys.exit(7)"]
            record, envelope = root/'command.json.gz', root/'command.log.gz'
            with self.assertRaises(subprocess.CalledProcessError) as failed:
                run_logged(argv, envelope, record=record, record_output=True, rc_key='returncode',
                           record_compressed=True, indent=None, mtime=0, status_key='rc')
            self.assertEqual((failed.exception.output, failed.exception.stderr), (b'A\0\xff', b'bad'))
            self.assertEqual(gzip.decompress(record.read_bytes()), json.dumps(dict(
                argv=argv, returncode=7, stdout='A\0\ufffd', stderr='bad')).encode())
            self.assertEqual(gzip.decompress(envelope.read_bytes()),
                             json.dumps(dict(argv=argv, rc=7)).encode()+b'\nA\0\xffbad')
            self.assertEqual(record.read_bytes()[4:8], b'\0'*4)
            self.assertEqual(envelope.read_bytes()[4:8], b'\0'*4)
            data = b'\x00raw\xff\n'
            for index, writer in enumerate((scope_body_records.packed, hub_checks.packed,
                                            component_census.packed)):
                path = root/('binary'+str(index))/'data.gz'
                writer(path, data)
                self.assertEqual(path.read_bytes(), gzip.compress(data, mtime=0))
            with self.assertRaises(TypeError):
                scope_interval.packed(root/'json-only.gz', data)
            component_census.packed(str(root/'string-path.gz'), data)
            self.assertEqual(gzip.decompress((root/'string-path.gz').read_bytes()), data)

    def _retained_csv_pages_survive_republication(self):
        from runtime.measure.measurement import table, table_rows
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rows = [dict(value=str(index)+'x'*600_000) for index in range(3)]
            table(root, 'rows', rows)
            originals = {p.name: p.read_bytes() for p in root.glob('rows-*.csv')}
            self.assertEqual(len(originals), 3)
            table(root, 'rows', rows)
            self.assertFalse((root/'rows-previous').exists())
            table(root, 'rows', [dict(value='short')])
            self.assertEqual(table_rows(root, 'rows'), [dict(value='short')])
            self.assertEqual({p.name: p.read_bytes() for p in
                             (root/'rows-previous/001').iterdir()}, originals)
            table(root, 'rows', [dict(value='changed')])
            self.assertEqual((root/'rows-previous/002/rows.csv').read_text(), 'value\nshort\n')
            table(root, 'rows', rows)
            self.assertEqual((root/'rows-previous/003/rows.csv').read_text(), 'value\nchanged\n')
            self.assertEqual(table_rows(root, 'rows'), rows)
            with self.assertRaises(ValueError):
                table(root, 'rows', [dict(value='x'*1_000_001)])
            self.assertEqual(table_rows(root, 'rows'), rows)
            self.assertEqual(sorted(p.name for p in (root/'rows-previous').iterdir()),
                             ['001', '002', '003'])

