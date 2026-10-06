"""Host diagnostic: Python locks interoperate with other lanes' flock commands."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import resource_lock


class ResourceLockTest(unittest.TestCase):
    def test_excludes_flock_and_releases_after_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with patch.object(resource_lock, 'LOCK_DIRECTORY', path):
                for name in ('kernel-build', 'kvm'):
                    command = ['flock', '-n', str(path / (name + '.lock')), 'true']
                    with self.assertRaisesRegex(RuntimeError, 'diagnostic'):
                        with resource_lock.shared_lock(name):
                            self.assertEqual(subprocess.run(command).returncode, 1)
                            raise RuntimeError('diagnostic')
                    self.assertEqual(subprocess.run(command).returncode, 0)


if __name__ == '__main__':
    unittest.main()
