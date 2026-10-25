"""A lost input must not leave a directory for every queued function."""
from pathlib import Path
import shutil
import tempfile
from threading import Barrier, Lock
import unittest

from tools.eval.whole_image.work_pool import results


class WorkPoolTest(unittest.TestCase):
    def test_parallel_file_work_yields_every_result_and_cleans_intermediates(self):
        with tempfile.TemporaryDirectory() as directory:
            root, barrier = Path(directory), Barrier(4)
            def worker(index):
                folder = root / str(index)
                folder.mkdir()
                (folder / 'unit').write_text(str(index))
                barrier.wait(timeout=5)
                return int((folder / 'unit').read_text())
            observed = list(results(range(12), worker,
                lambda index: shutil.rmtree(root / str(index), ignore_errors=True), 4))
            self.assertEqual(sorted(observed), list(range(12)))
            self.assertEqual(list(root.iterdir()), [])

    def test_missing_input_cleans_workers_and_does_not_drain_the_queue(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            started, guard = [], Lock()
            def worker(index):
                (root / str(index)).mkdir()
                (root / str(index) / 'expanded.bc').write_bytes(b'regenerable intermediate')
                with guard:
                    started.append(index)
                return (root / 'lost-input').read_bytes()
            with self.assertRaises(FileNotFoundError):
                list(results(range(1000), worker,
                    lambda index: shutil.rmtree(root / str(index), ignore_errors=True), 2))
            self.assertLessEqual(len(started), 2)
            self.assertEqual(list(root.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
