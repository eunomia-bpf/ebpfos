"""Explicit compiler artifacts must survive a snapshot older than that tool."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run
from single_pass_benchmark import restore


class CompilerSnapshotTools(unittest.TestCase):
    def test_new_codegen_is_used_without_changing_frozen_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            snapshot = root/'snapshot'
            (snapshot/'compiler').mkdir(parents=True)
            stages = [['original', ['pass'], 'original,verify']]
            with gzip.open(snapshot/'identity.json.gz', 'wt') as stream:
                json.dump(dict(compiler={'driver': 'old-driver', 'pass.so': 'old-pass'},
                               lowering_stages=stages), stream)
            for name in ['driver', 'pass.so']:
                (snapshot/'compiler'/(name+'.gz')).write_bytes(gzip.compress(name.encode()))
            replacement = root/'new-codegen'
            replacement.write_bytes(b'actual new compiler artifact')
            for name in ['before', 'after', 'repeat']:
                (root/name).mkdir()
            self.assertEqual(restore(root/'before', snapshot, {}), stages)
            with patch('run.shutil.which', return_value='/tools/llc-18'):
                self.assertEqual(run.codegen_binary(root/'before'), Path('/tools/llc-18'))
            for name in ['after', 'repeat']:
                output = root/name
                self.assertEqual(restore(output, snapshot, {'bpf-codegen': replacement}), stages)
                self.assertEqual(run.codegen_binary(output), output/'bpf-codegen')
                self.assertEqual((output/'bpf-codegen').read_bytes(), replacement.read_bytes())
                self.assertTrue((output/'bpf-codegen').stat().st_mode & 0o111)
                for unchanged in ['driver', 'pass.so']:
                    self.assertEqual((output/unchanged).read_bytes(), (root/'before'/unchanged).read_bytes())

    def test_existing_artifact_replacement_stays_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'compiler').mkdir()
            (root/'output').mkdir()
            with gzip.open(root/'identity.json.gz', 'wt') as stream:
                json.dump(dict(compiler={'driver': 'old'}, lowering_stages=[]), stream)
            replacement = root/'replacement'
            replacement.write_bytes(b'replacement driver')
            self.assertEqual(restore(root/'output', root, {'driver': replacement}), [])
            self.assertEqual((root/'output/driver').read_bytes(), replacement.read_bytes())


if __name__ == '__main__':
    unittest.main()
