"""Exercise command routing with real argument parsing and report generation."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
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
        self.assertEqual(self.run_driver('whole-kernel', 'preflight', '--help').returncode, 0)
        self.assertEqual(self.run_driver('whole-kernel', 'missing').returncode, 2)
        self.assertEqual(self.run_driver('whole-kernel', 'preflight').returncode, 2)

    def test_report_arguments_and_library_import(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        from componentizer.whole_kernel.preflight import blocked_functions
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder/'functions.tsv').write_text('id\tfunction\tinternal_callees\n0\tcaller\t1\n1\tcallee\t\n')
            (folder/'forms.tsv').write_text('asm\tY2xp\t\t\tcallee\t1\tcall\n')
            (folder/'table.tsv').write_text('kind\tasm_or_intrinsic_b64\tconstraints_b64\tsignature_b64\tside_effect\tcall_kind\tlowering\n')
            result = self.run_driver('whole-kernel', 'preflight', '--functions', folder/'functions.tsv',
                                     '--forms', folder/'forms.tsv', '--table', folder/'table.tsv', '--out', folder/'out.tsv')
            self.assertEqual(result.returncode, 0, result.stderr)
            with (folder/'out.tsv').open() as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual([row['reason_function'] for row in rows], ['callee', 'callee'])
            with (folder/'functions.tsv').open() as functions, (folder/'forms.tsv').open() as forms, (folder/'table.tsv').open() as table:
                blocked, direct = blocked_functions(list(csv.DictReader(functions, delimiter='\t')), forms, table)
            self.assertEqual((len(blocked), direct), (2, 1))

    def test_binary_arguments_status_and_working_directory(self):
        result = self.run_driver('whole-kernel', 'bpf-codegen', '--executable', sys.executable,
                                 '--', '-c', 'import sys; print(sys.argv[1]); sys.exit(7)', 'two words', cwd='/var/tmp')
        self.assertEqual((result.returncode, result.stdout), (7, 'two words\n'))


if __name__ == '__main__':
    unittest.main()
