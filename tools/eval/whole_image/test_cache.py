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
                             P_X86_TABLE='foreign-table')
            with patch.object(run, 'KERNEL_BUILD', build), patch.object(run, 'NATIVE_SET', None), \
                 patch.dict(run.os.environ, inherited):
                env = run.environment()
            self.assertEqual(env['EBPFOS_TYPE_BTF'], str(build/'vmlinux'))
            self.assertEqual(env['EBPFOS_ASM_FILES_FEATURES'], str(native.parent/'feature-bits.tsv'))
            self.assertFalse('P_X86_TABLE' in env)
            self._component_loader_selection(root)

    def _component_loader_selection(self, root):
        import json
        from tools.eval.whole_image import component_census
        library = root/'selected image libbpf.a'
        config = dict(libbpf=str(library))
        # The loader and its saved command use the same explicit recipe.
        # Intercept Clang: this is an input-handoff control, not a build.
        with patch.dict('os.environ', EBPFOS_LIBBPF_ARCHIVE='foreign-archive'), \
             patch.object(component_census.subprocess, 'run') as launch:
            self.assertEqual(component_census.build_loader(config, root), root/'component-load')
            command = launch.call_args.args[0]
            self.assertIn(str(library), command)
            self.assertNotIn('foreign-archive', command)
            self.assertEqual(json.loads((root/'loader-build.json').read_text()),
                             [str(argument) for argument in command])
            launch.reset_mock()
            with self.assertRaisesRegex(ValueError, '--component-config libbpf'):
                component_census.build_loader({}, root)
            launch.assert_not_called()
        self.assertEqual(config, dict(libbpf=str(library)))

    def test_historical_environment_keeps_its_canonical_inputs(self):
        with patch.object(run, 'KERNEL_BUILD', None), patch.object(run, 'NATIVE_SET', None):
            env = run.environment()
        self.assertEqual(env['EBPFOS_TYPE_BTF'], str(run.CANONICAL/'vmlinux.btf'))
        self.assertEqual(env['EBPFOS_ASM_FILES_FEATURES'], str(run.CANONICAL/'feature-bits.tsv'))
        self.assertEqual(env['P_X86_TABLE'], str(run.CANONICAL/'p-source-table.tsv'))
