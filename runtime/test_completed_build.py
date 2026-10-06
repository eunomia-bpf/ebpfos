"""Host diagnostics: disk cleanup must preserve executable replay inputs."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from completed_build import archive_completed_build, restore_completed_cut


class CompletedBuildTest(unittest.TestCase):
    def test_retirement_and_repeated_replay_preserve_original_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            units = work / 'units'
            units.mkdir()
            cut = bytes(range(256)) * 4096
            (units / '1.bc').write_bytes(cut)
            (units / 'functions.tsv').write_bytes(b'function\nexample\n')
            objects = work / 'objects'
            objects.mkdir()
            elf = b'ELF diagnostic fixture\0' * 4096
            (objects / '1.o').write_bytes(elf)
            retained = archive_completed_build(work)
            self.assertEqual(set(retained), {'units', 'objects'})
            self.assertFalse((units / '1.bc').exists())
            self.assertFalse(objects.exists())
            self.assertEqual((units / 'functions.tsv').read_bytes(), b'function\nexample\n')
            original = (work / 'units.tar.gz').read_bytes()
            self.assertEqual(archive_completed_build(work), {})
            self.assertEqual((work / 'units.tar.gz').read_bytes(), original)
            restore_completed_cut(work)
            self.assertEqual((units / '1.bc').read_bytes(), cut)
            subprocess.run(['tar', '-xzf', str(work / 'objects.tar.gz'), '-C', str(work)],
                           check=True)
            self.assertEqual((objects / '1.o').read_bytes(), elf)

    def test_failed_readback_keeps_the_originals_and_previous_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            units = work / 'units'
            units.mkdir()
            (units / '1.bc').write_bytes(b'original')
            archive = work / 'units.tar.gz'
            archive.write_bytes(b'previous completed archive')
            actual_run = subprocess.run

            def fail_readback(command, **kwargs):
                if '-dzf' in command:
                    raise subprocess.CalledProcessError(1, command)
                return actual_run(command, **kwargs)

            with patch('completed_build.subprocess.run',
                       side_effect=fail_readback):
                with self.assertRaises(subprocess.CalledProcessError):
                    archive_completed_build(work)
            self.assertEqual((units / '1.bc').read_bytes(), b'original')
            self.assertEqual(archive.read_bytes(), b'previous completed archive')
            self.assertFalse((work / 'units.tar.gz.tmp').exists())


if __name__ == '__main__':
    unittest.main()
