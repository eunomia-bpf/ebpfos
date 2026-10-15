"""A queued compiler rerun must preserve unpublished predecessor evidence."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('module_followup',Path(__file__).with_name('followup.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class FollowupPublication(unittest.TestCase):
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


if __name__=='__main__':unittest.main()
