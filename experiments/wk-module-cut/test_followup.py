"""A queued compiler rerun must preserve unpublished predecessor evidence."""
import importlib.util
import gzip
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('module_followup',Path(__file__).with_name('followup.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class FollowupPublication(unittest.TestCase):
    def test_regression_inputs_are_required_before_successor_retirement(self):
        with tempfile.TemporaryDirectory() as directory:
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
            with patch.object(module,'ROOT',root),patch.object(module,'published',side_effect=[False,True]), \
                 patch.object(module,'submit') as submit,patch.object(module.time,'sleep'):
                evidence=module.wait_for_publication(state)
            self.assertIn('docs/current/regression-typed-inputs.csv',evidence)
            self.assertIn('docs/current/regression-typed-inputs.md',evidence)
            self.assertTrue((raw/'sched/regression-typed-inputs.zip').is_file())
            submit.assert_called_once()

    def test_slim_image_retains_the_predecessors_native_frame_source(self):
        with tempfile.TemporaryDirectory() as directory:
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
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);previous=root/'previous';work=root/'work';raw=root/'raw';image=root/'image'
            (previous/'sched').mkdir(parents=True);raw.mkdir();(image/'kernel/ebpfos').mkdir(parents=True)
            (previous/'sched/native-inline.bc.gz').write_bytes(gzip.compress(b'old fixture'))
            (image/'kernel/ebpfos/native_inline.o').write_bytes(b'new fixture')
            module.carry_native_inline(previous,work,raw,image)
            self.assertEqual((work/'inputs/native-inline.bc').read_bytes(),b'new fixture')

    def test_missing_frame_sources_do_not_invent_an_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            self.assertIsNone(module.carry_native_inline(root/'previous',root/'work',root,root/'image'))
            self.assertFalse((root/'work/inputs/native-inline.bc').exists())

    def test_doc_only_updates_do_not_trigger_a_different_compiler_snapshot(self):
        with patch.object(module.subprocess,'check_output',side_effect=['new-head\n','docs/implementation.md\ntools/componentizer/test_driver.cpp\n']):
            self.assertEqual(module.coalesced_revision('requested'),'requested')

    def test_waiting_request_coalesces_later_committed_compiler_changes(self):
        with patch.object(module.subprocess,'check_output',side_effect=['new-head\n','tools/componentizer/idioms/writer_argument_contracts.h\n']):
            self.assertEqual(module.coalesced_revision('requested'),'new-head')

    def test_audited_result_waits_for_actual_analysis_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'results/run';output=root/'docs/run'
            (raw/'sched').mkdir(parents=True);output.mkdir(parents=True)
            (raw/'sched/audit.json.gz').write_bytes(b'host test fixture')
            (output/'analysis.md').write_text('Measured predecessor.')
            (output/'counts.csv').write_text('functions\n827\n')
            state=dict(raw=str(raw),output=str(output))
            with patch.object(module,'ROOT',root),patch.object(module,'published',side_effect=[False,True]) as pushed,patch.object(module.time,'sleep') as sleep:
                evidence=module.wait_for_publication(state)
            self.assertEqual(pushed.call_count,2)
            sleep.assert_called_once_with(30)
            self.assertEqual(set(evidence),{'docs/run/analysis.md','docs/run/counts.csv'})

    def test_compiler_checkpoint_alone_cannot_start_the_followup(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'results/run';output=root/'docs/run'
            (raw/'sched').mkdir(parents=True);output.mkdir(parents=True)
            (output/'setup.md').write_text('Pending.')
            def complete(_):
                (raw/'sched/audit.json.gz').write_bytes(b'host test fixture')
                (output/'analysis.md').write_text('Measured predecessor.')
            with patch.object(module,'ROOT',root),patch.object(module,'published',return_value=True) as pushed,patch.object(module.time,'sleep',side_effect=complete) as sleep:
                module.wait_for_publication(dict(raw=str(raw),output=str(output)))
            sleep.assert_called_once_with(30)
            self.assertEqual(pushed.call_count,1)

    def test_new_guest_image_survives_predecessor_build_retirement(self):
        with tempfile.TemporaryDirectory() as directory:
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
