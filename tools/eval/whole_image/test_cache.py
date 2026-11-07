"""Compiler environments use the selected image inputs."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import run

class ImageInputs(unittest.TestCase):
    def test_fresh_image_environment_uses_its_resolved_feature_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            native = root/'capture/native.vmlinux'
            native.parent.mkdir()
            native.touch()
            features = native.parent/'feature-bits.tsv'
            features.write_text('7 1\n')
            build = root/'native-image'
            build.mkdir()
            (build/'vmlinux').symlink_to(native)
            inherited = dict(EBPFOS_TYPE_BTF='foreign-btf',
                             EBPFOS_ASM_FILES_FEATURES='foreign-features',
                             EBPFOS_STATIC_CALL_BTF='foreign-static-call',
                             P_X86_TABLE='foreign-table')
            with patch.object(run, 'KERNEL_BUILD', build), patch.object(run, 'NATIVE_SET', None), \
                 patch.dict(run.os.environ, inherited):
                env = run.environment()
            self.assertEqual(env['EBPFOS_TYPE_BTF'], str(build/'vmlinux'))
            self.assertEqual(env['EBPFOS_ASM_FILES_FEATURES'], str(native.parent/'feature-bits.tsv'))
            self.assertFalse('EBPFOS_STATIC_CALL_BTF' in env)
            self.assertFalse('P_X86_TABLE' in env)
    def test_historical_environment_keeps_its_canonical_inputs(self):
        with patch.object(run, 'KERNEL_BUILD', None), patch.object(run, 'NATIVE_SET', None):
            env = run.environment()
        self.assertEqual(env['EBPFOS_TYPE_BTF'], str(run.CANONICAL/'vmlinux.btf'))
        self.assertEqual(env['EBPFOS_STATIC_CALL_BTF'], str(run.CANONICAL/'vmlinux.btf'))
        self.assertEqual(env['EBPFOS_ASM_FILES_FEATURES'], str(run.CANONICAL/'feature-bits.tsv'))
        self.assertEqual(env['P_X86_TABLE'], str(run.CANONICAL/'p-source-table.tsv'))
