"""The observed foreign-row edit must not postpone a verified WK step."""
import hashlib
from pathlib import Path
import tempfile
import unittest

from tools.eval.whole_image.publish_step import verify_selection


class Selection(unittest.TestCase):
    def fixture(self, root):
        doc = root / 'STATUS.md'
        doc.write_text('| WK | verified |\n| RT | earlier |\n')
        code = root / 'compiler.cpp'
        code.write_text('verified compiler input\n')
        selection = dict(expected={path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                                   for path in [doc, code]},
                         row_edits={'STATUS.md': ['| WK |', '| WK | verified |']})
        return doc, code, selection

    def test_foreign_row_changes_after_selection_do_not_change_the_owned_step(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            doc, code, selection = self.fixture(root)
            doc.write_text('| WK | verified |\n| RT | later verified result |\n')
            verify_selection(root, selection)
            self.assertIn('later verified result', doc.read_text())

    def test_owned_row_and_compiler_changes_still_refuse(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            doc, code, selection = self.fixture(root)
            doc.write_text('| WK | unreviewed |\n| RT | earlier |\n')
            with self.assertRaisesRegex(ValueError, 'owned row changed'):
                verify_selection(root, selection)
            doc.write_text('| WK | verified |\n| RT | earlier |\n')
            code.write_text('different compiler input\n')
            with self.assertRaisesRegex(ValueError, 'selection changed'):
                verify_selection(root, selection)

    def test_all_declared_owned_rows_remain_checked(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            doc, code, selection = self.fixture(root)
            selection['row_edits']['STATUS.md'] = [
                ['| WK |', '| WK | verified |'], ['| RT |', '| RT | earlier |']]
            verify_selection(root, selection)
            doc.write_text('| WK | verified |\n| RT | changed owned row |\n')
            with self.assertRaisesRegex(ValueError, 'owned row changed'):
                verify_selection(root, selection)


if __name__ == '__main__':
    unittest.main()
