"""Live cache retention, LRU eviction and reference misses use real files."""
import gzip
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from contextlib import contextmanager
from unittest.mock import patch
from zipfile import ZipFile

from cache import Cache, RecordActivity, collect, key


class Collection(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); self.store = self.root/'cache'
        writer = Cache(self.store, self.root/'writer')
        self.identities = [writer.blob(os.urandom(4096)) for _ in range(4)]
        self.paths = [writer.path('blobs', value, '.gz') for value in self.identities]
        writer.close(True)
        for n, path in enumerate(self.paths): os.utime(path, (100+n, 100+n))

    def test_symlinks_in_both_trees_survive_lru_collection(self):
        for tree, path in zip(['results', '.build'], self.paths[:2]):
            folder = self.root/tree; folder.mkdir()
            (folder/'input.gz').symlink_to(path)
        result = collect(self.store, trees=[self.root/'results', self.root/'.build'], max_bytes=26000)
        self.assertTrue(result['bounded'])
        self.assertEqual(result['symlink_count'], 2)
        self.assertTrue(self.paths[0].exists() and self.paths[1].exists())
        self.assertFalse(self.paths[2].exists())
        self.assertTrue(self.paths[3].exists())

    def test_active_reads_survive_while_older_inactive_blobs_are_removed(self):
        reader = Cache(self.store, self.root/'reader'); self.addCleanup(reader.close)
        reader.read_blob(self.identities[0])
        result = collect(self.store, max_bytes=17000)
        self.assertTrue(result['bounded'])
        self.assertTrue(self.paths[0].exists())
        self.assertFalse(self.paths[1].exists())

    def test_closed_pin_journal_is_collectable(self):
        result = collect(self.store, max_bytes=9000)
        self.assertTrue(result['bounded'])
        self.assertEqual(sum(p.exists() for p in self.paths), 1)
        self.assertTrue(self.paths[-1].exists())

    def test_last_actual_read_orders_inactive_blobs(self):
        reader = Cache(self.store, self.root/'reader')
        reader.read_blob(self.identities[0]); reader.close(True)
        collect(self.store, max_bytes=9000)
        self.assertTrue(self.paths[0].exists())
        self.assertFalse(self.paths[-1].exists())

    def test_removed_outputs_and_units_are_normal_record_misses(self):
        writer = Cache(self.store, self.root/'records')
        writer.put(key('outputs'), dict(outputs={'object':self.identities[0]}))
        writer.put(key('units'), dict(units={'0':self.identities[1]}))
        writer.close(True)
        collect(self.store, max_bytes=15000)
        reader = Cache(self.store, self.root/'reader'); self.addCleanup(reader.close)
        self.assertIsNone(reader.read(key('outputs')))
        self.assertIsNone(reader.read_packed_record(key('units')))

    def test_collected_output_reexecutes_its_producer(self):
        recipe = dict(kind='measured-producer'); writer = Cache(self.store, self.root/'records')
        writer.put(key(recipe), dict(rc=0, outputs={'object':self.identities[0]}),
                   {'log.gz':gzip.compress(b'{}\nold producer\n')})
        writer.close(True); collect(self.store, max_bytes=8000)
        reader = Cache(self.store, self.root/'reader'); self.addCleanup(reader.close)
        output = self.root/'output'; output.write_bytes(b'stale expanded output')
        calls = []
        def invoke(argv, log, env, timeout, data):
            calls.append(argv); output.write_bytes(b'new measured output')
            log.write_bytes(gzip.compress(b'{}\nnew producer\n'))
            return 0, 'new producer'
        result = reader.command(recipe, ['producer'], self.root/'log.gz', {'object':output}, invoke)
        self.assertEqual(result, (0, 'new producer'))
        self.assertEqual(calls, [['producer']])
        self.assertEqual(output.read_bytes(), b'new measured output')

    def test_claim_before_concurrent_read_protects_the_file(self):
        reader = Cache(self.store, self.root/'reader'); self.addCleanup(reader.close)
        claimed = threading.Event(); proceed = threading.Event(); original = reader.pin
        def pause(identities, guarded=False):
            original(identities, guarded=guarded); claimed.set(); proceed.wait(10)
        reader.pin = pause
        outcome = []
        thread = threading.Thread(target=lambda: outcome.append(reader.read_blob(self.identities[0])))
        thread.start(); self.assertTrue(claimed.wait(10))
        try: collect(self.store, max_bytes=17000)
        finally: proceed.set(); thread.join(10)
        self.assertEqual(len(outcome), 1)
        self.assertEqual(gzip.decompress(self.paths[0].read_bytes()), outcome[0])

    def test_legacy_record_activity_retains_new_and_read_references(self):
        writer = Cache(self.store, self.root/'records')
        writer.put(key('old'), dict(outputs={'object':self.identities[0]})); writer.close(True)
        protected = set(); activity = RecordActivity(self.store, protected)
        try:
            with ZipFile(writer.path('records', key('old'), '.zip')) as z: z.read('record.json')
            activity.refresh()
            self.assertIn(self.identities[0], protected)
            # Simulate the already-running legacy publisher, without a journal.
            def legacy_write(path):
                with ZipFile(path, 'w') as archive:
                    archive.writestr('record.json', json.dumps(dict(units={'0':self.identities[1]})))
            writer.atomic(writer.path('records', key('new'), '.zip'), legacy_write)
            activity.refresh()
            self.assertIn(self.identities[1], protected)
        finally: activity.close()

    def test_protected_inputs_over_cap_are_reported_without_deletion(self):
        reader = Cache(self.store, self.root/'reader'); self.addCleanup(reader.close)
        for identity in self.identities: reader.read_blob(identity)
        result = collect(self.store, max_bytes=1)
        self.assertFalse(result['bounded'])
        self.assertEqual(result['removed_blobs'], 0)

    def test_claim_after_inventory_before_deletion_survives_collection(self):
        from cache import gc_guard
        reader = Cache(self.store, self.root/'late-reader')
        self.addCleanup(reader.close)
        claimed = []

        @contextmanager
        def claim_before_writer_lock(root, exclusive=False):
            if exclusive and not claimed:
                claimed.append(reader.read_blob(self.identities[2]))
            with gc_guard(root, exclusive):
                yield

        with patch('cache.gc_guard', claim_before_writer_lock):
            result = collect(self.store, max_bytes=17000)
        self.assertTrue(result['bounded'])
        self.assertFalse(self.paths[0].exists())
        self.assertTrue(self.paths[2].exists())
        self.assertEqual(gzip.decompress(self.paths[2].read_bytes()), claimed[0])


if __name__ == '__main__': unittest.main()
