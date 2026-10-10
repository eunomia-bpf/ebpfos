#!/usr/bin/env python3
"""Matched descriptor BTF/image selection, with optional real WK KVM load."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import shlex
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import report
import run


class ImageSelection(unittest.TestCase):
    def tearDown(self):
        run.KERNEL_BUILD = None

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
        self.assertEqual(argv, ['python3', 'experiments/wk-whole-kernel/run.py', '--watch'])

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
