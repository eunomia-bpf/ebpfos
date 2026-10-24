"""Recovered worker progress must not retain an earlier terminal failure."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from tools.whole_image import link_census as census


class Progress(unittest.TestCase):
    def test_split_lines_and_final_line_preserve_the_link_headline(self):
        state = dict(verified_linked=3707)
        progress = census.SourceProgress(state)
        text = (b'run results/current; compiler\nload preparation 10/12\n'
                b'compiled 7; stock-load candidates 3\n'
                b'stock verdict cache: 1 reused; 2 need KVM\n'
                b'KVM batch complete; admitted 2')
        for offset in range(0, len(text), 3): progress.feed(text[offset:offset+3])
        progress.feed(b'', final=True)
        self.assertEqual(state['source_run'], 'results/current')
        self.assertEqual(state['source_load_candidates'], 3)
        self.assertEqual(state['source_admitted_programs'], 2)
        self.assertEqual(state['verified_linked'], 3707)

    def test_restarted_child_clears_old_failure_and_retains_actual_child_exit(self):
        base = Path('/var/tmp/ebpfos-wk/census-supervision'); base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as temporary:
            root = Path(temporary); state = dict(returncode=2, child_returncode=-9)
            with patch.object(census, 'STATE', root/'state.json'), \
                 patch('tools.whole_image.scratch_space.ROOT', root/'scratch'), \
                 patch('tools.whole_image.scratch_space.allocated', return_value=0):
                code = census.execute([sys.executable, '-c',
                    "print('compiled 7; stock-load candidates 3'); print('KVM batch complete; admitted 2')"],
                    root, 'source-resume-control', state)
                saved = json.loads((root/'state.json').read_text())
            self.assertEqual(code, 0)
            self.assertNotIn('returncode', saved)
            self.assertEqual(saved['previous_returncode'], 2)
            self.assertEqual(saved['child_returncode'], 0)
            self.assertFalse(saved['child_running'])
            self.assertEqual(saved['source_admitted_programs'], 2)

    def test_adopted_worker_keeps_scratch_stop_without_immediate_restart(self):
        base = Path('/var/tmp/ebpfos-wk/census-supervision'); base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as temporary:
            root = Path(temporary); raw = root/'raw'; raw.mkdir()
            state = dict(pid=9999, child_pid=8888, raw=str(raw), source_run=str(root/'incomplete'), cache_policy='terminal', returncode=2)
            (root/'state.json').write_text(json.dumps(state))
            read, write = os.pipe(); running = {'value': True}
            def stop(pid, sig):
                self.assertEqual(pid, 8888)
                running['value'] = False
            try:
                with patch.object(census, 'STATE', root/'state.json'), \
                     patch.object(census, 'active', side_effect=lambda pid: pid == 8888 and running['value']), \
                     patch.object(census.os, 'open', return_value=read), \
                     patch.object(census.os, 'killpg', side_effect=stop) as killed, \
                     patch('tools.whole_image.scratch_space.allocated', return_value=40000000000), \
                     patch.object(census, 'execute') as restarted:
                    saved = census.recover(SimpleNamespace())
                self.assertEqual(saved['returncode'], 2)
                self.assertIn('scratch cap stopped adopted worker', saved['phase'])
                self.assertFalse(saved['child_running'])
                killed.assert_called_once()
                restarted.assert_not_called()
            finally: os.close(write)


if __name__ == '__main__': unittest.main()
