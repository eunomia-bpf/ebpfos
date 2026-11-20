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
            self._scoped_archive_selection(root)
            self._retired_snapshot_cleanup(root)
            self._resume_configuration(root)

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
            from tools import toolchain
            self.assertEqual(component_census.build_loader({}, root), root/'component-load')
            self.assertIn(str(toolchain.HOME/'llvm-bpf/libbpf/libbpf.a'), list(map(str, launch.call_args.args[0])))
        self.assertEqual(config, dict(libbpf=str(library)))

    def test_historical_environment_keeps_its_canonical_inputs(self):
        with patch.object(run, 'KERNEL_BUILD', None), patch.object(run, 'NATIVE_SET', None):
            env = run.environment()
        self.assertEqual(env['EBPFOS_TYPE_BTF'], str(run.CANONICAL/'vmlinux.btf'))
        self.assertEqual(env['EBPFOS_ASM_FILES_FEATURES'], str(run.CANONICAL/'feature-bits.tsv'))
        self.assertEqual(env['P_X86_TABLE'], str(run.CANONICAL/'p-source-table.tsv'))

    def _resume_configuration(self, root):
        from types import SimpleNamespace
        selected=root/'selected-kernel'
        args=SimpleNamespace(kernel_build=selected,bpf_cpu='v4',
            native_set=root/'selected-native',native_registry=None,
            native_preparation_set=root/'selected-boundary',preparation_linker_map=root/'selected-map')
        recorded=dict(kernel_build=str(root/'recorded-kernel'),bpf_cpu='v3',
            preserve_source_bodies=False,input={'linker.map':'different'})
        names=('KERNEL_BUILD','NATIVE_SET','NATIVE_REGISTRY','NATIVE_PREPARATION_SET',
            'BPF_CPU','PRESERVE_SOURCE_BODIES','PREPARATION_LINKER_MAP')
        previous={name:getattr(run,name) for name in names}
        try:
            with patch.object(run,'file_path',side_effect=AssertionError('identity preflight')):
                run.configure_image(args,recorded)
            self.assertEqual(run.KERNEL_BUILD,selected)
            self.assertEqual(run.BPF_CPU,'v4')
            self.assertEqual(run.NATIVE_SET,args.native_set)
            self.assertEqual(run.NATIVE_PREPARATION_SET,args.native_preparation_set)
            self.assertEqual(run.PREPARATION_LINKER_MAP,args.preparation_linker_map)
        finally:
            for name,value in previous.items():setattr(run,name,value)

    def _retired_snapshot_cleanup(self, root):
        from tools.eval.whole_image.rebuild_snapshot import gc
        raw = root/'queue/job/trials/one/raw'
        raw.mkdir(parents=True)
        output = raw/'worker.log'
        output.write_bytes(b'raw observation')
        build = root/'native/one/build'
        build.mkdir(parents=True)
        product = build/'native.o'
        product.write_bytes(b'one retained product')
        with patch('tools.jobs.client', side_effect=AssertionError('queue export')):
            self.assertEqual(gc(root/'queue'), [])
            self.assertEqual(gc(root/'queue', dry_run=True), [])
        self.assertEqual(output.read_bytes(), b'raw observation')
        self.assertEqual(product.read_bytes(), b'one retained product')

    def _scoped_archive_selection(self, root):
        from types import SimpleNamespace
        from tools.eval.whole_image import hub_checks, hub_sources
        original = lambda: root/'missing-legacy-archive'
        runner = SimpleNamespace(ROOT=root, TOOLS=root/'tools', HERE=root/'history',
                                 KERNEL_BUILD=root/'record-only-image', NATIVE_SET=None,
                                 libbpf_archive=original)
        selected = runner.KERNEL_BUILD/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
        selected.parent.mkdir(parents=True)
        selected.touch()  # Metadata fixture; never passed to a real compiler.
        with patch.dict('os.environ', EBPFOS_LIBBPF_ARCHIVE='') as environment:
            self.assertEqual(hub_checks.configure_scope_inputs(runner, root/'work', root/'raw'), selected)
            self.assertEqual(environment['EBPFOS_LIBBPF_ARCHIVE'], '')
        with patch.dict('os.environ', EBPFOS_LIBBPF_ARCHIVE='explicit-missing'):
            with self.assertRaises(FileNotFoundError):
                hub_checks.configure_scope_inputs(runner, root/'work', root/'raw')
        captured = SimpleNamespace(root=root/'pointer-only-source')
        def builder(build, raw, jobs):
            self.assertEqual(runner.ROOT, captured.root)
            return runner.libbpf_archive(), jobs
        runner.build_all = builder
        result = hub_sources.build_all(runner, captured, root, root/'work', root/'raw', 16,
                                       library=selected)
        self.assertEqual(result, (selected, 16))
        self.assertIs(runner.libbpf_archive, original)
        self.assertEqual(runner.ROOT, root)
        self.assertEqual(hub_sources.build_all(runner, captured, root, root/'work', root/'raw', 16),
                         (original(), 16))
        with patch.object(runner, 'build_all', side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                hub_sources.build_all(runner, captured, root, root/'work', root/'raw', 16,
                                      library=selected)
        self.assertIs(runner.libbpf_archive, original)
        self.assertEqual((runner.ROOT, runner.TOOLS, runner.HERE),
                         (root, root/'tools', root/'history'))
