"""Validated cached stages need disk input only when their successor executes."""
import gzip
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from runtime.link.pipeline import PipelineBug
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
             patch.object(run, 'stages', return_value=self.stages), \
             patch.object(run, 'environment', return_value={}), \
             patch.object(run, 'invoke', self.invoke):
            result = run.lower(self.build, self.source, work, work/'logs')
        self.assertFalse(self.cache.deferred)
        return work, result




    def test_failed_stage_leaves_no_pending_outputs(self):
        self.lower('cold')
        (self.build/'late.so').write_bytes(b'changed plugin')
        def refuse(argv, log, env, timeout, input_bytes):
            self.assertEqual(Path(argv[-3]).read_bytes(), self.source.read_bytes()+b' compiled')
            run.packed(log, b'{"rc": 1}\nactual refusal')
            return 1, 'actual refusal'
        work = self.root/'failed'; work.mkdir()
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'stages', return_value=self.stages), \
             patch.object(run, 'environment', return_value={}), patch.object(run, 'invoke', refuse):
            with self.assertRaises(PipelineBug):
                run.lower(self.build, self.source, work, work/'logs')
        self.assertFalse(self.cache.deferred)
        self.assertFalse((work/'types.bc').exists())
