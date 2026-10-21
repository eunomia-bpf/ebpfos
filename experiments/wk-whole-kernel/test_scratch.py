"""Regression controls for workspace exhaustion by generated compiler work."""
from pathlib import Path
import tempfile
import unittest

from scratch import unit_directory


class UnitScratchTests(unittest.TestCase):
    def test_relocated_cache_keeps_unit_writes_on_its_backing(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            build = root / 'build'; build.mkdir()
            cache = root / 'cache'; cache.mkdir()
            backing = root / 'backing'; (backing / 'blobs').mkdir(parents=True)
            (cache / 'blobs').symlink_to(backing / 'blobs')
            work = unit_directory(build, cache)
            (work / 'derived.bc').write_bytes(b'derived input')
            self.assertTrue(work.is_symlink())
            self.assertEqual((backing / 'unit-work/build/derived.bc').read_bytes(), b'derived input')
            self.assertEqual(unit_directory(build, cache), work)

    def test_existing_work_is_preserved(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); build = root / 'build'; build.mkdir()
            work = build / 'source-units'; work.mkdir()
            (work / 'active.bc').write_bytes(b'existing work')
            self.assertEqual(unit_directory(build), work)
            self.assertEqual((work / 'active.bc').read_bytes(), b'existing work')

    def test_missing_backing_rebuilds_workspace_work(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); build = root / 'build'; build.mkdir()
            work = build / 'source-units'; work.symlink_to(root / 'lost')
            cache = root / 'cache'; cache.mkdir()
            (cache / 'blobs').symlink_to(root / 'lost-blobs')
            self.assertEqual(unit_directory(build, cache), work)
            self.assertTrue(work.is_dir())
            self.assertFalse(work.is_symlink())


if __name__ == '__main__':
    unittest.main()
