"""A queued compiler rerun must preserve unpublished predecessor evidence."""
import importlib.util
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('module_followup',Path(__file__).with_name('followup.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class FollowupPublication(unittest.TestCase):
    def module_fixture(self,root,raw,name='original'):
        members=root/'experiments/wk-module-cut/large-members.csv'
        members.parent.mkdir(parents=True)
        members.write_text('module,function\nkernel/sched,'+name+'\n')
        rows=raw/'sched/per-function.jsonl.gz'
        if not rows.exists():
            rows.write_bytes(gzip.compress(json.dumps(dict(function=name,id=7,compiled=False,admitted=False)).encode()+b'\n'))

    def test_safe_path_launch_can_import_the_whole_module_retainer(self):
        root=Path(__file__).resolve().parents[2]
        code="import runpy;runpy.run_path('experiments/wk-module-cut/followup.py');import module_inputs;print(module_inputs.__file__)"
        env=dict(os.environ);env.pop('PYTHONPATH',None)
        result=subprocess.run(['python3','-P','-c',code],cwd=root,env=env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(Path(result.stdout.strip()),root/'experiments/wk-module-cut/module_inputs.py')

    def test_regression_inputs_are_required_before_successor_retirement(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            root=Path(directory);raw=root/'results/current';previous=root/'results/previous';output=root/'docs/current'
            (raw/'sched/units').mkdir(parents=True);(previous/'sched').mkdir(parents=True);output.mkdir(parents=True)
            (raw/'sched/audit.json.gz').write_bytes(b'host audit fixture')
            (raw/'sched/per-function.jsonl.gz').write_bytes(gzip.compress(
                b'{"function":"lost","id":7,"compiled":true,"admitted":false}\n'))
            (raw/'sched/units/7.bc.gz').write_bytes(gzip.compress(b'actual fixture bytes'))
            (previous/'sched/result.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                root_rows=[dict(function='lost',admitted=True)])).encode()))
            (output/'analysis.md').write_text('Completed host fixture.')
            (output/'first-stop-functions.csv').write_text('function,movement\nlost,regressed\n')
            state=dict(raw=str(raw),output=str(output),previous_raw=str(previous))
            self.module_fixture(root,raw,'lost')
            with patch.object(module,'ROOT',root),patch.object(module,'published',side_effect=[False,True]), \
                 patch.object(module,'submit') as submit,patch.object(module.time,'sleep'):
                evidence=module.wait_for_publication(state)
            self.assertIn('docs/current/regression-typed-inputs.csv',evidence)
            self.assertIn('docs/current/regression-typed-inputs.md',evidence)
            self.assertTrue((raw/'sched/regression-typed-inputs.zip').is_file())
            self.assertEqual(submit.call_count,2)
            self.assertIn('docs/current/whole-module-input-counts.csv',evidence)

    def test_slim_image_retains_the_predecessors_native_frame_source(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            root=Path(directory);previous=root/'previous';work=root/'work';raw=root/'raw'
            (previous/'sched').mkdir(parents=True);raw.mkdir()
            body=b'host native frame source fixture; not executable IR'
            (previous/'sched/native-inline.bc.gz').write_bytes(gzip.compress(body))
            receipt=module.carry_native_inline(previous,work,raw,root/'slim-image')
            self.assertEqual((work/'inputs/native-inline.bc').read_bytes(),body)
            self.assertEqual(receipt['sha256'],module.digest(body))
            shutil.rmtree(previous)
            self.assertEqual((work/'inputs/native-inline.bc').read_bytes(),body)
            self.assertEqual(json.loads(gzip.decompress((raw/'native-inline-handoff.json.gz').read_bytes())),receipt)

    def test_new_images_actual_native_frame_source_takes_precedence(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            root=Path(directory);previous=root/'previous';work=root/'work';raw=root/'raw';image=root/'image'
            (previous/'sched').mkdir(parents=True);raw.mkdir();(image/'kernel/ebpfos').mkdir(parents=True)
            (previous/'sched/native-inline.bc.gz').write_bytes(gzip.compress(b'old fixture'))
            (image/'kernel/ebpfos/native_inline.o').write_bytes(b'new fixture')
            module.carry_native_inline(previous,work,raw,image)
            self.assertEqual((work/'inputs/native-inline.bc').read_bytes(),b'new fixture')

    def test_missing_frame_sources_do_not_invent_an_input(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            root=Path(directory)
            self.assertIsNone(module.carry_native_inline(root/'previous',root/'work',root,root/'image'))
            self.assertFalse((root/'work/inputs/native-inline.bc').exists())

    def test_canonical_native_frame_handoff_borrows_through_an_image_alias(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);canonical=root/'canonical';image=canonical/'image'
            source=image/'kernel/ebpfos/native_inline.o'
            source.parent.mkdir(parents=True);source.write_bytes(b'canonical fixture')
            alias=root/'borrowed-image';alias.symlink_to(image)
            raw=root/'raw';raw.mkdir();work=root/'work'
            with patch.object(module,'CANONICAL_ROOT',canonical):
                receipt=module.carry_native_inline(root/'previous',work,raw,alias)
            self.assertTrue((work/'inputs/native-inline.bc').is_symlink())
            self.assertEqual((work/'inputs/native-inline.bc').resolve(),source)
            self.assertEqual(receipt['sha256'],module.digest(source.read_bytes()))

    def test_rt_registration_report_does_not_relabel_an_old_boot(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            root=Path(directory);raw=root/'results/old';output=root/'docs/old';image=root/'new-image'
            raw.mkdir(parents=True);output.mkdir(parents=True);image.mkdir()
            (raw/'candidate-definition.json.gz').write_bytes(b'host metadata fixture')
            (output/'counts.csv').write_text('module,compiled,own_body_admitted,closure_complete\n'
                                           'kernel/sched,813,323,81\n')
            recipes=root/'experiments/wk-module-cut';recipes.mkdir(parents=True)
            (recipes/'run.py').write_text('# host fixture; never executed\n')
            status=root/'experiments/wk-whole-kernel/STATUS.md';status.parent.mkdir(parents=True)
            status.write_text('# Host follow-up fixture\n')
            (root/'.build/wk-whole-kernel').mkdir(parents=True)
            report=root/'docs/rt-analysis.md';report.write_text('Published KVM evidence fixture.\n')
            state=dict(raw=str(raw),build=str(root/'.build/old'),output=str(output),
                       image=str(image),definition='native.def',image_sha256='old fixture',
                       source_reader='reader',compile_jobs=4,load_jobs=4,
                       next_inputs=dict(image=str(image),compile_jobs=8,load_jobs=6,
                       image_sha256='new fixture',registration_report=str(report)))
            with patch.object(module,'ROOT',root),patch.object(module,'retire'), \
                 patch.object(module.subprocess,'check_output',return_value=b'# frozen fixture\n'), \
                 patch.object(module.subprocess,'Popen',return_value=SimpleNamespace(pid=12345)), \
                 patch.object(module,'submit'):
                current=module.launch(state,'committed fixture',{})
            new_raw=Path(current['raw']);setup=Path(current['output'])/'setup.md'
            launched=json.loads(gzip.decompress((new_raw/'controller-launch.json.gz').read_bytes()))
            self.assertNotIn('--module-source-reader',launched['argv'])
            self.assertFalse((new_raw/'registry.json.gz').is_symlink())
            self.assertFalse((new_raw/'registry.serial.log.gz').exists())
            evidence=json.loads(gzip.decompress((new_raw/'registration-evidence.json.gz').read_bytes()))
            self.assertEqual(evidence['report'],str(report))
            self.assertEqual(current['registration_report'],str(report))
            self.assertEqual((current['compile_jobs'],current['load_jobs']),(8,6))
            self.assertEqual((state['compile_jobs'],state['load_jobs']),(4,4))
            self.assertIn('retired raw serial log is not reconstructed',setup.read_text())
            self.assertNotIn('reuses the measured bootstrap',setup.read_text())

    def test_doc_only_updates_do_not_trigger_a_different_compiler_snapshot(self):
        with patch.object(module.subprocess,'check_output',side_effect=['new-head\n','docs/implementation.md\ntools/componentizer/test_driver.cpp\n']):
            self.assertEqual(module.coalesced_revision('requested'),'requested')

    def test_waiting_request_coalesces_later_committed_compiler_changes(self):
        with patch.object(module.subprocess,'check_output',side_effect=['new-head\n','tools/componentizer/idioms/writer_argument_contracts.h\n']):
            self.assertEqual(module.coalesced_revision('requested'),'new-head')

    def test_compiler_orchestration_changes_trigger_a_refresh(self):
        with patch.object(module.subprocess,'check_output',side_effect=['new-head\n','tools/componentizer/component_link/component.py\n']):
            self.assertEqual(module.coalesced_revision('requested'),'new-head')

    def test_watch_waits_through_unchanged_compiler_before_selecting_arrival(self):
        with patch.object(module,'coalesced_revision',side_effect=['current','current','arrival']) as select, \
             patch.object(module.time,'sleep') as sleep:
            self.assertEqual(module.next_revision(dict(revision='current'),'current',True),'arrival')
        self.assertEqual(sleep.call_count,2)
        self.assertEqual([call.args[0] for call in select.call_args_list],['current']*3)

    def test_watch_uses_current_compiler_instead_of_an_older_requested_pin(self):
        with patch.object(module,'coalesced_revision',return_value='arrival') as select:
            self.assertEqual(module.next_revision(dict(revision='current'),'old-pin',True),'arrival')
        select.assert_called_once_with('current')

    def test_changed_queued_guest_runs_with_the_same_committed_compiler(self):
        state=dict(revision='current',image_sha256='old-image',
                   next_inputs=dict(image_sha256='new-image'))
        with patch.object(module,'coalesced_revision',return_value='current'), \
             patch.object(module.time,'sleep') as sleep:
            self.assertEqual(module.next_revision(state,'current',True),'current')
        sleep.assert_not_called()

    def test_same_guest_at_another_path_waits_for_a_compiler_change(self):
        state=dict(revision='current',image_sha256='same-image',
                   next_inputs=dict(image='/another/path',image_sha256='same-image'))
        with patch.object(module,'coalesced_revision',side_effect=['current','arrival']), \
             patch.object(module.time,'sleep') as sleep:
            self.assertEqual(module.next_revision(state,'current',True),'arrival')
        sleep.assert_called_once_with(30)

    def test_watch_joins_each_predecessor_before_launching_the_next(self):
        class Finished(Exception):pass
        first=dict(name='first',raw='/host-fixture/first',revision='first-pin')
        second=dict(name='second',raw='/host-fixture/second',revision='second-pin')
        events=[]
        def wait(state):
            events.append(('join',state['name']))
            if state is second:raise Finished()
            return {'pushed':'first'}
        def launch(state,revision,evidence):
            events.append(('launch',state['name'],revision,evidence));return second
        with patch.object(module,'packed'),patch.object(module,'retire'), \
             patch.object(module,'wait_for_publication',side_effect=wait), \
             patch.object(module,'next_revision',return_value='second-pin'), \
             patch.object(module,'launch',side_effect=launch):
            with self.assertRaises(Finished):module.follow(first,'first-pin',True)
        self.assertEqual(events,[('join','first'),('launch','first','second-pin',{'pushed':'first'}),('join','second')])

    def test_audited_result_waits_for_actual_analysis_publication(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            root=Path(directory);raw=root/'results/run';output=root/'docs/run'
            (raw/'sched').mkdir(parents=True);output.mkdir(parents=True)
            (raw/'sched/audit.json.gz').write_bytes(b'host test fixture')
            (output/'analysis.md').write_text('Measured predecessor.')
            (output/'counts.csv').write_text('functions\n827\n')
            state=dict(raw=str(raw),output=str(output))
            self.module_fixture(root,raw)
            with patch.object(module,'ROOT',root),patch.object(module,'published',side_effect=[False,True]) as pushed,patch.object(module.time,'sleep') as sleep:
                evidence=module.wait_for_publication(state)
            self.assertEqual(pushed.call_count,2)
            sleep.assert_called_once_with(30)
            self.assertTrue({'docs/run/analysis.md','docs/run/counts.csv',
                             'docs/run/whole-module-input-counts.csv'}<=set(evidence))

    def test_compiler_checkpoint_alone_cannot_start_the_followup(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            root=Path(directory);raw=root/'results/run';output=root/'docs/run'
            (raw/'sched').mkdir(parents=True);output.mkdir(parents=True)
            (output/'setup.md').write_text('Pending.')
            self.module_fixture(root,raw)
            def complete(_):
                (raw/'sched/audit.json.gz').write_bytes(b'host test fixture')
                (output/'analysis.md').write_text('Measured predecessor.')
            with patch.object(module,'ROOT',root),patch.object(module,'published',return_value=True) as pushed,patch.object(module.time,'sleep',side_effect=complete) as sleep:
                module.wait_for_publication(dict(raw=str(raw),output=str(output)))
            sleep.assert_called_once_with(30)
            self.assertEqual(pushed.call_count,1)

    def test_new_guest_image_survives_predecessor_build_retirement(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            root=Path(directory)
            provider=root/'provider/image'
            provider.mkdir(parents=True)
            (provider/'bzImage').write_bytes(b'host path fixture; not a boot image')
            old_build=root/'.build/wk-whole-kernel/previous'
            old_build.mkdir(parents=True)
            (old_build/'image').symlink_to(provider,target_is_directory=True)
            raw=root/'results/previous'
            raw.mkdir(parents=True)
            for name in ['candidate-definition.json.gz','registry.json.gz',
                         'registry.serial.log.gz','native-boundary.json.gz']:
                (raw/name).write_bytes(b'host metadata fixture')
            output=root/'docs/previous'
            output.mkdir(parents=True)
            (output/'counts.csv').write_text('module,compiled,own_body_admitted,closure_complete\n'
                                           'kernel/sched,548,190,70\n')
            recipes=root/'experiments/wk-module-cut'
            recipes.mkdir(parents=True)
            (recipes/'run.py').write_text('# host controller fixture; never executed\n')
            publisher=root/'experiments/wk-busybox-open'
            publisher.mkdir(parents=True)
            (publisher/'publish_scoped.py').write_text(
                'def retire_intermediates(*args, **kwargs):\n    return True\n')
            status=root/'experiments/wk-whole-kernel/STATUS.md'
            status.parent.mkdir(parents=True)
            status.write_text('# Batch\nTarget **kernel/sched**: completed predecessor.\n')
            state=dict(raw=str(raw),build=str(old_build),output=str(output),
                       image=str(old_build/'image'),definition='native.def',
                       image_sha256='host path fixture',source_reader='reader',
                       provider_image=str(provider))
            with patch.object(module,'ROOT',root), \
                 patch.object(module.subprocess,'check_output',return_value=b'# frozen fixture\n'), \
                 patch.object(module.subprocess,'Popen',return_value=SimpleNamespace(pid=12345)), \
                 patch.object(module,'submit'):
                module.launch(state,'committed fixture',{})
            current=json.loads((root/'.build/wk-whole-kernel/scheduler-refresh-current.json').read_text())
            shutil.rmtree(old_build)
            self.assertEqual((Path(current['image'])/'bzImage').read_bytes(),
                             b'host path fixture; not a boot image')
            self.assertEqual(Path(current['image']).resolve(),provider)


if __name__=='__main__':unittest.main()
