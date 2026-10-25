"""Validated cached stages need disk input only when their successor executes."""
import gzip
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache, content
import run


class DeferredStages(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cache = Cache(self.root/'cache', self.root/'raw')
        self.addCleanup(self.cache.close)
        self.cache.context = {'canonical': 'fixed'}
        self.build = self.root/'build'; self.build.mkdir()
        self.source = self.root/'source.bc'; self.source.write_bytes(b'actual root and callee')
        self.stages = [('optimize', ['early'], 'early,verify'),
                       ('types', ['late'], 'typed,verify'),
                       ('requirements', ['late'], 'check,verify')]
        for name in ['early.so', 'late.so']: (self.build/name).write_bytes(name.encode())
        self.calls = []

    def invoke(self, argv, log, env, timeout, input_bytes):
        source, output = Path(argv[-3]), Path(argv[-1])
        body = source.read_bytes()
        self.calls.append((argv[0], body))
        output.write_bytes(body+b' compiled')
        output.chmod(0o640)
        run.packed(log, b'{"rc": 0}\nactual compiler diagnostics')
        return 0, 'actual compiler diagnostics'

    def lower(self, name):
        work = self.root/name; work.mkdir()
        with patch.object(run, 'CACHE', self.cache), \
             patch.object(run, 'FROZEN_STAGES', self.stages), \
             patch.object(run, 'environment', return_value={}), \
             patch.object(run, 'invoke', self.invoke):
            result = run.lower(self.build, self.source, work, work/'logs')
        self.assertFalse(self.cache.deferred)
        return work, result

    def test_warm_chain_writes_only_required_typed_and_final_units_and_object(self):
        cold, result = self.lower('cold')
        self.assertEqual(len(self.calls), 4)
        expected = {p.name: p.read_bytes() for p in (cold/'logs').glob('*.gz')}
        self.calls.clear()
        writes = []; original = Path.write_bytes
        def record(path, body):
            writes.append(path)
            return original(path, body)
        with patch.object(Path, 'write_bytes', record):
            warm, result = self.lower('warm')
        self.assertEqual(self.calls, [])
        self.assertEqual(result[0], 'compiled')
        self.assertEqual(sorted(p.name for p in writes if p.parent == warm), ['program.o', 'requirements.bc', 'types.bc'])
        for name in ['types.bc', 'requirements.bc', 'program.o']:
            self.assertEqual((warm/name).read_bytes(), (cold/name).read_bytes())
            self.assertEqual((warm/name).stat().st_mode & 0o777, 0o640)
        self.assertEqual({p.name: p.read_bytes() for p in (warm/'logs').glob('*.gz')}, expected)

    def test_changed_late_plugin_materializes_actual_upstream_input(self):
        cold, _ = self.lower('cold')
        (self.build/'late.so').write_bytes(b'changed actual plugin')
        self.calls.clear()
        warm, _ = self.lower('changed')
        self.assertEqual([body for _, body in self.calls],
                         [(cold/'optimize.bc').read_bytes(), (cold/'types.bc').read_bytes()])
        self.assertEqual((warm/'program.o').read_bytes(), (cold/'program.o').read_bytes())
        self.assertTrue((warm/'optimize.bc').exists())

    def test_damaged_blob_runs_producer_and_retains_failure_evidence(self):
        cold, _ = self.lower('cold')
        identity = content((cold/'optimize.bc').read_bytes())
        self.cache.path('blobs', identity, '.gz').write_bytes(b'broken gzip')
        self.calls.clear()
        warm, _ = self.lower('recomputed')
        self.assertEqual(self.calls, [('opt-18', self.source.read_bytes())])
        self.assertEqual((warm/'program.o').read_bytes(), (cold/'program.o').read_bytes())
        observation = self.root/'raw/invalid-cache-outputs'/identity/'observation.json.gz'
        self.assertTrue(observation.exists())

    def test_failed_stage_leaves_no_pending_outputs(self):
        self.lower('cold')
        (self.build/'late.so').write_bytes(b'changed plugin')
        def refuse(argv, log, env, timeout, input_bytes):
            self.assertEqual(Path(argv[-3]).read_bytes(), self.source.read_bytes()+b' compiled')
            run.packed(log, b'{"rc": 1}\nactual refusal')
            return 1, 'actual refusal'
        work = self.root/'failed'; work.mkdir()
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'FROZEN_STAGES', self.stages), \
             patch.object(run, 'environment', return_value={}), patch.object(run, 'invoke', refuse):
            self.assertEqual(run.lower(self.build, self.source, work, work/'logs'),
                             ('types', 'actual refusal', None))
        self.assertFalse(self.cache.deferred)
        self.assertFalse((work/'types.bc').exists())

    def test_changed_materialized_input_is_hashed_as_actual_file(self):
        path = self.root/'virtual.bc'
        self.cache.defer(path, content(b'cached'), b'cached')
        self.assertEqual(self.cache.file(path), content(b'cached'))
        path.write_bytes(b'changed actual input')
        self.assertEqual(self.cache.file(path), content(b'changed actual input'))
        self.cache.materialize(path)
        self.assertEqual(path.read_bytes(), b'changed actual input')
        self.assertFalse(self.cache.deferred)


if __name__ == '__main__':
    unittest.main()
