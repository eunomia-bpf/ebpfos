"""Retain complete generated records and preserve frozen tool interfaces."""
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from field_metadata import generate

class FieldMetadata(unittest.TestCase):
    def setup_runner(self,modern=True,fail_pack=None,integer_calls=False):
        commands=[];packed=[]
        def command(kind,argv,log,inputs,outputs,**options):
            commands.append((kind,list(map(str,argv)),outputs))
            if kind=='image/field-interface':
                profile='--writer-bounds --field-hints --writer-effects'if modern else '--writer-bounds --field-hints'
                return 0,profile+(' --argument-bounds'if integer_calls else '')
            for key,path in outputs.items():path.write_text(key+'\n')
            return 0,''
        def pack(path,data):
            if path.name==fail_pack:raise OSError('interrupted metadata packing')
            packed.append(path.name);path.write_bytes(gzip.compress(data))
        return SimpleNamespace(cached_command=command,packed=pack,image_btf=lambda:Path('/image.btf')),commands,packed

    def test_complete_image_metadata_and_last_authority_publication(self):
        with TemporaryDirectory()as tmp:
            root=Path(tmp);runner,commands,packed=self.setup_runner()
            outputs=generate(runner,root,root,root/'source.bc',complete_image=True)
            self.assertEqual(len(outputs),10)
            self.assertIn('--complete-image',commands[1][1])
            self.assertIn('--writer-effects',commands[1][1])
            self.assertEqual(packed[-1],'field-authority.tsv.gz.tmp')
            for key,path in outputs.items():self.assertEqual(gzip.decompress((root/(path.name+'.gz')).read_bytes()),(key+'\n').encode())
            self.assertFalse((root/'field-authority.tsv.gz.tmp').exists())

    def test_scoped_sources_keep_caller_graph_open(self):
        with TemporaryDirectory()as tmp:
            root=Path(tmp);runner,commands,_=self.setup_runner()
            generate(runner,root,root,root/'source.bc')
            self.assertNotIn('--complete-image',commands[1][1])

    def test_integer_evidence_is_optional_for_frozen_effect_tools(self):
        with TemporaryDirectory()as tmp:
            root=Path(tmp);runner,commands,packed=self.setup_runner(integer_calls=True)
            outputs=generate(runner,root,root,root/'source.bc',complete_image=True)
            self.assertEqual(len(outputs),11)
            self.assertIn('--argument-bounds',commands[1][1])
            self.assertIn('field-integer-calls.tsv.gz',packed)
            self.assertEqual(packed[-1],'field-authority.tsv.gz.tmp')

    def test_frozen_prior_interface_keeps_only_measured_authority(self):
        with TemporaryDirectory()as tmp:
            root=Path(tmp);runner,commands,_=self.setup_runner(False)
            outputs=generate(runner,root,root,root/'source.bc',complete_image=True,discard=True)
            self.assertEqual(set(outputs),{'scalar','sites','fields'})
            self.assertNotIn('--pointer-table',commands[1][1])
            self.assertTrue(all(not path.exists()for path in outputs.values()))
            self.assertTrue((root/'field-authority.tsv.gz').exists())

    def test_interrupted_metadata_cannot_publish_completion_or_remove_inputs(self):
        with TemporaryDirectory()as tmp:
            root=Path(tmp);runner,_,_=self.setup_runner(fail_pack='field-hints.tsv.gz')
            with self.assertRaises(OSError):generate(runner,root,root,root/'source.bc',discard=True)
            self.assertFalse((root/'field-authority.tsv.gz').exists())
            self.assertTrue((root/'field-authority.tsv').exists())
            runner,_,_=self.setup_runner()
            generate(runner,root,root,root/'source.bc',discard=True)
            self.assertTrue((root/'field-authority.tsv.gz').exists())
            self.assertFalse((root/'field-hints.tsv').exists())

if __name__=='__main__':unittest.main()
