"""Imported native definitions must not shift a class root to another ID."""
import csv,gzip,sys,tempfile,unittest,json,hashlib
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope_class_compile import canonical_function_ids,main


class CanonicalClassIds(unittest.TestCase):
    def test_native_body_removal_keeps_original_census_ids(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp/ebpfos-p') as directory:
            source=Path(directory)
            with gzip.open(source/'functions.tsv.gz','wt') as stream:
                stream.write('id\tfunction\n0\tnative_leaf\n1\tcaller_one\n2\tcaller_two\n')
            # After native_leaf becomes a declaration, the extraction IDs
            # are caller_one=0/caller_two=1. The caller's field permissions
            # and saved results still belong to census IDs 1 and 2.
            ids=canonical_function_ids(source,['caller_two','caller_one'])
            self.assertEqual(ids,dict(caller_two=2,caller_one=1))
            self.assertNotEqual(ids['caller_one'],0)
            with self.assertRaisesRegex(ValueError,'absent from source census'):
                canonical_function_ids(source,['new_helper'])

    def test_wrong_preparation_phase_stops_before_compilation(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp/ebpfos-p') as directory:
            root=Path(directory);prepared=root/'before-C.bc';prepared.write_bytes(b'earlier preparation')
            selection=root/'selection.json';selection.write_text('[{"function":"caller"}]')
            config=root/'config.json';config.write_text(json.dumps(dict(selection=str(selection),
                source=str(root),prepared=str(prepared),prepared_before_sha256=hashlib.sha256(b'final A-B-C preparation').hexdigest())))
            with patch.object(sys,'argv',['scope-class-compile','--config',str(config),
                                        '--raw',str(root/'raw'),'--work',str(root/'work')]):
                with self.assertRaisesRegex(ValueError,'recorded preparation phase'):
                    main()
            self.assertFalse((root/'raw/compilation.json').exists())

    def test_ambiguous_names_do_not_pick_an_unrelated_root(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp/ebpfos-p') as directory:
            source=Path(directory)
            with gzip.open(source/'functions.tsv.gz','wt') as stream:
                stream.write('id\tfunction\n0\tcaller\n1\tcaller\n')
            with self.assertRaisesRegex(ValueError,'ambiguous function names'):
                canonical_function_ids(source,['caller'])


if __name__=='__main__':unittest.main()
