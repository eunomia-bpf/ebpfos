"""Controls for the observed unbounded and lost node cache backing."""
import gzip
import os
from pathlib import Path
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tools/eval/whole_image'))
from cache import Cache, collect
from cache_budget import Budget, CacheCapacityError, MAX_BYTES


class CapacityTest(unittest.TestCase):
    def test_full_optional_cache_preserves_real_outputs_and_raw_bytes(self):
        import tools.eval.whole_image.run as runner
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            writer = Cache(root/'cache', root/'run')
            writer.budget.limit = 4096
            output = os.urandom(8192)
            calls = []
            def invoke(argv, log, env, timeout, data):
                calls.append(argv)
                (root/'output').write_bytes(output)
                log.write_bytes(gzip.compress(b'{}\nexecuted\n'))
                return 0, 'executed'
            try:
                for _ in range(2):
                    rc, _ = writer.command(dict(kind='lower'), ['compiler'], root/'log.gz',
                                           {'unit':root/'output'}, invoke)
                    self.assertEqual(rc, 0)
                self.assertEqual(len(calls), 2)
                self.assertEqual((root/'output').read_bytes(), output)
                self.assertTrue(writer.writes_disabled)
                old = root/'old-output.gz'
                old.write_bytes(gzip.compress(b'original cached bytes'))
                raw = root/'run/object.o.gz'
                raw.parent.mkdir(exist_ok=True)
                raw.symlink_to(old)
                with patch.object(runner, 'CACHE', writer):
                    runner.packed_compiler_output(raw, output, share=True)
                self.assertFalse(raw.is_symlink())
                self.assertEqual(gzip.decompress(raw.read_bytes()), output)
                self.assertEqual(gzip.decompress(old.read_bytes()), b'original cached bytes')
            finally:
                writer.close()

    def test_small_symlinked_cache_does_not_scan_old_result_trees(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);actual=root/'actual';actual.mkdir();link=root/'cache';link.symlink_to(actual,target_is_directory=True)
            writer=Cache(link,root/'run')
            try:
                writer.blob(b'retained input')
                with patch('cache.collect')as collector:
                    result=writer.prune()
                collector.assert_not_called();self.assertTrue(result['bounded'])
                self.assertGreater(result['after_allocated_bytes'],0)
                with patch('cache.collect',return_value={'collected':True})as collector:
                    self.assertEqual(writer.prune(1),{'collected':True})
                    collector.assert_called_once()
            finally:writer.close()

    def test_concurrent_publishers_cannot_both_spend_the_remaining_capacity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            budget = Budget(root, 10)
            def publish(index):
                temporary = root / (str(index) + '.tmp')
                temporary.write_bytes(b'12345678')
                try:
                    budget.install(temporary, root / str(index))
                    return True
                except CacheCapacityError:
                    return False
                finally:
                    temporary.unlink(missing_ok=True)
            with ThreadPoolExecutor(max_workers=2) as workers:
                self.assertEqual(sum(workers.map(publish, range(2))), 1)
            self.assertLessEqual(budget.measure(), 10)

    def test_collection_releases_capacity_without_invalidating_existing_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            budget = Budget(root, 10)
            for name in ['old', 'new']:
                temporary = root / (name + '.tmp')
                temporary.write_bytes(b'12345678')
                budget.install(temporary, root / name)
                if name == 'old':
                    (root / name).unlink()  # The collector removed an inactive entry.
            self.assertEqual((root / 'new').read_bytes(), b'12345678')
            self.assertEqual(Budget(root, 100 * (1 << 30)).limit, MAX_BYTES)

    def test_lost_external_backing_is_recreated_locally(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache_root = root / 'cache'
            cache_root.mkdir()
            outside = root / 'lost-node-disk/blobs'
            (cache_root / 'blobs').symlink_to(outside)
            writer = Cache(cache_root, root / 'run')
            try:
                writer.blob(b'rebuilt output')
                self.assertFalse(outside.exists())
                self.assertFalse((cache_root / 'blobs').is_symlink())
            finally:
                writer.close()

    def test_terminal_policy_executes_real_commands_and_keeps_their_outputs(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, EBPFOS_WK_CACHE_POLICY='terminal'):
            root = Path(directory)
            writer = Cache(root / 'cache', root / 'run')
            calls = []
            def invoke(argv, log, env, timeout, data):
                calls.append(argv)
                (root / 'output').write_bytes(str(len(calls)).encode())
                log.write_bytes(gzip.compress(b'{}\nexecuted\n'))
                return 0, 'executed'
            try:
                for _ in range(2):
                    writer.command(dict(kind='lower'), ['compiler'], root / 'log.gz',
                                   {'unit': root / 'output'}, invoke)
                self.assertEqual(len(calls), 2)
                self.assertEqual((root / 'output').read_bytes(), b'2')
            finally:
                writer.close()
