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

    def test_historical_independent_body_recipe_is_not_replaced_by_the_full_declared_set(self):
        identity=dict(native_set='/borrowed/full declarations.def',
                      native_preparation_set='/retained/preparation.def',
                      native_boundary_data='/borrowed/per root.json.gz',
                      preparation_linker_map='/borrowed/linker.map',preserve_source_bodies=True)
        argv=shlex.split(rerun_command(identity))
        self.assertIn('--preserve-source-bodies',argv)
        for field in ['native_set','native_preparation_set','native_boundary_data','preparation_linker_map']:
            self.assertEqual(argv[argv.index('--'+field.replace('_','-'))+1],identity[field])


if __name__ == '__main__':
    unittest.main()
