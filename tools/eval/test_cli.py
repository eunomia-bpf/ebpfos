"""Command controls for controller identity, arguments, exits and frozen sources."""
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools.eval import cli


class EvaluationCommand(unittest.TestCase):
    def handler(self, root, body):
        folder = root / 'whole_image'
        folder.mkdir()
        (folder / 'run.py').write_text(body)

    def test_preserves_controller_identity_and_raw_arguments(self):
        original_main, original_argv, original_path = sys.modules['__main__'], sys.argv, sys.path[:]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.handler(root, '''import sys
CACHE = object()
def main():
    assert sys.modules[__name__].CACHE is CACHE
    assert __name__ == '__main__'
    assert sys.argv[1:] == ['--literal', 'a b', '--', '-x']
    return 17
''')
            with patch.object(cli, '__file__', str(root / 'cli.py')), \
                    patch.object(cli, 'CENSUS', {'run': ('run', True)}):
                self.assertEqual(cli.main(['run', '--literal', 'a b', '--', '-x']), 17)
        self.assertIs(sys.modules['__main__'], original_main)
        self.assertIs(sys.argv, original_argv)
        self.assertEqual(sys.path, original_path)

    def test_return_value_does_not_change_a_print_only_handlers_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.handler(root, 'def main():\n    return {"count": 3}\n')
            with patch.object(cli, '__file__', str(root / 'cli.py')), \
                    patch.object(cli, 'CENSUS', {'run': ('run', False)}):
                self.assertIsNone(cli.main(['run']))

    def test_system_exit_restores_import_state(self):
        original = sys.modules['__main__']
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.handler(root, 'def main():\n    raise SystemExit(9)\n')
            with patch.object(cli, '__file__', str(root / 'cli.py')), \
                    patch.object(cli, 'CENSUS', {'run': ('run', False)}), \
                    self.assertRaises(SystemExit) as error:
                cli.main(['run'])
            self.assertEqual(error.exception.code, 9)
        self.assertIs(sys.modules['__main__'], original)

    def test_frozen_tree_uses_its_own_command_and_legacy_tree_its_script(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'whole_image/run.py'
            self.assertEqual(cli.command(path), [sys.executable, str(path)])
            (root / '__main__.py').touch()
            self.assertEqual(cli.command(path), [sys.executable, str(root / '__main__.py'), 'run'])
            self.assertEqual(cli.command(root / 'baselines/sched_ext.py'),
                             [sys.executable, str(root / '__main__.py'), 'baseline', 'sched-ext'])

    def test_absolute_entry_can_run_from_another_directory(self):
        entry = Path(cli.__file__).with_name('__main__.py')
        result = subprocess.run([sys.executable, str(entry), 'baseline', 'summary', '--help'],
                                cwd='/var/tmp', capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b'--calls', result.stdout)

    def test_unknown_command_is_an_argument_error(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            cli.main(['unknown-command'])
        self.assertEqual(error.exception.code, 2)
