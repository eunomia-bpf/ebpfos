"""Counts use original definitions and failed evidence stays unknown."""
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools.eval import cli, measure


class Measurement(unittest.TestCase):
    def test_explicit_export_environment_reaches_child_without_changing_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)
            before=os.environ.get('KVM_EXPORT_TRANSPORT')
            measure.run_step(raw,'channel',[sys.executable,'-c',
                'import os; print(os.environ["KVM_EXPORT_TRANSPORT"])'],heavy=False,
                env=dict(os.environ,KVM_EXPORT_TRANSPORT='serial'))
            self.assertEqual((raw/'channel.log').read_text(),'serial\n')
            self.assertEqual(os.environ.get('KVM_EXPORT_TRANSPORT'),before)

    def test_supplied_module_manifest_includes_non_lto_sources_and_refreshes_in_place(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);inputs=p/'inputs';native=p/'native';native.mkdir()
            (native/'kernel.config').write_text('native config\n')
            modules=native/'source-modules.json'
            modules.write_text(json.dumps(['lto.bc','startup.pi.bc']))
            recipe=p/'ladder.json'
            recipe.write_text(json.dumps(dict(work=str(p/'unused-build'),inputs=str(inputs),
                source='source',raw='raw',rungs=[dict(name='minimal',commands={},
                native_config=str(native/'kernel.config'),native_vmlinux=str(native/'native.vmlinux'),
                source_modules=str(modules),inventory_tool='existing-inventory-reader')])) )
            def execute(raw,stage,argv,**options):
                self.assertFalse(options['resume'])
                if '--input' in argv:
                    output=Path(argv[argv.index('--out')+1]);output.mkdir(parents=True,exist_ok=True)
                    function='main' if argv[argv.index('--input')+1]=='lto.bc' else '__pi_startup'
                    (output/'functions.tsv').write_text('id\tfunction\tsource\n0\t'+function+'\tkernel.c\n')
            for expected in ('before-refresh','after-refresh'):
                with patch.object(measure,'ROOT',p),patch.object(measure,'run_step',side_effect=execute) as run, \
                        patch.object(measure,'image_definitions',return_value=[dict(id=expected,function=expected)]) as definitions:
                    self.assertEqual(measure.prepare_ladder(recipe,inventory_only=True),0)
                self.assertEqual([row['function'] for row in definitions.call_args.args[1]],['main','__pi_startup'])
                self.assertEqual([call.args[1] for call in run.call_args_list],
                    ['minimal-source-inventory-0','minimal-source-inventory-1','minimal-dwarf'])
                receipt=json.loads((inputs/'minimal/preparation.json').read_text())
                self.assertEqual(len(receipt['inventory']),2)
                self.assertEqual(measure.table(receipt['inventory'],'\t')[1]['function'],'__pi_startup')
                self.assertEqual(next(csv.DictReader((inputs/'minimal/definitions.csv').open()))['function'],expected)
            self.assertFalse((p/'unused-build').exists())

    def test_fresh_metadata_read_preserves_an_earlier_result_for_the_same_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)
            argv=[sys.executable,'-c','print("native metadata")']
            measure.run_step(raw,'dwarf',argv,heavy=False)
            measure.run_step(raw,'dwarf',argv,heavy=False)
            saved=raw/'dwarf-previous-000'
            self.assertEqual((saved/'dwarf.log').read_text(),'native metadata\n')
            self.assertEqual(json.loads((saved/'dwarf-status.json').read_text())['returncode'],0)

    def test_default_command_measures_supplied_ladder_inputs_instead_of_the_retired_image(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);ladder=p/'experiments/measure/ladder/config.json'
            ladder.parent.mkdir(parents=True)
            ready=p/'inputs/ready';ready.mkdir(parents=True)
            (ready/'measurement.json').write_text('{"native_vmlinux":"supplied-native-elf"}')
            ladder.write_text(json.dumps(dict(inputs=str(p/'inputs'),
                rungs=[dict(name='pending'),dict(name='ready')])))
            (p/'docs').mkdir();(p/'docs/implementation.md').write_text('')
            with patch.object(measure,'ROOT',p),patch.object(measure,'measure',return_value=0) as run:
                self.assertEqual(measure.main([]),1)
            run.assert_called_once()
            config,output,raw=run.call_args.args
            self.assertEqual(config['native_vmlinux'],'supplied-native-elf')
            self.assertEqual(config['measurement_rung'],'ready')
            self.assertEqual(output.parent,p/'experiments/measure/rungs/ready')

    def test_resume_uses_the_requested_inventory_command_and_retains_the_old_result(self):
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)
            measure.run_step(raw,'inventory',[sys.executable,'-c','print("old inventory")'],heavy=False)
            measure.run_step(raw,'inventory',[sys.executable,'-c','print("new source inventory")'],resume=True,heavy=False)
            saved=raw/'inventory-previous-000'
            self.assertEqual((saved/'inventory.log').read_text(),'old inventory\n')
            self.assertEqual(json.loads((saved/'inventory-status.json').read_text())['returncode'],0)
            self.assertEqual((raw/'inventory.log').read_text(),'new source inventory\n')
            unavailable=raw/'unavailable';unavailable.touch()
            argv=[sys.executable,'-c',
                  'from pathlib import Path; import sys; '
                  'raise SystemExit(7 if Path(sys.argv[1]).exists() else 0)',str(unavailable)]
            with self.assertRaisesRegex(RuntimeError,'retry exited 7'):
                measure.run_step(raw,'retry',argv,resume=True,heavy=False)
            unavailable.unlink()
            measure.run_step(raw,'retry',argv,resume=True,heavy=False)
            saved=raw/'retry-previous-000/retry-status.json'
            self.assertEqual(json.loads(saved.read_text())['returncode'],7)
            self.assertEqual(json.loads((raw/'retry-status.json').read_text())['returncode'],0)
            measure.run_step(raw,'retry',argv,resume=True,heavy=False)
            self.assertFalse((raw/'retry-previous-001').exists())

    def test_supplied_native_inputs_prepare_their_own_inventory_without_a_build(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);native=p/'image-inputs';native.mkdir()
            (native/'kernel.config').write_text('CONFIG_64BIT=y\n')
            inputs=p/'measure-inputs'
            recipe=p/'ladder.json'
            recipe.write_text(json.dumps(dict(work=str(p/'active-build'),inputs=str(inputs),
                source='source',raw='raw',rungs=[dict(name='minimal',
                    native_config=str(native/'kernel.config'),native_vmlinux=str(native/'native.vmlinux'),
                    native_image=str(native/'native.bzImage'),definitions=str(inputs/'minimal/source-inventory/functions.tsv'),
                    commands={'inventory':['inventory']})])))
            def execute(raw,stage,argv,**options):
                if stage.endswith('-inventory'):
                    target=inputs/'minimal/source-inventory';target.mkdir()
                    (target/'functions.tsv').write_text('id\tfunction\tsource\n0\tf\tf.c\n')
                else:
                    self.assertEqual(stage,'minimal-dwarf')
                    self.assertEqual(argv[-1],str(native/'native.vmlinux'))
            with patch.object(measure,'ROOT',p),patch.object(measure,'run_step',side_effect=execute), \
                    patch.object(measure,'image_definitions',return_value=[dict(id='f',function='f',source='f.c')]) as definitions:
                self.assertEqual(measure.prepare_ladder(recipe,inventory_only=True),0)
            self.assertFalse((p/'active-build').exists())
            self.assertEqual(definitions.call_args.args[0],native/'native.vmlinux')
            self.assertEqual((inputs/'minimal/kernel.config').read_bytes(),(native/'kernel.config').read_bytes())
            receipt=json.loads((inputs/'minimal/preparation.json').read_text())
            self.assertEqual(receipt['native_image'],str(native/'native.bzImage'))
            self.assertEqual(receipt['inventory'],str(inputs/'minimal/source-inventory/functions.tsv'))
            self.assertEqual(receipt['status'],'native_prepared')

            # An earlier inventory without C source paths must not suppress
            # the requested replacement table just because the rung exists.
            receipt['inventory']=str(inputs/'minimal/old-inventory.tsv')
            (inputs/'minimal/preparation.json').write_text(json.dumps(receipt))
            with patch.object(measure,'ROOT',p),patch.object(measure,'run_step') as run, \
                    patch.object(measure,'image_definitions',return_value=[dict(id='f',function='f',source='f.c')]):
                self.assertEqual(measure.prepare_ladder(recipe,inventory_only=True),0)
            self.assertEqual([call.args[1] for call in run.call_args_list],['minimal-inventory','minimal-dwarf'])

    def test_interrupted_stage_retry_preserves_its_original_output_and_command(self):
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)
            (raw/'compile.log').write_text('original partial compiler output\n')
            (raw/'compile-command.json').write_text('["original-compiler"]\n')
            (raw/'compile-memory.txt').write_text('original memory record\n')
            measure.run_step(raw,'compile',[sys.executable,'-c','print("new output")'],resume=True,heavy=False)
            saved=raw/'compile-interrupted-000'
            self.assertEqual((saved/'compile.log').read_text(),'original partial compiler output\n')
            self.assertEqual(json.loads((saved/'compile-command.json').read_text()),['original-compiler'])
            self.assertEqual((saved/'compile-memory.txt').read_text(),'original memory record\n')
            self.assertEqual((raw/'compile.log').read_text(),'new output\n')
            self.assertEqual(json.loads((raw/'compile-status.json').read_text())['returncode'],0)

    def test_ladder_measures_every_available_rung_despite_missing_or_failed_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);rungs=[]
            for name in ('unbuilt','failed','ready'):
                target=p/'inputs'/name;target.mkdir(parents=True)
                if name!='unbuilt':
                    (target/'measurement.json').write_text('{}')
                rungs.append(dict(name=name))
            recipe=p/'ladder.json'
            recipe.write_text(json.dumps(dict(inputs=str(p/'inputs'),rungs=rungs)))
            with patch.object(measure,'main',side_effect=[1,0]) as run:
                self.assertEqual(measure.measure_ladder(recipe,p/'out',raw=p/'raw'),1)
            self.assertEqual(run.call_count,2)
            self.assertIn('ready',run.call_args.args[0])
            self.assertIn(str(p/'raw/ready'),run.call_args.args[0])

    def test_ladder_resume_starts_a_newly_supplied_rung(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);target=p/'inputs/ready';target.mkdir(parents=True)
            (target/'measurement.json').write_text('{}')
            recipe=p/'ladder.json'
            recipe.write_text(json.dumps(dict(inputs=str(p/'inputs'),rungs=[dict(name='ready')])))
            with patch.object(measure,'main',return_value=0) as run:
                self.assertEqual(measure.measure_ladder(recipe,p/'out',resume=True),0)
            self.assertNotIn('--resume',run.call_args.args[0])

    def test_retired_stage_resume_does_not_boot_deleted_outputs_or_hide_a_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);target=p/'inputs/minimal';target.mkdir(parents=True)
            recipe=p/'ladder.json';recipe.write_text(json.dumps(dict(inputs=str(p/'inputs'),rungs=[dict(name='minimal')])))
            receipt=target/'preparation.json'
            for error, expected in [('',0),('export failed before QEMU',1)]:
                receipt.write_text(json.dumps(dict(stage='verification',retired_build_outputs=['removed-build'],error=error)))
                with patch.object(measure,'main') as run:
                    self.assertEqual(measure.measure_ladder(recipe,p/'out',resume=True),expected)
                    run.assert_not_called()

    def test_ladder_uses_the_supplied_configuration_commands_in_order(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);work=p/'build';work.mkdir()
            (work/'.config').write_text('resolved config\n')
            recipe=p/'ladder.json'
            recipe.write_text(json.dumps(dict(work=str(work),inputs=str(p/'inputs'),
                source='source',raw='raw',rungs=[dict(name='minimal',fragment='fragment',
                configure=[['tinyconfig'],['merge-shared-fragments'],['olddefconfig']],commands={})])))
            calls=[]
            def execute(raw,stage,argv,**options):
                calls.append(argv)
                if stage.endswith('-dwarf'):
                    raise RuntimeError('native inputs unavailable')
            with patch.object(measure,'ROOT',p),patch.object(measure,'run_step',side_effect=execute):
                self.assertEqual(measure.prepare_ladder(recipe,inventory_only=True),1)
            self.assertEqual(calls[:3],[['tinyconfig'],['merge-shared-fragments'],['olddefconfig']])
            self.assertEqual((p/'inputs/minimal/kernel.config').read_text(),'resolved config\n')

    def test_each_rung_compiles_every_module_and_verifier_failure_does_not_stop_next_rung(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'kernel.config').write_text('CONFIG_64BIT=y\n')
            (p/'modules.json').write_text(json.dumps(['lto.bc','startup.bc']))
            rungs=[dict(name=name,native_config=str(p/'kernel.config'),native_vmlinux='native',commands={},source_modules=str(p/'modules.json'),inventory_tool='split',compiler='compiler',census=str(p/name),post_compile={'verification':['load']},verification_records=['loads.csv']) for name in ['first','second']]
            recipe=p/'config.json';recipe.write_text(json.dumps(dict(source='source',work=str(p/'build'),inputs=str(p/'inputs'),raw='raw',rungs=rungs)))
            compiles=[]
            def execute(raw,stage,argv,**options):
                if '-source-inventory-' in stage:
                    target=Path(argv[argv.index('--out')+1]);target.mkdir(parents=True)
                    (target/'functions.tsv').write_text('id\tfunction\n0\tf\n')
                if stage.endswith('-compile'):compiles.append(argv)
                if stage=='first-verification':raise RuntimeError('real verifier transport failure')
            with patch.object(measure,'ROOT',p),patch.object(measure,'run_step',side_effect=execute),patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'measure',return_value=0):
                self.assertEqual(measure.prepare_ladder(recipe),1)
            self.assertEqual(len(compiles),2)
            for argv in compiles:
                self.assertEqual([argv[i+1] for i,v in enumerate(argv) if v=='--source'],['lto.bc','startup.bc'])
            first=json.loads((p/'inputs/first/preparation.json').read_text())
            second=json.loads((p/'inputs/second/preparation.json').read_text())
            self.assertEqual(first['stage'],'verification')
            self.assertIn('transport failure',first['error'])
            self.assertEqual(second['status'],'prepared')

    def test_supplied_compilation_runs_post_stages_without_recompiling(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'kernel.config').write_text('CONFIG_64BIT=y\n')
            (p/'modules.json').write_text(json.dumps(['lto.bc', 'startup.bc']))
            recipe = p/'ladder.json'
            recipe.write_text(json.dumps(dict(work=str(p/'work'), inputs=str(p/'inputs'),
                source='source', raw='raw', staged=True, rungs=[dict(name='minimal',
                    native_config=str(p/'kernel.config'), native_vmlinux='native',
                    commands={}, source_modules=str(p/'modules.json'),
                    inventory_tool='split', census=str(p/'compiled'),
                    post_compile={'package': ['package-existing-results'],
                                  'exporter': ['build-current-exporter'],
                                  'verification': ['verify-packaged-results']},
                    verification_records=['loads.csv'])])))
            with patch.object(measure, 'ROOT', p), patch.object(measure, 'run_step') as run, \
                    patch.object(measure, 'table', return_value=[]), \
                    patch.object(measure, 'image_definitions', return_value=[dict(id='0', function='f')]), \
                    patch.object(measure, 'measure', return_value=0) as publish:
                self.assertEqual(measure.prepare_ladder(recipe), 0)
            commands = [call.args[2] for call in run.call_args_list]
            self.assertIn(['package-existing-results'], commands)
            self.assertIn(['verify-packaged-results'], commands)
            self.assertLess(commands.index(['package-existing-results']),
                            commands.index(['build-current-exporter']))
            self.assertLess(commands.index(['build-current-exporter']),
                            commands.index(['verify-packaged-results']))
            self.assertFalse(any('tools/compiler.py' in argv for argv in commands))
            self.assertEqual(publish.call_args.args[0]['census'], str(p/'compiled'))
            result = json.loads((p/'inputs/minimal/preparation.json').read_text())
            self.assertEqual(result['status'], 'prepared')

    def test_interrupted_rung_preparation_retains_its_active_stage(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);work=p/'build';inputs=p/'inputs'
            target=inputs/'minimal';target.mkdir(parents=True)
            (target/'kernel.config').write_text('CONFIG_64BIT=y\n')
            path=p/'ladder.json'
            path.write_text(json.dumps(dict(work=str(work),inputs=str(inputs),
                source='source',raw='raw',rungs=[dict(name='minimal',fragment='fragment',
                    commands={'native':['native'],'inventory':['inventory']})])))
            def interrupt(raw,stage,argv,**options):
                receipt=json.loads((target/'preparation.json').read_text())
                self.assertEqual(receipt['status'],'building')
                self.assertEqual(receipt['stage'],'native')
                self.assertEqual(receipt['raw'],str(p/'results/raw'))
                raise KeyboardInterrupt
            with patch.object(measure,'ROOT',p),patch.object(measure,'run_step',side_effect=interrupt):
                with self.assertRaises(KeyboardInterrupt):
                    measure.prepare_ladder(path)
            self.assertEqual(json.loads((target/'preparation.json').read_text())['stage'],'native')

    def test_ladder_resolves_all_configs_before_building_each_own_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);work=p/'build';inputs=p/'inputs';events=[]
            config=dict(work=str(work),inputs=str(inputs),source='source',raw='raw',rungs=[
                dict(name=name,fragment='fragment',commands={'native':['native',name], 'compile':['compile',name]})
                for name in ['minimal','network']])
            path=p/'ladder.json';path.write_text(json.dumps(config))
            def execute(raw,stage,argv,**options):
                events.append(stage)
                if '-config-' in stage:
                    work.mkdir(exist_ok=True);(work/'.config').write_text(stage)
                elif stage.endswith('-native'):
                    target=inputs/stage.removesuffix('-native')
                    (target/'inventory').mkdir()
                    (target/'inventory/functions-0.tsv').write_text('id\tfunction\tsource\n0\tf\tf.c\n')
            with patch.object(measure,'ROOT',p),patch.object(measure,'run_step',side_effect=execute), \
                    patch.object(measure,'image_definitions',side_effect=[
                        [dict(id='0',function='small',source='s.c')],
                        [dict(id='0',function='large',source='l.c'),dict(id='1',function='other',source='l.c')]]):
                self.assertEqual(measure.prepare_ladder(path),0)
            self.assertEqual(events[:2],['minimal-config-0','network-config-0'])
            self.assertLess(events.index('minimal-compile'),events.index('network-native'))
            self.assertEqual(events[-1],'network-compile')
            self.assertEqual(json.loads((inputs/'minimal/preparation.json').read_text())['definitions'],1)
            self.assertEqual(json.loads((inputs/'network/preparation.json').read_text())['definitions'],2)

    def test_failed_retry_or_publication_keeps_previously_prepared_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);work=p/'build';work.mkdir();(work/'program.o').write_bytes(b'keep')
            target=p/'inputs/minimal';target.mkdir(parents=True)
            (target/'kernel.config').write_text('CONFIG_64BIT=y\n')
            inventory=str(target/'inventory/functions-0.tsv');receipt=target/'preparation.json'
            recipe=p/'recipe.json';recipe.write_text(json.dumps(dict(source='source',work=str(work),
                inputs=str(p/'inputs'),raw='raw',rungs=[dict(name='minimal',commands={},
                census='compiled',post_compile={'verification':['verify']},
                verification_records=['loads.csv'],build_outputs=[str(work)])])))
            for error in [RuntimeError('upstream failed'), None]:
                receipt.write_text(json.dumps(dict(status='prepared',stage='complete',
                    native_vmlinux=str(target/'vmlinux'),inventory=inventory)))
                with patch.object(measure,'ROOT',p),patch.object(measure,'run_step',side_effect=error), \
                        patch.object(measure,'measure',return_value=1):
                    self.assertEqual(measure.prepare_ladder(recipe),1)
                self.assertEqual((work/'program.o').read_bytes(),b'keep')
                saved=json.loads(receipt.read_text())
                self.assertIn('error',saved)
                self.assertNotIn('retired_build_outputs',saved)

    def test_one_build_is_retired_after_publication_before_the_next_rung(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);work=p/'build';inputs=p/'inputs';events=[]
            rungs=[dict(name=name,fragment='fragment',census=str(inputs/name/'compiled'),
                commands={'native':['build',str(work)]},post_compile={'verification':['verify']},
                verification_records=['loads.csv'],build_outputs=[str(work),str(inputs/name/'compiled')])
                for name in ['first','second']]
            recipe=p/'recipe.json';recipe.write_text(json.dumps(dict(source='source',work=str(work),
                inputs=str(inputs),raw='raw',staged=True,rungs=rungs)))
            def execute(raw,stage,argv,**options):
                events.append(stage)
                name=stage.split('-')[0];target=inputs/name
                if '-config-' in stage:
                    work.mkdir(exist_ok=True);(work/'.config').write_text('CONFIG_64BIT=y\n')
                elif stage.endswith('-native'):
                    if name=='second':
                        self.assertIn('published-first',events)
                        self.assertFalse(work.exists())
                        self.assertFalse((inputs/'first/compiled').exists())
                    work.mkdir(exist_ok=True);(work/'vmlinux.o').write_bytes(b'build output')
                    (target/'inventory').mkdir();(target/'inventory/functions-0.tsv').write_text('id\tfunction\n0\tf\n')
                    compiled=target/'compiled';compiled.mkdir()
                    (compiled/'compilation.json').write_text('[]')
                    (compiled/'program.o').write_bytes(b'emitted output')
                    (raw/(name+'-native-status.json')).write_text('{"returncode":0}')
            def publish(config,output,raw):
                name=config['measurement_rung']
                if config.get('verification_records'):
                    self.assertTrue((work/'vmlinux.o').exists())
                    events.append('published-'+name)
                return 0
            with patch.object(measure,'ROOT',p),patch.object(measure,'run_step',side_effect=execute), \
                    patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]), \
                    patch.object(measure,'measure',side_effect=publish):
                self.assertEqual(measure.prepare_ladder(recipe),0)
                self.assertFalse(work.exists())
                for name in ['first','second']:
                    target=inputs/name
                    self.assertTrue((target/'inventory/functions-0.tsv').exists())
                    self.assertEqual((target/'stage-receipts/compiled/compilation.json').read_text(),'[]')
                    self.assertTrue((p/'results/raw'/(name+'-native-status.json')).exists())
                calls=len(events)
                self.assertEqual(measure.prepare_ladder(recipe),0)
                self.assertEqual(len(events),calls)

    def test_inventory_only_resumes_without_rebuilding_and_keeps_failed_compile_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);target=p/'inputs/minimal';target.mkdir(parents=True)
            (target/'kernel.config').write_text('CONFIG_64BIT=y\n')
            (target/'inventory').mkdir()
            (target/'inventory/functions-0.tsv').write_text('id\tfunction\tsource\n0\tf\tf.c\n')
            recipe=p/'ladder.json'
            recipe.write_text(json.dumps(dict(work=str(p/'build'),inputs=str(p/'inputs'),
                source='source',raw='raw',rungs=[dict(name='minimal',fragment='fragment',
                commands={'native':['native'],'compile':['compile']})])))
            receipt=target/'preparation.json'
            with patch.object(measure,'ROOT',p),patch.object(measure,'run_step') as run, \
                    patch.object(measure,'image_definitions',return_value=[dict(id='f',function='f',source='f.c')]):
                self.assertEqual(measure.prepare_ladder(recipe,inventory_only=True),0)
                self.assertEqual([call.args[1] for call in run.call_args_list],['minimal-native','minimal-dwarf'])
                self.assertEqual(json.loads(receipt.read_text())['status'],'native_prepared')
                run.reset_mock()
                run.side_effect=RuntimeError('backend failed')
                self.assertEqual(measure.prepare_ladder(recipe),1)
                self.assertEqual([call.args[1] for call in run.call_args_list],['minimal-compile'])
                self.assertEqual(json.loads(receipt.read_text())['definitions'],1)
                self.assertEqual(json.loads(receipt.read_text())['status'],'native_prepared')
                self.assertTrue((target/'definitions.csv').is_file())
                run.reset_mock();run.side_effect=None
                self.assertEqual(measure.prepare_ladder(recipe),0)
                self.assertEqual([call.args[1] for call in run.call_args_list],['minimal-compile'])
                self.assertEqual(json.loads(receipt.read_text())['status'],'prepared')

    def test_interrupted_input_read_retains_the_attempt_for_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            with patch.object(measure,'table',side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    measure.measure(dict(definitions='missing'),p/'today.csv',p/'raw',completed=['A1'])
            receipt=json.loads((p/'today/result.json').read_text())
            self.assertEqual(receipt['status'],'running')
            self.assertEqual(receipt['raw'],str(p/'raw'))
            self.assertEqual(receipt['completed_items'],['A1'])

    def test_missing_inventory_records_failed_input_instead_of_a_running_attempt(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            config=dict(definitions=str(p/'missing.tsv'),census=str(p/'census'),
                        native_vmlinux='unbuilt-image',preparation='unbuilt-diagnostics')
            with patch.object(measure,'run_step') as run:
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),1)
                run.assert_not_called()
            receipt=json.loads((p/'today/result.json').read_text())
            self.assertEqual(receipt['status'],'failed')
            self.assertEqual(receipt['stage'],'inputs')
            self.assertIn('missing.tsv',receipt['error'])
            rows=list(csv.DictReader((p/'today.csv').open()))
            self.assertEqual(len(rows),6)
            self.assertTrue(all(row['value']=='' for row in rows))

    def test_original_definitions_exclude_aliases_and_generated_helpers(self):
        definitions = [dict(id='1', function='one'), dict(id='2', function='two')]
        compiled = {name: dict(compiled=True) for name in ('one', 'two', 'gone')}
        tiers = [dict(function='one', tier='verified'), dict(function='two', tier='trusted'),
                 dict(function='alias', tier='verified'), dict(function='helper', tier='verified')]
        rows = list(measure.definition_rows(definitions, compiled, tiers, {}, booted=True))
        summary = {r['metric']: r['value'] for r in measure.summary_rows(rows, 'passed')}
        self.assertEqual(summary['definitions'], 2)
        self.assertEqual(summary['compiled'], 2)
        self.assertEqual(summary['running_ebpf_from_boot'], 2)
        self.assertEqual(summary['verified'], 1)
        self.assertEqual(summary['native'], 0)
        self.assertEqual(summary['live_replaceable'], '')

    def test_current_aot_compiler_receipts_distinguish_backend_and_pipeline_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            (p/'compilation.json').write_text(json.dumps([
                dict(function='emitted',stage='compiled',error=''),
                dict(function='backend',stage='codegen',error='LLVM ERROR: Cannot select'),
                dict(function='unattempted',stage='source',error='missing source input')]))
            compiled=measure.compiler_rows(p)
            rows=list(measure.definition_rows([dict(id=name,function=name) for name in compiled],
                      compiled,[],{}))
            by_name={row['function']:row for row in rows}
            self.assertEqual(by_name['emitted']['compiled'],1)
            self.assertEqual(by_name['backend']['compiled'],0)
            self.assertEqual(by_name['unattempted']['compiled'],'')
            self.assertIn('unsupported LLVM opcode',by_name['backend']['compiler_cause'])

    def test_build_verdicts_are_published_before_boot_and_survive_boot_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            (p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'compilation.json').write_text(json.dumps([dict(function='f',stage='compiled')]))
            (p/'loads.csv').write_text('function,load_tier\nf,verified\n')
            config=dict(staged=True,definitions=str(p/'definitions.tsv'),census=str(p),
                        native_vmlinux='native',verification_records=str(p/'loads.csv'),
                        boot=dict(aot_vmlinux='aot'))
            def step(raw,stage,*args,**kwargs):
                if stage=='boot':
                    checkpoint=p/'today/stages/verification.csv'
                    summary={r['metric']:r['value'] for r in csv.DictReader(checkpoint.open()) if r['record']=='summary'}
                    self.assertEqual(summary['verified'],'1')
                    self.assertEqual(summary['running_ebpf_from_boot'],'')
                    raise RuntimeError('boot unavailable')
            with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'run_step',side_effect=step):
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),1)
            self.assertTrue((p/'today/stages/compilation.csv').exists())
            self.assertTrue((p/'today/stages/verification/result.json').exists())

    def test_verifier_rejection_is_trusted_before_boot_and_backend_failure_is_native(self):
        definitions=[dict(id=n,function=n) for n in ['good','trusted','backend']]
        compiled={n:dict(compiled=n!='backend',compiler_stage='codegen') for n in ['good','trusted','backend']}
        rows=list(measure.definition_rows(definitions,compiled,[dict(function='good',tier='verified'),
                  dict(function='trusted',tier='trusted')],{},admitted=True))
        self.assertEqual([r['tier'] for r in rows],['verified','trusted','native'])
        summary={r['metric']:r['value'] for r in measure.summary_rows(rows,'verified')}
        self.assertEqual(summary['verified'],1)
        self.assertEqual(summary['native'],1)
        self.assertEqual(summary['running_ebpf_from_boot'],'')
        self.assertEqual(summary['live_replaceable'],'')

    def test_runtime_path_counts_publication_only_after_shared_workload_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'compilation.json').write_text(json.dumps([dict(function='f',stage='compiled')]))
            (p/'preparation.json').write_text(json.dumps(dict(inventory=[str(p/'definitions.tsv')])))
            (p/'files.json').write_text(json.dumps({'object.o':'/source/body.o','frames.tsv':'/source/frames.tsv'}))
            config=dict(staged=True,definitions_manifest=str(p/'preparation.json'),census=str(p),native_vmlinux='native',runtime=dict(cycles=1,files_manifest=str(p/'files.json')))
            load=dict(program_id=7,target_btf_id=42,
                      publication=dict(mechanism='entry_link',published=True,restored=True))
            def step(raw,stage,*args,**kwargs):
                if stage=='runtime':
                    forwarded=json.loads((raw/'runtime.json').read_text())
                    self.assertEqual(forwarded['files'],{'image/object.o':'/source/body.o','image/frames.tsv':'/source/frames.tsv'})
                    folder=raw/'runtime/linked';folder.mkdir(parents=True,exist_ok=True)
                    receipt=dict(returncode=0,functions=[dict(function='f',tier='trusted',copies=[dict(load=load)])])
                    (folder/'tiers.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode()))
            with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'run_step',side_effect=step),patch.object(measure,'compare_stderr') as comparison:
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),0)
                self.assertTrue(comparison.call_args.kwargs['runtime'])
                self.assertEqual(comparison.call_args.args[1],p/'raw/runtime')
            rows=list(csv.DictReader((p/'today/stages/runtime.csv').open()))
            self.assertEqual(next(r['value'] for r in rows if r['metric']=='running_ebpf_runtime'),'1')
            self.assertEqual(next(r['value'] for r in rows if r['metric']=='live_replaceable'),'1')
            for damaged in ('restored','mechanism','program_id','target_btf_id'):
                with self.subTest(damaged=damaged):
                    invalid={**load,'publication':dict(load['publication'])}
                    if damaged in invalid['publication']:
                        invalid['publication'][damaged]=False if damaged=='restored' else 'unrecognized'
                    else:
                        invalid[damaged]=0
                    original=load
                    load=invalid
                    with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'run_step',side_effect=step),patch.object(measure,'compare_stderr'):
                        self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),0)
                    rows=list(csv.DictReader((p/'today/stages/runtime.csv').open()))
                    self.assertEqual(next(r['value'] for r in rows if r['metric']=='running_ebpf_runtime'),'1')
                    self.assertEqual(next(r['value'] for r in rows if r['metric']=='live_replaceable'),'')
                    load=original

    def test_runtime_failure_does_not_suppress_aot_and_sets_command_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'compilation.json').write_text(json.dumps([dict(function='f',stage='compiled')]))
            config=dict(staged=True,definitions=str(p/'definitions.tsv'),census=str(p),native_vmlinux='native',runtime={},boot=dict(aot_vmlinux='aot'))
            config['runtime']=dict(cycles=1)
            def step(raw,stage,*args,**kwargs):
                if stage=='runtime':raise RuntimeError('runtime publication unsupported')
            with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'run_step',side_effect=step) as run,patch.object(measure,'compare_stderr'),patch.object(measure,'image_tiers',return_value=[dict(function='f',tier='trusted')]):
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),1)
                self.assertIn('boot',[c.args[1] for c in run.call_args_list])
            receipt=json.loads((p/'today/result.json').read_text())
            self.assertEqual(receipt['status'],'passed')
            self.assertEqual(receipt['runtime_status'],'failed')

    def test_live_records_require_every_copy_restore_and_matching_outputs_and_images(self):
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)
            def put(path,data):
                target=raw/path;target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(gzip.compress(data if isinstance(data,bytes) else json.dumps(data).encode()))
            put('boot/00-native-command.json.gz',dict(image_sha256='native'))
            put('boot/00-aot-command.json.gz',dict(image_sha256='aot'))
            for arm,image in [('native','native'),('aot-view','aot')]:
                put('live/'+arm+'/run-command.json.gz',dict(image_sha256=image))
                put('live/'+arm+'/run/launch.rc.gz',b'0\n')
                put('live/'+arm+'/run/during.bin.gz',b'different-prefix!'+b'source output')
                put('live/'+arm+'/run/during.stderr.gz',b'')
            publication=dict(mechanism='kernel_rule',published=True,restored=True)
            load=dict(program_id=7,target_btf_id=42,publication=publication)
            receipt=dict(returncode=0,functions=[dict(function='f',tier='trusted',
                copies=[dict(load=load),dict(load=dict(load,publication=dict(publication,restored=False)))])])
            put('live/aot-view/run/transaction.json.gz',receipt)
            spec=dict(native_arm='native',outputs=[dict(file='during.bin',offset=17),dict(file='during.stderr')])
            definitions=[dict(id='f',function='f'),dict(id='n',function='n')]
            args=(spec,raw,'aot-view',raw/'boot/00-aot-command.json.gz',definitions)
            tiers,live=measure.replacement_rows(*args)
            self.assertEqual([r['tier'] for r in tiers],['trusted','native'])
            self.assertEqual(live,{'f':''})
            rows=list(measure.definition_rows(definitions,{},[dict(function='f',tier='trusted'),dict(function='n',tier='native')],{},booted=True,live=live))
            self.assertEqual([r['live_replaceable'] for r in rows],['',0])
            receipt['functions'][0]['copies'][1]['load']['publication']['restored']=True
            put('live/aot-view/run/transaction.json.gz',receipt)
            self.assertEqual(measure.replacement_rows(*args)[1],{'f':1})
            receipt['functions'][0]['copies'].append({})
            put('live/aot-view/run/transaction.json.gz',receipt)
            self.assertEqual(measure.replacement_rows(*args)[0][0]['tier'],'unknown')
            self.assertEqual(measure.replacement_rows(*args)[1],{'f':''})
            receipt['functions'][0]['copies']=[dict(load=dict(load,publication=None))]
            put('live/aot-view/run/transaction.json.gz',receipt)
            self.assertEqual(measure.replacement_rows(*args)[1],{'f':''})
            put('live/aot-view/run/during.stderr.gz',b'workload warning')
            with self.assertRaisesRegex(RuntimeError,'output mismatch'):measure.replacement_rows(*args)
            put('live/aot-view/run-command.json.gz',dict(image_sha256='another-image'))
            with self.assertRaisesRegex(ValueError,'measured image'):measure.replacement_rows(*args)
            put('live/aot-view/run-command.json.gz',dict(image_sha256='aot'))
            put('live/native/run-command.json.gz',dict(image_sha256='another-native'))
            with self.assertRaisesRegex(ValueError,'measured native'):measure.replacement_rows(*args)

    def test_live_stage_preserves_boot_result_and_reports_paths_independently(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            config=dict(staged=True,definitions=str(p/'definitions.tsv'),census=str(p),
                native_vmlinux='native',boot=dict(aot_vmlinux='aot'),live=dict(command=['existing-control'],
                    outputs=[],arms=dict(runtime='runtime-view',aot='aot-view')))
            def evidence(spec,raw,arm,*args):
                if arm=='runtime-view':raise FileNotFoundError('workload stderr missing')
                return [dict(function='f',tier='trusted')],{'f'}
            with patch.object(measure,'run_step'),patch.object(measure,'compare_stderr'), \
                 patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]), \
                 patch.object(measure,'image_tiers',return_value=[dict(function='f',tier='trusted')]), \
                 patch.object(measure,'replacement_rows',side_effect=evidence):
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),1)
            result=json.loads((p/'today/result.json').read_text())
            self.assertEqual((result['status'],result['live_status'],result['runtime_status']),('passed','passed','failed'))
            rows=list(csv.DictReader((p/'today.csv').open()))
            self.assertEqual(next(r['value'] for r in rows if r['metric']=='live_replaceable'),'1')
            rows=list(csv.DictReader((p/'today/stages/aot-boot.csv').open()))
            self.assertEqual(next(r['value'] for r in rows if r['metric']=='live_replaceable'),'')

    def test_missing_image_placement_keeps_running_and_native_totals_unknown(self):
        rows = list(measure.definition_rows([dict(id='0',function='f')],
                    dict(f=dict(compiled=True)), [], {}, booted=True))
        self.assertEqual(rows[0]['tier'], 'unknown')
        summary = {r['metric']:r['value'] for r in measure.summary_rows(rows,'passed')}
        for name in ('running_ebpf_from_boot','verified','native'):
            self.assertEqual(summary[name], '')

    def test_failed_boot_and_missing_compile_receipt_are_unknown(self):
        rows = list(measure.definition_rows([dict(id='0', function='f')], {},
                    [dict(function='f', tier='verified')], {}))
        self.assertEqual(rows[0]['tier'], 'unknown')
        summary = {r['metric']: r['value'] for r in measure.summary_rows(rows, 'failed')}
        for name in ('compiled', 'running_ebpf_from_boot', 'verified', 'live_replaceable', 'native'):
            self.assertEqual(summary[name], '')

    def test_native_causes_and_explicit_mapping(self):
        definitions = [dict(id='0', function='f', native_entry='real_f'), dict(id='1', function='g')]
        compiled = dict(f=dict(compiled=False, compiler_stage='codegen'), g=dict(compiled=True))
        tiers = [dict(function='real_f', tier='native'), dict(function='g', tier='native')]
        rows = list(measure.definition_rows(definitions, compiled, tiers,
                    dict(g='jit_errno_95'), booted=True, live={'f'}))
        self.assertEqual([r['cause'] for r in rows], ['compiler:codegen', 'jit_errno_95'])
        self.assertEqual([r['live_replaceable'] for r in rows], [0, 0])
        summary = measure.summary_rows(rows, 'passed')
        self.assertEqual([r['metric'] for r in summary], ['definitions', 'compiled',
            'running_ebpf_from_boot', 'verified', 'live_replaceable', 'native'])
        self.assertEqual(summary[-1]['value'], 2)
        mismatch = list(measure.definition_rows([dict(id='0', function='f', source_mismatch=True)],
                        dict(f=dict(compiled=True)), [dict(function='f', tier='verified')], {}, booted=True))[0]
        self.assertEqual(mismatch['tier'], 'unknown')
        self.assertEqual(mismatch['compiled'], '')
        self.assertEqual(mismatch['verified'], '')

    def test_nested_context_failure_survives_a_trusted_load_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'old.csv').write_text('function\nf\nmissing\n')
            (p/'functions').write_text(json.dumps(dict(function='f', tier='native'))+'\n')
            failure = dict(failure_class='unresolved_symbol', verified_failure=dict(
                failure_class='program_context', diagnostic="func 'f' size 1 must be 8"))
            (p/'components').write_text(json.dumps(dict(members=['f'], failure=failure))+'\n')
            result = measure.compare_diagnostics(dict(old_bindings=p/'old.csv',
                component_functions=p/'functions', components=p/'components'), p)
            self.assertEqual(result['program_context_functions'], 1)
            self.assertEqual(result['old_component_tiers'], dict(native=1, absent=1))

    def test_failed_link_writes_unknown_counts_and_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'census/rows').mkdir(parents=True)
            (p/'census/rows/0.json.gz').write_bytes(gzip.compress(json.dumps(
                dict(function='f', compiled=True)).encode()))
            config = dict(definitions=str(p/'definitions.tsv'), census=str(p/'census'), link={}, native_vmlinux='native')
            with patch.object(measure, 'image_definitions', return_value=[dict(id='0',function='f')]), \
                    patch.object(measure, 'run_step', side_effect=[None,RuntimeError('real linker failure')]):
                self.assertEqual(measure.measure(config, p/'daily.csv', p/'raw'), 1)
            rows = list(csv.DictReader((p/'daily.csv').open()))
            self.assertEqual(next(r for r in rows if r['metric']=='verified')['value'], '')
            self.assertIn('real linker failure', (p/'daily/analysis.md').read_text())

    def test_cli_forwards_measure_arguments_and_exit(self):
        with patch.object(measure, 'main', return_value=1) as handler:
            self.assertEqual(cli.main(['measure', '--config', 'a b.json']), 1)
            handler.assert_called_once_with(['--config', 'a b.json'])

    def test_success_calls_shared_export_link_and_kvm_tools(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'census/rows').mkdir(parents=True)
            (p/'census/rows/0.json.gz').write_bytes(gzip.compress(json.dumps(
                dict(function='f', compiled=False, compiler_stage='codegen')).encode()))
            config = dict(definitions=str(p/'definitions.tsv'), census=str(p/'census'),
                          export=dict(files='files.json'), link=dict(manifest='manifest.json'),
                          native_vmlinux='native',boot=dict(aot_vmlinux='aot',export_transport='serial'))
            with patch.object(measure, 'image_definitions',return_value=[dict(id='0',function='f')]), \
                    patch.object(measure, 'image_tiers',return_value=[dict(function='f',tier='trusted')]) as tiers, \
                    patch.object(measure, 'compare_stderr'), \
                    patch.object(measure, 'run_step') as run:
                self.assertEqual(measure.measure(config, p/'daily.csv', p/'raw'), 0)
            self.assertEqual([c.args[2][2] for c in run.call_args_list if c.args[2][1]=='-m'],
                             ['tools.aot.census_export', 'tools.aot.build', 'tools.eval'])
            boot_argv = next(c.args[2] for c in run.call_args_list if c.args[1] == 'boot')
            self.assertEqual(boot_argv[:4], [sys.executable, '-m', 'tools.eval', 'image-workloads'])
            boot_call = next(c for c in run.call_args_list if c.args[1] == 'boot')
            self.assertEqual(boot_call.kwargs['env']['KVM_EXPORT_TRANSPORT'], 'serial')
            row = next(r for r in csv.DictReader((p/'daily.csv').open()) if r['record']=='function')
            self.assertEqual(row['tier'], 'trusted')
            self.assertEqual(row['verified'], '0')
            self.assertEqual(row['compiled'], '1')
            self.assertEqual(row['compiler_cause'], '')
            tiers.assert_called_once_with('aot')

    def test_supplied_rung_image_is_measured_without_rebuilding_its_mechanism(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            (p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'compilation.json').write_text(json.dumps([dict(function='f',stage='compiled')]))
            config=dict(definitions=str(p/'definitions.tsv'),census=str(p),
                        native_vmlinux='native',boot=dict(aot_vmlinux='supplied-aot'))
            with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]), \
                    patch.object(measure,'image_tiers',return_value=[dict(function='f',tier='trusted')]), \
                    patch.object(measure,'compare_stderr'),patch.object(measure,'run_step') as run:
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),0)
            self.assertEqual([call.args[1] for call in run.call_args_list],
                             ['native-definitions','final-definitions','boot'])

    def test_tiers_come_from_the_linked_elf_table(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            text = 'function,tier\nf,verified\ng,trusted\nh,native\n'
            (p/'image.c').write_text(
                'const char __ebpfos_aot_tiers_start[] = '+json.dumps(text)+';\n'
                '__asm__(".globl __ebpfos_aot_tiers_end\\n.set __ebpfos_aot_tiers_end, '
                '__ebpfos_aot_tiers_start + '+str(len(text))+'");\n'
                'void f(void) {}\n')
            subprocess.run(['clang-18', '-nostdlib', '-no-pie', '-Wl,-e,f',
                            str(p/'image.c'), '-o', str(p/'image')], check=True)
            self.assertEqual(measure.image_tiers(p/'image'), [
                dict(function='f',tier='verified'), dict(function='g',tier='trusted'),
                dict(function='h',tier='native')])

    def test_daily_limit_keeps_failed_status_and_new_done_item_triggers_run(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'docs').mkdir()
            (p/'docs/implementation.md').write_text('| A1 | **Done.** | X |\n')
            (p/'config.json').write_text('{}')
            date = measure.datetime.now(measure.timezone.utc).strftime('%Y-%m-%d')
            prior = p/'out'/date
            prior.mkdir(parents=True)
            (prior/'result.json').write_text(json.dumps(dict(status='failed',
                completed_items=['A1'], timestamp='1')))
            argv = ['--config', str(p/'config.json'), '--out', str(p/'out')]
            with patch.object(measure, 'ROOT', p), patch.object(measure, 'measure', return_value=0) as run:
                self.assertEqual(measure.main(argv), 1)
                run.assert_not_called()
                (prior/'result.json').write_text(json.dumps(dict(status='passed',live_status='failed',
                    completed_items=['A1'],timestamp='1')))
                self.assertEqual(measure.main(argv),1)
                run.assert_not_called()
                (p/'docs/implementation.md').write_text('| A1 | **Done.** | X |\n| A2 | **Done.** | X |\n')
                self.assertEqual(measure.main(argv), 0)
                self.assertEqual(run.call_args.args[1].name, date+'-02.csv')

    def test_staged_publication_is_not_blocked_by_the_legacy_daily_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'docs').mkdir()
            (p/'docs/implementation.md').write_text('| A3d | **In progress.** | IMAGE |\n')
            config=p/'config.json';config.write_text('{"staged":true}')
            date=measure.datetime.now(measure.timezone.utc).strftime('%Y-%m-%d')
            prior=p/'out'/date;prior.mkdir(parents=True)
            failed=dict(status='failed',completed_items=[],timestamp='1',raw='old-raw')
            (prior/'result.json').write_text(json.dumps(failed))
            with patch.object(measure,'ROOT',p),patch.object(measure,'measure',return_value=0) as run:
                self.assertEqual(measure.main(['--config',str(config),'--out',str(p/'out')]),0)
                self.assertEqual(run.call_args.args[1].name,date+'-02.csv')
                self.assertEqual(run.call_args.kwargs['completed'],[])
            self.assertEqual(json.loads((prior/'result.json').read_text()),failed)

    def test_completed_substep_allows_one_attempt_while_parent_rung_remains_open(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'docs').mkdir()
            (p/'docs/implementation.md').write_text('| A3d | **In progress.** | IMAGE |\n')
            config=p/'config.json';config.write_text('{"measurement_rung":"minimal"}')
            date=measure.datetime.now(measure.timezone.utc).strftime('%Y-%m-%d')
            old=p/'out/rungs/minimal'/date;old.mkdir(parents=True)
            failed=dict(status='failed',completed_items=[],timestamp='1',raw='old-raw')
            (old/'result.json').write_text(json.dumps(failed))
            argv=['--config',str(config),'--out',str(p/'out')]
            def finish(recipe,output,raw,*,completed):
                destination=output.with_suffix('');destination.mkdir()
                (destination/'result.json').write_text(json.dumps(dict(status='passed',
                    completed_items=completed,timestamp='2',raw=str(raw))))
                return 0
            with patch.object(measure,'ROOT',p),patch.object(measure,'measure',side_effect=finish) as run:
                self.assertEqual(measure.main(argv),1)
                run.assert_not_called()
                config.write_text(json.dumps(dict(measurement_rung='minimal',
                    completed_milestones=['startup-pic'])))
                self.assertEqual(measure.main(argv),1)
                run.assert_not_called()
                (p/'docs/implementation.md').write_text(
                    '| A3d | **In progress.** | IMAGE |\n| startup-pic | **Done.** | IMAGE |\n')
                self.assertEqual(measure.main(argv),0)
                self.assertEqual(run.call_args.kwargs['completed'],['startup-pic'])
                self.assertEqual(run.call_args.args[1].name,date+'-02.csv')
                self.assertEqual(measure.main(argv),0)
                run.assert_called_once()
            self.assertEqual(json.loads((old/'result.json').read_text()),failed)

    def test_dwarf_resolves_abstract_origins_and_excludes_assembly(self):
        text = '''0x0000000c: DW_TAG_compile_unit
  DW_AT_language (DW_LANG_C11)
0x00000020:   DW_TAG_subprogram
  DW_AT_name ("real")
  DW_AT_decl_file ("kernel/file.c")
0x00000030:   DW_TAG_subprogram
  DW_AT_low_pc (0xffffffff81000100)
  DW_AT_abstract_origin (0x00000020 "real")
0x00000040: DW_TAG_compile_unit
  DW_AT_language (DW_LANG_Mips_Assembler)
0x00000050:   DW_TAG_subprogram
  DW_AT_low_pc (0xffffffff81000200)
  DW_AT_name ("assembly")
  DW_AT_decl_file ("kernel/entry.S")
'''
        rows = measure.dwarf_definitions(text.splitlines())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['name'], 'real')
        self.assertEqual(rows[0]['address'], 0xffffffff81000100)

    def test_stderr_difference_fails_the_output_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            for arm, data in [('native', b''), ('aot', b'unexpected error\n')]:
                place = p/('00-'+arm)
                place.mkdir()
                (place/'busybox.stderr.gz').write_bytes(gzip.compress(data))
            with self.assertRaisesRegex(RuntimeError, 'stderr mismatch'):
                measure.compare_stderr(dict(cycles=1, workloads=[dict(name='busybox')]), p)
            rows = list(csv.DictReader((p/'stderr-comparison.csv').open()))
            self.assertEqual(rows[0]['matched'], '0')

    def test_resume_after_midnight_uses_the_saved_attempt(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'docs').mkdir()
            (p/'docs/implementation.md').write_text('')
            (p/'config.json').write_text('{"current":true}')
            prior = p/'out/2000-01-01'
            prior.mkdir(parents=True)
            (prior/'config.json').write_text('{"saved":true}')
            (prior/'result.json').write_text(json.dumps(dict(status='failed',
                completed_items=['A1'], timestamp='2000-01-01',raw=str(p/'raw'))))
            with patch.object(measure, 'ROOT', p), patch.object(measure, 'measure', return_value=1) as run:
                self.assertEqual(measure.main(['--config',str(p/'config.json'),
                    '--out',str(p/'out'),'--resume']),1)
                self.assertEqual(run.call_args.args[0],dict(saved=True))
                self.assertEqual(run.call_args.args[1],p/'out/2000-01-01.csv')
                self.assertTrue(run.call_args.kwargs['resume'])

    def test_configuration_rungs_have_separate_reports_and_scheduling(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'docs').mkdir()
            (p/'docs/implementation.md').write_text('')
            date = measure.datetime.now(measure.timezone.utc).strftime('%Y-%m-%d')
            prior = p/'out/rungs/minimal'/date
            prior.mkdir(parents=True)
            (prior/'result.json').write_text(json.dumps(dict(status='passed',
                completed_items=[], timestamp='1')))
            config = p/'config.json'
            config.write_text('{"native_vmlinux":"network-elf","definitions":"network-c.tsv"}')
            argv=['--config',str(config),'--out',str(p/'out')]
            with patch.object(measure,'ROOT',p), patch.object(measure,'measure',return_value=0) as run:
                self.assertEqual(measure.main(argv+['--rung','minimal']),0)
                run.assert_not_called()
                self.assertEqual(measure.main(argv+['--rung','network']),0)
                recipe,output,raw=run.call_args.args
                self.assertEqual(recipe['native_vmlinux'],'network-elf')
                self.assertEqual(recipe['definitions'],'network-c.tsv')
                self.assertEqual(recipe['measurement_rung'],'network')
                self.assertEqual(output,p/'out/rungs/network'/(date+'.csv'))
                self.assertEqual(raw,p/'results'/('measure-network-'+date))


if __name__ == '__main__':
    unittest.main()
