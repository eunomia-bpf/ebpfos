"""Unchanged aggregate mode cannot replace any member of that aggregate."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.componentizer.native_set.relink_registered_image import main


class RetainedAggregate(unittest.TestCase):
    def test_native_replacements_and_extra_members_remain_refused(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory:
            base = Path(directory)/'base'
            for extra in [
                ['--replacement', str(base/'kernel/exit.o')+'=/rebuilt.o'],
                ['--replacement', str(base/'init/version-timestamp.o')+'=/rebuilt.o',
                 '--replacement', str(base/'kernel/exit.o')+'=/rebuilt.o'],
                ['--extra-object', '/rebuilt.o'],
            ]:
                with self.subTest(extra=extra):
                    arguments = ['relink', '--base', str(base), '--source', '/source',
                        '--native-set', '/native-set', '--output', directory+'/output',
                        '--raw', directory+'/raw', '--pahole', '/pahole',
                        '--machine-object', '/aggregate.o', *extra]
                    error = io.StringIO()
                    with patch('sys.argv', arguments), contextlib.redirect_stderr(error):
                        with self.assertRaises(SystemExit) as result:
                            main()
                    self.assertEqual(result.exception.code, 2)
                    self.assertIn('unchanged machine-object mode cannot replace native objects', error.getvalue())
                    self.assertFalse((Path(directory)/'output').exists())


if __name__=='__main__':
    unittest.main()
