"""Interrupted census preparation retains complete entries and retries torn ones."""
import tempfile
import unittest
from pathlib import Path
from tools.eval.whole_image.link_entries import packed,saved_preparations


class PreparationResume(unittest.TestCase):
    def test_completed_refusal_and_entry_survive_with_their_actual_sources(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);obj=root/'entry.o';fields=root/'fields.tsv';obj.write_bytes(b'entry');fields.write_text('fields')
            originals=[dict(id=1,function='first',compiled=True),dict(id=2,function='second',compiled=True)]
            entries=[dict(id=1,function='first',status='native',stage='entry_site',reason='no_entry_trace_site'),dict(id=2,function='second',status='emitted',object=str(obj),fields=str(fields))]
            for row in entries:packed(root/'rows'/(str(row['id'])+'.json.gz'),row)
            self.assertEqual(saved_preparations(root,originals),entries)

    def test_missing_generated_files_are_reprepared(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);obj=root/'entry.o';fields=root/'fields.tsv'
            original=dict(id=1,function='first',compiled=True)
            row=dict(original,status='emitted',object=str(obj),fields=str(fields));packed(root/'rows/1.json.gz',row)
            self.assertEqual(saved_preparations(root,[original]),[])
            obj.write_bytes(b'entry');self.assertEqual(saved_preparations(root,[original]),[])
            fields.write_text('fields');self.assertEqual(saved_preparations(root,[original]),[row])

    def test_another_name_cannot_reuse_the_same_numeric_slot(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);packed(root/'rows/1.json.gz',dict(id=1,function='different',status='native'))
            with self.assertRaisesRegex(ValueError,'another source function'):
                saved_preparations(root,[dict(id=1,function='first',compiled=True)])

    def test_uncompiled_or_unmeasured_functions_are_not_completed(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);packed(root/'rows/1.json.gz',dict(id=1,function='first',status='native'))
            originals=[dict(id=1,function='first',compiled=False),dict(id=2,function='second',compiled=True)]
            self.assertEqual(saved_preparations(root,originals),[])


if __name__=='__main__':unittest.main()
