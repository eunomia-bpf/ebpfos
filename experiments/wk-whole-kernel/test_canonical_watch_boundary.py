"""Retired native-boundary requests must not redirect a completed census."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import single_pass_benchmark


class CanonicalWatchBoundary(unittest.TestCase):
    def test_stale_image_requests_leave_the_completed_census_on_its_image(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);queue=root/'.build/wk-whole-kernel';queue.mkdir(parents=True)
            request=dict(kernel_build='/retired/image',native_boundary_data='/retired/candidate-definition.json.gz')
            for name in ['guest-refresh.json','kernel-transition.json']:
                (queue/name).write_text(json.dumps(request))
            runner=SimpleNamespace(ROOT=root,CACHE=SimpleNamespace(run=root/'completed'))
            with patch('os.execv')as execute:
                single_pass_benchmark.pending(SimpleNamespace(limit=0),runner)
            execute.assert_not_called()
            self.assertEqual(sorted(p.name for p in queue.iterdir()),['guest-refresh.json','kernel-transition.json'])


if __name__=='__main__':unittest.main()
