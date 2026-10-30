"""Every evaluation lowering/link stage shares the production error boundary."""
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import run
from runtime.link.pipeline import PipelineBug


class PipelineOutcomes(unittest.TestCase):
    def test_actual_preparation_failure_is_recorded_and_raised(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(run, 'CACHE', None):
                for kind in ('lower/types', 'link/source', 'link/driver'):
                    log = root/(kind.replace('/', '-')+'.gz')
                    with self.assertRaises(PipelineBug):
                        run.cached_command(kind, ['/bin/false'], log, {}, {})
                    receipt = json.loads(log.with_suffix('.pipeline-bug.json').read_text())
                    self.assertEqual(receipt['outcome'], 'pipeline_bug')
                    self.assertEqual(receipt['returncode'], 1)
                # Only the producer's body-emission status can retain native.
                self.assertEqual(run.cached_command('lower/codegen',
                    ['/bin/sh', '-c', 'exit 8'], root/'codegen.gz', {}, {})[0], 8)

    def test_timeout_or_killed_backend_is_not_an_emission_decision(self):
        with tempfile.TemporaryDirectory() as directory:
            for code in (1, 2, 3, 4, 5, 6, 7, 124, 125, 126, 127, 137, -9):
                with patch.object(run, '_cached_command', return_value=(code, 'raw failure')):
                    with self.assertRaises(PipelineBug):
                        run.cached_command('link/codegen', ['llc-18'],
                            Path(directory)/'codegen.gz', {}, {})
