#!/usr/bin/env python3
"""Check isolation from the shared metadata-tool selection seen by M2."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from build_native_cohort import native_metadata_environment
from prepare_native_runtime import snapshot_native


class NativeMetadataTests(unittest.TestCase):
    def test_runtime_inputs_survive_reuse_of_the_source_build(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            native = work / 'shared-build'
            for name in ('arch/x86/boot/bzImage', 'vmlinux', 'System.map'):
                source = native / name
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_bytes(('original ' + name).encode())
            with patch('resource_lock.LOCK_DIRECTORY', work / 'locks'):
                retained = snapshot_native(native, work / 'round-metadata')
            for name in ('arch/x86/boot/bzImage', 'vmlinux', 'System.map'):
                (native / name).write_bytes(b'next kernel variant')
                self.assertEqual((retained / name).read_bytes(),
                                 ('original ' + name).encode())

    def test_published_flat_image_is_snapshotted_in_runtime_layout(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            native = work / 'published'
            native.mkdir()
            for name in ('image.bzImage', 'vmlinux', 'System.map'):
                (native / name).write_bytes(name.encode())
            with patch('resource_lock.LOCK_DIRECTORY', work / 'locks'):
                retained = snapshot_native(native, work / 'round-metadata')
            self.assertEqual((retained / 'arch/x86/boot/bzImage').read_bytes(),
                             b'image.bzImage')
            for name in ('vmlinux', 'System.map'):
                self.assertEqual((retained / name).read_bytes(), name.encode())

    def test_frozen_recipe_overrides_shared_tools(self):
        cfg = {'native_var_plugin': '/round/native_var_debug.so',
               'native_pahole': '/round/pahole'}
        with patch.dict(os.environ, {'EBPFOS_NATIVE_VAR_DEBUG_PLUGIN': '/shared/plugin.so',
                                    'PAHOLE_BINARY': '/shared/pahole'}):
            env = native_metadata_environment(cfg)
            self.assertEqual(env['EBPFOS_NATIVE_VAR_DEBUG_PLUGIN'], cfg['native_var_plugin'])
            self.assertEqual(env['PAHOLE_BINARY'], cfg['native_pahole'])
            self.assertEqual(os.environ['PAHOLE_BINARY'], '/shared/pahole')


if __name__ == '__main__':
    unittest.main()
