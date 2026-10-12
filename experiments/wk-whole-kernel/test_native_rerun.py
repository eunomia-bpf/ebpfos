"""Rerun commands preserve the actual declared-call preparation mode."""
import shlex
import unittest

from report import rerun_command


class NativeRerun(unittest.TestCase):
    def test_explicit_frozen_list_survives_shell_quoting(self):
        identity = dict(kernel_build='/tmp/registered image',
                        native_set='/tmp/frozen lists/pinned.def')
        argv = shlex.split(rerun_command(identity))
        self.assertEqual(argv[argv.index('--kernel-build')+1], identity['kernel_build'])
        self.assertEqual(argv[argv.index('--native-set')+1], identity['native_set'])
        self.assertEqual(argv.count('--native-set'), 1)
        self.assertIn('--watch', argv)

    def test_legacy_and_non_native_runs_do_not_enable_imports(self):
        for identity in [{}, dict(kernel_build='/tmp/image'),
                         dict(kernel_build='/tmp/image', native_set=None)]:
            with self.subTest(identity=identity):
                self.assertNotIn('--native-set', shlex.split(rerun_command(identity)))


if __name__ == '__main__':
    unittest.main()
