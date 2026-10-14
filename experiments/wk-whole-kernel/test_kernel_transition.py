import gzip
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import kernel_transition


class Transition(unittest.TestCase):
    def setup(self, directory, alternate=False):
        root = Path(directory)
        baseline = root / 'results/stock'
        baseline.mkdir(parents=True)
        canonical = root / 'canonical'
        canonical.mkdir()
        (canonical / 'kernel.config').write_text('CONFIG_BPF=y\nCONFIG_SMP=y\n')
        image = root / 'image'
        (image / 'arch/x86/boot').mkdir(parents=True)
        (image / '.config').write_text((canonical / 'kernel.config').read_text())
        (image / 'vmlinux').write_bytes(b'btf')
        (image / 'arch/x86/boot/bzImage').write_bytes(b'image')
        marker = root / '.build/wk-whole-kernel/kernel-transition.json'
        marker.parent.mkdir(parents=True)
        marker.write_text(json.dumps(dict(kernel_build=str(image))))
        with gzip.open(baseline / 'identity.json.gz', 'wt') as stream:
            json.dump(dict(kernel_build=str(image) if alternate else None), stream)
        with gzip.open(baseline / 'whole-run-audit.json.gz', 'wt') as stream:
            json.dump(dict(saved_loads=3), stream)
        runner = SimpleNamespace(ROOT=root, HERE=root / 'experiments/wk-whole-kernel',
                                 CANONICAL=canonical, CACHE=SimpleNamespace(run=baseline))
        args = SimpleNamespace(limit=0, jobs=16, batch_size=128, load_jobs=6, publish=False)
        return runner, args, baseline, image, marker

    def test_completed_stock_handoff_freezes_exact_arm_and_keeps_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory)
            with patch.object(kernel_transition.os, 'execv') as execute:
                kernel_transition.pending(args, runner)
            executable, argv = execute.call_args.args
            self.assertEqual(argv[argv.index('--compare-stock') + 1], str(baseline))
            self.assertEqual(argv[argv.index('--kernel-build') + 1], str(image))
            self.assertEqual(argv[argv.index('--load-jobs') + 1], '6')
            self.assertIn('--watch', argv)
            self.assertNotIn('--limit', argv)
            self.assertNotIn('--resume-verification', argv)
            self.assertFalse(marker.exists())
            self.assertTrue(marker.with_suffix('.running.json').exists())

    def test_incomplete_stock_never_claims_transition(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory)
            (baseline / 'whole-run-audit.json.gz').unlink()
            with patch.object(kernel_transition.os, 'execv') as execute:
                with self.assertRaises(FileNotFoundError):
                    kernel_transition.pending(args, runner)
                execute.assert_not_called()
            self.assertTrue(marker.exists())

    def test_configuration_change_retains_stock_and_request(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory)
            (image / '.config').write_text('CONFIG_BPF=y\n# CONFIG_SMP is not set\n')
            with patch.object(kernel_transition.os, 'execv') as execute:
                with self.assertRaisesRegex(RuntimeError, 'unchanged configuration'):
                    kernel_transition.pending(args, runner)
                execute.assert_not_called()
            self.assertTrue(marker.exists())

    def test_l1_round_does_not_freeze_another_stock_arm(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory, alternate=True)
            with patch.object(kernel_transition.os, 'execv') as execute:
                kernel_transition.pending(args, runner)
                execute.assert_not_called()
            self.assertTrue(marker.exists())

    def refresh_request(self, runner, marker):
        refresh = marker.with_name('guest-refresh.json')
        marker.rename(refresh)
        return refresh

    def test_descriptor_refresh_starts_fresh_source_build_and_preserves_workers(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory, alternate=True)
            marker = self.refresh_request(runner, marker)
            with patch.object(kernel_transition.os, 'execv') as execute:
                kernel_transition.refresh(args, runner)
            executable, argv = execute.call_args.args
            self.assertEqual(argv[argv.index('--kernel-build') + 1], str(image))
            self.assertEqual(argv[argv.index('--jobs') + 1], '16')
            self.assertEqual(argv[argv.index('--load-jobs') + 1], '6')
            self.assertEqual(argv[argv.index('--batch-size') + 1], '128')
            self.assertIn('--watch', argv)
            for option in ['--compare-stock', '--resume', '--resume-verification', '--field-authority']:
                self.assertNotIn(option, argv)
            self.assertFalse(marker.exists())
            self.assertTrue(marker.with_suffix('.running.json').exists())

    def test_native_list_is_adopted_only_with_its_queued_guest(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory, alternate=True)
            marker = self.refresh_request(runner, marker)
            native = runner.ROOT/'native-set.def'; native.write_text('NATIVE_FUNCTION(f, f, 0)\n')
            marker.write_text(json.dumps(dict(kernel_build=str(image), native_set=str(native))))
            args.native_set = runner.ROOT/'old-native-set.def'
            with patch.object(kernel_transition.os, 'execv') as execute:
                kernel_transition.refresh(args, runner)
            argv = execute.call_args.args[1]
            self.assertEqual(argv[argv.index('--native-set')+1], str(native))
            self.assertNotIn(str(args.native_set), argv)
            self.assertNotIn('--compare-stock', argv)

    def test_descriptor_refresh_requires_completed_audit_and_unchanged_config(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory, alternate=True)
            marker = self.refresh_request(runner, marker)
            audit = baseline/'whole-run-audit.json.gz'
            saved = audit.read_bytes(); audit.unlink()
            with patch.object(kernel_transition.os, 'execv') as execute:
                with self.assertRaises(FileNotFoundError):
                    kernel_transition.refresh(args, runner)
                audit.write_bytes(saved)
                (image/'.config').write_text('CONFIG_BPF=y\n# CONFIG_SMP is not set\n')
                with self.assertRaisesRegex(RuntimeError, 'unchanged configuration'):
                    kernel_transition.refresh(args, runner)
                execute.assert_not_called()
            self.assertTrue(marker.exists())

    def test_per_function_boundary_and_real_support_follow_the_queued_image(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory, alternate=True)
            marker = self.refresh_request(runner, marker)
            requested = dict(kernel_build=str(image))
            for name in ('native_set', 'native_preparation_set', 'native_boundary_data', 'native_support'):
                requested[name] = str(runner.ROOT/('new-'+name))
                setattr(args, name, runner.ROOT/('old-'+name))
            marker.write_text(json.dumps(requested))
            with patch.object(kernel_transition.os, 'execv') as execute:
                kernel_transition.refresh(args, runner)
            argv = execute.call_args.args[1]
            for name in ('native_set', 'native_preparation_set', 'native_boundary_data', 'native_support'):
                self.assertEqual(argv[argv.index('--'+name.replace('_', '-'))+1], requested[name])
                self.assertNotIn(str(getattr(args, name)), argv)
            self.assertNotIn('--resume', argv)
            self.assertNotIn('--limit', argv)

    def test_queued_archive_replaces_prior_guest_override(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory, alternate=True)
            marker = self.refresh_request(runner, marker)
            archive = image/'tools/libbpf.a'; archive.parent.mkdir(); archive.write_bytes(b'new archive')
            native = image/'native.def'; native.write_text('NATIVE_FUNCTION(f, f, 0)\n')
            marker.write_text(json.dumps(dict(kernel_build=str(image), libbpf_archive=str(archive), native_set=str(native))))
            with patch.dict(kernel_transition.os.environ, {'EBPFOS_LIBBPF_ARCHIVE':'old-guest.a'}):
                with patch.object(kernel_transition.os, 'execv') as execute:
                    kernel_transition.refresh(args, runner)
                execute.assert_called_once()
                self.assertEqual(kernel_transition.os.environ['EBPFOS_LIBBPF_ARCHIVE'], str(archive.resolve()))
                argv = execute.call_args.args[1]
                self.assertEqual(argv[argv.index('--native-set')+1], str(native.resolve()))
                self.assertEqual(argv[argv.index('--kernel-build')+1], str(image.resolve()))

    def test_missing_queued_archive_preserves_request_and_prior_override(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory, alternate=True)
            marker = self.refresh_request(runner, marker)
            marker.write_text(json.dumps(dict(kernel_build=str(image), libbpf_archive=str(image/'missing.a'))))
            with patch.dict(kernel_transition.os.environ, {'EBPFOS_LIBBPF_ARCHIVE':'old-guest.a'}):
                with patch.object(kernel_transition.os, 'execv') as execute:
                    with self.assertRaisesRegex(RuntimeError, 'libbpf archive is missing'):
                        kernel_transition.refresh(args, runner)
                    execute.assert_not_called()
                self.assertEqual(kernel_transition.os.environ['EBPFOS_LIBBPF_ARCHIVE'], 'old-guest.a')
            self.assertTrue(marker.exists())

    def test_descriptor_refresh_missing_image_keeps_request(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory, alternate=True)
            marker = self.refresh_request(runner, marker)
            (image/'arch/x86/boot/bzImage').unlink()
            with patch.object(kernel_transition.os, 'execv') as execute:
                with self.assertRaisesRegex(RuntimeError, 'incomplete'):
                    kernel_transition.refresh(args, runner)
                execute.assert_not_called()
            self.assertTrue(marker.exists())

    def test_matching_queued_image_and_btf_adopt(self):
        with tempfile.TemporaryDirectory() as directory:
            runner, args, baseline, image, marker = self.setup(directory, alternate=True)
            marker = self.refresh_request(runner, marker)
            marker.write_text(json.dumps(dict(kernel_build=str(image),
                image_sha256=hashlib.sha256(b'image').hexdigest(),
                btf_sha256=hashlib.sha256(b'btf').hexdigest())))
            with patch.object(kernel_transition.os, 'execv') as execute:
                kernel_transition.refresh(args, runner)
                execute.assert_called_once()

    def test_rebuilt_queued_artifact_preserves_request_and_prior_archive(self):
        for key, relative in [('image_sha256', 'arch/x86/boot/bzImage'),
                              ('btf_sha256', 'vmlinux')]:
            with self.subTest(artifact=key), tempfile.TemporaryDirectory() as directory:
                runner, args, baseline, image, marker = self.setup(directory, alternate=True)
                marker = self.refresh_request(runner, marker)
                target = image/relative
                expected = hashlib.sha256(target.read_bytes()).hexdigest()
                marker.write_text(json.dumps(dict(kernel_build=str(image), **{key:expected})))
                target.write_bytes(b'next experiment')
                with patch.dict(kernel_transition.os.environ, {'EBPFOS_LIBBPF_ARCHIVE':'prior.a'}):
                    with patch.object(kernel_transition.os, 'execv') as execute:
                        with self.assertRaisesRegex(RuntimeError, 'queued guest artifact changed'):
                            kernel_transition.refresh(args, runner)
                        execute.assert_not_called()
                    self.assertEqual(kernel_transition.os.environ['EBPFOS_LIBBPF_ARCHIVE'], 'prior.a')
                self.assertTrue(marker.exists())


if __name__ == '__main__':
    unittest.main()
