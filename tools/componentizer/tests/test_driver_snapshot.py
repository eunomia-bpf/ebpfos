"""Source bundles retain command dispatch without changing compiler inputs."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.eval.whole_image import entry_tools


class SnapshotTests(unittest.TestCase):
    def test_bundle_contains_current_driver_and_manifests(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            source = work/'original'
            selected = ['tools/compiler.py', 'tools/componentizer/driver.py',
                        'tools/componentizer/whole_kernel/commands.json',
                        'tools/componentizer/whole_kernel/audit_call_abi.py']
            for name in selected:
                target = source/name; target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT/name).read_bytes())
            (source/'tools/rt.py').write_text('')
            def output(argv, **kwargs):
                return '\n'.join(selected[1:]) if argv[0] == 'rg' else ''
            with patch.object(entry_tools, 'ROOT', source), patch.object(entry_tools.subprocess, 'check_output', side_effect=output):
                kit = entry_tools.build(work/'build', work/'raw', work/'compiler', selected_tools=[], source_root=source, source_revision='retained')
            with tarfile.open(work/'raw/source.tar.gz') as archive:
                names = set(archive.getnames())
                self.assertTrue(set(selected) <= names)
            result = subprocess.run([sys.executable, str(Path(kit['source'])/'tools/compiler.py'),
                                     'whole-kernel', 'audit-call-abi', '--help'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('--root', result.stdout)
