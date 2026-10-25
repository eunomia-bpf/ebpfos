"""Bounded reuse retains validated bytes and observes changed cache files."""
import gzip
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache, InvalidBlob, content
import run


class DecodedBlobs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cache = Cache(self.root/'cache', self.root/'raw')
        self.addCleanup(self.cache.close)

    def test_repeat_uses_exact_decoded_and_original_compressed_bytes(self):
        body = b'actual compiled bodies, prototypes and data' * 20
        identity = self.cache.blob(body)
        path = self.cache.path('blobs', identity, '.gz')
        original = path.read_bytes()
        self.assertEqual(self.cache.read_blob(identity), body)
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('unchanged blob read again')), \
             patch('cache.gzip.decompress', side_effect=AssertionError('unchanged blob decoded again')):
            self.assertEqual(self.cache.read_blob(identity), body)
            self.assertEqual(self.cache.read_packed_blob(identity), original)
        self.assertEqual(self.cache.counts['blob_decode_executed'], 1)
        self.assertEqual(self.cache.counts['blob_decode_reused'], 2)

    def test_replaced_compression_reads_and_checks_new_actual_payload(self):
        body = b'function body with unchanged content' * 100
        identity = self.cache.blob(body)
        self.cache.read_blob(identity)
        path = self.cache.path('blobs', identity, '.gz')
        replacement = gzip.compress(body, compresslevel=9, mtime=123)
        path.write_bytes(replacement)
        self.assertEqual(self.cache.read_packed_blob(identity), replacement)
        self.assertEqual(self.cache.read_blob(identity), body)
        self.assertEqual(self.cache.counts['blob_decode_executed'], 2)

    def test_corruption_after_reuse_retains_evidence_and_producer_can_repair(self):
        body = b'actual body'
        identity = self.cache.blob(body)
        self.cache.read_blob(identity)
        self.cache.read_blob(identity)
        path = self.cache.path('blobs', identity, '.gz')
        path.write_bytes(gzip.compress(b'wrong body', mtime=0))
        with self.assertRaises(InvalidBlob): self.cache.read_blob(identity)
        self.assertTrue((self.root/'raw/invalid-cache-outputs'/identity/'observation.json.gz').exists())
        self.assertNotIn(identity, self.cache.decoded)
        self.assertEqual(self.cache.blob(body), identity)
        self.assertEqual(self.cache.read_blob(identity), body)

    def test_missing_file_does_not_restore_from_memory(self):
        identity = self.cache.blob(b'actual body')
        self.cache.read_blob(identity)
        self.cache.path('blobs', identity, '.gz').unlink()
        with self.assertRaises(FileNotFoundError): self.cache.read_blob(identity)

    def test_lru_bound_evicts_old_bytes_and_excludes_oversized_outputs(self):
        self.cache.decoded_limit = 200
        first = self.cache.blob(b'a'*100)
        second = self.cache.blob(b'b'*100)
        self.cache.read_blob(first);self.cache.read_blob(second)
        self.assertNotIn(first, self.cache.decoded)
        self.assertIn(second, self.cache.decoded)
        self.assertLessEqual(self.cache.decoded_bytes, self.cache.decoded_limit)
        large = self.cache.blob(b'c'*300)
        self.assertEqual(self.cache.read_blob(large), b'c'*300)
        self.assertNotIn(large, self.cache.decoded)
        self.cache.close()
        self.assertFalse(self.cache.decoded)
        self.assertEqual(self.cache.decoded_bytes, 0)

    def test_compiler_output_publication_reuses_validated_compression(self):
        body = b'actual fresh object, real callee bodies and prototypes' * 100
        identity = self.cache.blob(body)
        original = self.cache.path('blobs', identity, '.gz').read_bytes()
        target = self.root/'compiled/7.o.gz'
        with patch.object(run, 'CACHE', self.cache), \
             patch('cache.gzip.compress', side_effect=AssertionError('output compressed again')):
            run.packed_compiler_output(target, body)
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(gzip.decompress(target.read_bytes()), body)

    def test_compiler_output_publication_repairs_corruption_from_real_producer_bytes(self):
        body = b'actual freshly compiled body'
        identity = self.cache.blob(body)
        self.cache.read_blob(identity)
        bad = gzip.compress(b'different compiled body', mtime=0)
        self.cache.path('blobs', identity, '.gz').write_bytes(bad)
        target = self.root/'compiled/7.o.gz'
        with patch.object(run, 'CACHE', self.cache):
            run.packed_compiler_output(target, body)
        self.assertEqual(gzip.decompress(target.read_bytes()), body)
        self.assertEqual(self.cache.read_blob(identity), body)
        evidence = self.root/'raw/invalid-cache-outputs'/identity
        self.assertEqual(gzip.decompress((evidence/'bytes.gz').read_bytes()), bad)


if __name__ == '__main__':
    unittest.main()
