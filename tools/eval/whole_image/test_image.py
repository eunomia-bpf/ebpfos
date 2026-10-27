#!/usr/bin/env python3
"""Matched descriptor BTF/image selection, with optional real WK KVM load."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import shlex
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import report
import run


from tools.eval.cli import command as evaluation_command

class ImageSelection(unittest.TestCase):
    def test_canonical_native_ir_is_borrowed_without_a_raw_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);canonical=root/'canonical';image=canonical/'image'
            source=image/'kernel/ebpfos/native_inline.o'
            source.parent.mkdir(parents=True);source.write_bytes(b'canonical fixture')
            build=root/'build';raw=root/'raw';raw.mkdir()
            run.NATIVE_SET=Path('native.def');run.KERNEL_BUILD=image
            with patch.object(run,'CANONICAL',canonical/'base'):
                frozen=run.native_inline_ir(build)
                self.assertTrue(frozen.is_symlink())
                self.assertEqual(frozen.resolve(),source)
                self.assertEqual(run.digest(frozen),run.digest(source))
                run.capture_native_inline(raw,frozen)
                self.assertFalse((raw/'native-inline.bc.gz').exists())
            # Scratch and raw contain only the link, not another regular copy.
            self.assertFalse(any(p.is_file() and not p.is_symlink() for p in build.rglob('*')))

    def test_noncanonical_native_ir_keeps_its_compressed_retirement_input(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'derived.bc';source.write_bytes(b'derived fixture')
            raw=root/'raw';raw.mkdir()
            with patch.object(run,'CANONICAL',root/'canonical/base'):
                run.capture_native_inline(raw,source)
            source.unlink()
            self.assertEqual(gzip.decompress((raw/'native-inline.bc.gz').read_bytes()),b'derived fixture')

    def tearDown(self):
        run.KERNEL_BUILD = None
        run.BPF_CPU = None
        run.NATIVE_SET = None

    def test_codegen_isa_tracks_new_l1_and_frozen_identity(self):
        run.configure_image(SimpleNamespace(kernel_build=None))
        self.assertIn("-mcpu=v3",run.codegen_flags())
        run.configure_image(SimpleNamespace(kernel_build=Path("/image")))
        self.assertIn("-mcpu=v4",run.codegen_flags())
        with patch.object(run,"BPF_CPU","v3"):
            self.assertIn("-mcpu=v3",run.codegen_flags())
        with patch.object(run,"digest",return_value="same"):
            old=dict(input={"vmlinux.btf":"same","image.bzImage":"same"})
            run.configure_image(SimpleNamespace(kernel_build=Path("/image")),old)
            self.assertIn("-mcpu=v3",run.codegen_flags())
            with self.assertRaisesRegex(RuntimeError,"recorded BPF CPU"):
                run.configure_image(SimpleNamespace(kernel_build=Path("/image"),bpf_cpu="v4"),old)
            old["bpf_cpu"]="v4"
            run.configure_image(SimpleNamespace(kernel_build=Path("/image")),old)
            self.assertIn("-mcpu=v4",run.codegen_flags())

    def test_stock_preparation_drops_inherited_inline_template(self):
        with patch.dict(os.environ, {'EBPFOS_NATIVE_SET':'foreign.def',
                                     'EBPFOS_NATIVE_INLINE_IR':'foreign.bc'}):
            self.assertNotIn('EBPFOS_NATIVE_SET', run.environment())
            self.assertNotIn('EBPFOS_NATIVE_INLINE_IR', run.environment())

    def test_native_preparation_uses_frozen_inline_input_in_environment_and_cache(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            run.KERNEL_BUILD = root/'image'
            run.NATIVE_SET = root/'native.def'
            build = root/'build'
            emitted = run.KERNEL_BUILD/'kernel/ebpfos/native_inline.o'
            frozen = build/'inputs/native-inline.bc'
            emitted.parent.mkdir(parents=True)
            frozen.parent.mkdir(parents=True)
            emitted.write_bytes(b'newly rebuilt template')
            frozen.write_bytes(b'original frozen template')
            captured = []
            def command(*args, **kwargs):
                captured.append((args, kwargs))
                return 0, ''
            with patch.object(run, 'cached_command', side_effect=command):
                self.assertEqual(run.prepare_native_set(build, root/'raw', root/'source.bc'),
                                 build/'native.bc')
            args, kwargs = captured[0]
            _, _, _, inputs, _, environment = args
            self.assertEqual(inputs['native-inline'], frozen)
            self.assertEqual(environment['EBPFOS_NATIVE_INLINE_IR'], str(frozen))
            self.assertEqual(frozen.read_bytes(), b'original frozen template')

    def test_resume_refuses_changed_original_inline_body(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            image = root/'image'
            emitted = image/'kernel/ebpfos/native_inline.o'
            emitted.parent.mkdir(parents=True)
            emitted.write_bytes(b'changed')
            native = root/'native.def'
            native.write_bytes(b'list')
            identity = dict(input={'vmlinux.btf':'same', 'image.bzImage':'same',
                                   'native-set.def':'same', 'native-inline.bc':'before'})
            with patch.object(run, 'digest', return_value='same'):
                with self.assertRaisesRegex(RuntimeError, 'original inline bodies'):
                    run.configure_image(SimpleNamespace(kernel_build=image, native_set=native), identity)

    def test_native_inline_capture_survives_borrowed_target_retirement(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            run.KERNEL_BUILD = root/'image'
            run.NATIVE_SET = root/'native.def'
            emitted = run.KERNEL_BUILD/'kernel/ebpfos/native_inline.o'
            emitted.parent.mkdir(parents=True)
            borrowed = root/'other-lane.o'
            borrowed.write_bytes(b'actual derived inline body')
            emitted.symlink_to(borrowed)
            build = root/'build'
            frozen = run.native_inline_ir(build)
            self.assertEqual(frozen, build/'inputs/native-inline.bc')
            self.assertFalse(frozen.is_symlink())
            borrowed.unlink()
            captured = []
            with patch.object(run, 'cached_command', side_effect=lambda *a, **k:
                              (captured.append(a) or (0, ''))):
                run.prepare_native_set(build, root/'raw', root/'source.bc')
            self.assertEqual(captured[0][3]['native-inline'], frozen)
            self.assertEqual(captured[0][5]['EBPFOS_NATIVE_INLINE_IR'], str(frozen))
            self.assertEqual(frozen.read_bytes(), b'actual derived inline body')
            # A later image rebuild cannot silently change this run's input.
            borrowed.write_bytes(b'different next image body')
            self.assertEqual(run.native_inline_ir(build).read_bytes(),
                             b'actual derived inline body')

    def test_fresh_round_follows_default_pin(self):
        run.configure_image(SimpleNamespace(kernel_build=None))
        self.assertEqual(run.image_btf(), run.CANONICAL/'vmlinux.btf')
        self.assertEqual(run.image_binary(), run.CANONICAL/'image.bzImage')
        self.assertEqual(run.environment()['EBPFOS_TYPE_BTF'], str(run.image_btf()))
        self.assertEqual(run.environment()['EBPFOS_STATIC_CALL_BTF'], str(run.CANONICAL/'vmlinux.btf'))

    def test_explicit_build_selects_both_inputs(self):
        run.configure_image(SimpleNamespace(kernel_build=Path('/tmp/image-test')))
        self.assertEqual(run.image_btf(), Path('/tmp/image-test/vmlinux'))
        self.assertEqual(run.image_binary(), Path('/tmp/image-test/arch/x86/boot/bzImage'))

    def test_legacy_resume_keeps_original_image(self):
        identity = dict(input={'vmlinux.btf':'same','image.bzImage':'same'})
        with patch.object(run, 'digest', return_value='same'):
            run.configure_image(SimpleNamespace(kernel_build=None), identity)
        self.assertIsNone(run.KERNEL_BUILD)
        self.assertEqual(run.image_binary(), run.CANONICAL/'image.bzImage')

    def test_resume_restores_recorded_build(self):
        identity = dict(kernel_build='/tmp/recorded-image', input={'vmlinux.btf':'same','image.bzImage':'same'})
        with patch.object(run, 'digest', return_value='same'):
            run.configure_image(SimpleNamespace(kernel_build=None), identity)
        self.assertEqual(run.KERNEL_BUILD, Path('/tmp/recorded-image'))

    def test_replay_cannot_rebind_numeric_ids_to_a_different_image(self):
        identity = dict(input={'vmlinux.btf':'before','image.bzImage':'before'})
        with patch.object(run, 'digest', return_value='after'):
            with self.assertRaisesRegex(RuntimeError, 'recompile'):
                run.configure_image(SimpleNamespace(kernel_build=Path('/tmp/new-image')), identity)

    def test_report_names_actual_target(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            with gzip.open(directory/'identity.json.gz', 'wt') as stream:
                json.dump(dict(kernel_build='/tmp/new-image', input={'image.bzImage':'abcdef1234567890'}), stream)
            label = report.verifier_image_label(directory)
            self.assertIn('abcdef123456', label)
            self.assertNotIn('2d3e88d9f', label)
            self.assertIn('Linux L1 verifier', label)
            self.assertNotIn('stock verifier', label)

    def test_canonical_rerun_keeps_default_stock_image(self):
        argv = shlex.split(report.rerun_command(dict(kernel_build=None)))
        self.assertEqual(argv, [*evaluation_command('tools/eval/whole_image/run.py'), '--watch'])

    def test_subsequent_l1_rerun_keeps_actual_image(self):
        build = '/workspaces/repository/.build/owned image'
        argv = shlex.split(report.rerun_command(dict(kernel_build=build)))
        self.assertEqual(argv[argv.index('--kernel-build') + 1], build)
        self.assertNotIn('--compare-stock', argv)

    def test_paired_arm_rerun_adopts_current_compiler_on_same_image(self):
        identity = dict(kernel_build='/tmp/l1', stock_baseline='/tmp/stock', compiler_snapshot='/tmp/stock')
        argv = shlex.split(report.rerun_command(identity))
        self.assertIn('--watch', argv)
        self.assertIn('/tmp/l1', argv)
        self.assertNotIn('--compare-stock', argv)
        self.assertNotIn('--resume-verification', argv)


def kvm(args):
    build, out = args.build.resolve(), args.out.resolve()
    build.mkdir(parents=True, exist_ok=True)
    (out/'load-objects').mkdir(parents=True, exist_ok=True)
    (out/'kvm').mkdir(exist_ok=True)
    shutil.copyfile(args.loader, build/'loader')
    run.packed(out/'load-objects/0.o.gz', args.kvm_object.read_bytes())
    run.configure_image(args)
    row = run.guest(build, out, [0], 0, 4)[0]
    identity = dict(image=str(run.image_binary()), btf=str(run.image_btf()),
                    image_sha256=run.digest(run.image_binary()), btf_sha256=run.digest(run.image_btf()))
    run.packed(out/'verdict.json.gz', json.dumps(dict(identity=identity, result=row)).encode())
    if row['rc']:
        raise RuntimeError('matching-image WK load rejected: '+row['libbpf_log'])
    print(json.dumps(dict(kvm_cpus=4, stock_load_rc=row['rc'], image=identity)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-build', type=Path)
    parser.add_argument('--kvm-object', type=Path)
    parser.add_argument('--loader', type=Path)
    parser.add_argument('--build', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    result = unittest.main(argv=[__file__], exit=False).result
    if not result.wasSuccessful(): raise SystemExit(1)
    if args.kvm_object: kvm(args)
