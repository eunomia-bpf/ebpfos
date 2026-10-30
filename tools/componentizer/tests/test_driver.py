"""Exercise command routing with real argument parsing and report generation."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
DRIVER = ROOT / 'tools/compiler.py'


class DriverTest(unittest.TestCase):
    def run_driver(self, *args, **kwargs):
        return subprocess.run([sys.executable, str(DRIVER), *map(str, args)],
                              capture_output=True, text=True, **kwargs)

    def test_help_and_invalid_commands(self):
        self.assertEqual(self.run_driver('--help').returncode, 0)
        self.assertEqual(self.run_driver('whole-kernel', '--help').returncode, 0)
        self.assertEqual(self.run_driver('whole-kernel', 'audit-call-abi', '--help').returncode, 0)
        self.assertEqual(self.run_driver('whole-kernel', 'missing').returncode, 2)
        self.assertEqual(self.run_driver('whole-kernel', 'audit-call-abi').returncode, 2)



    def test_binary_arguments_status_and_working_directory(self):
        result = self.run_driver('whole-kernel', 'bpf-codegen', '--executable', sys.executable,
                                 '--', '-c', 'import sys; print(sys.argv[1]); sys.exit(7)', 'two words', cwd='/var/tmp')
        self.assertEqual((result.returncode, result.stdout), (7, 'two words\n'))
