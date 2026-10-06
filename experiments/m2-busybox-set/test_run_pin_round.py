#!/usr/bin/env python3
"""Host orchestration checks; no execution or verifier credit."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest


class ProducerWaitTest(unittest.TestCase):
    def test_phase_starts_after_producer_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            marker, output = root / 'complete', root / 'executed'
            commands = root / 'commands.json'
            commands.write_text(json.dumps([['report', [sys.executable, '-c',
                'from pathlib import Path; import sys; Path(sys.argv[1]).write_text("done")',
                str(output)]]]))
            process = subprocess.Popen([
                sys.executable, str(Path(__file__).with_name('run-pin-round.py')),
                '--commands', str(commands), '--out', str(root / 'state'),
                '--wait-for', str(marker)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                deadline = time.monotonic() + 5
                waiting = root / 'state/wait-state.json'
                while not waiting.exists() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertFalse(json.loads(waiting.read_text())['complete'])
                self.assertIsNone(process.poll())
                self.assertFalse(output.exists())
                marker.write_text('producer finished')
                stdout, stderr = process.communicate(timeout=5)
                self.assertEqual(process.returncode, 0, stderr.decode())
                self.assertEqual(output.read_text(), 'done')
                self.assertTrue(json.loads(waiting.read_text())['complete'])
                state = json.loads((root / 'state/phase-state.json').read_text())
                self.assertEqual(state['report']['exit'], 0)
                self.assertIn(b'report 0', stdout)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate()


if __name__ == '__main__':
    unittest.main()
