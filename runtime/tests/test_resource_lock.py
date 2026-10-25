"""Host diagnostic: only writers to the same output directory serialize."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from runtime.link import resource_lock


class ResourceLockTest(unittest.TestCase):
    def test_same_output_excludes_writer_and_releases_after_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            command = ['flock', '-n', str(path / '.output.lock'), 'true']
            with self.assertRaisesRegex(RuntimeError, 'diagnostic'):
                with resource_lock.output_lock(path):
                    self.assertEqual(subprocess.run(command).returncode, 1)
                    with resource_lock.output_lock(path / 'other'):
                        pass
                    raise RuntimeError('diagnostic')
            self.assertEqual(subprocess.run(command).returncode, 0)


if __name__ == '__main__':
    unittest.main()
