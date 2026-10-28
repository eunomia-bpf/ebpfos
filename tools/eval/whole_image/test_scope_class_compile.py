"""Imported native definitions must not shift a class root to another ID."""
import csv,gzip,sys,tempfile,unittest,json,hashlib
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope_class_compile import canonical_function_ids,main,saved_baseline


class CanonicalClassIds(unittest.TestCase):
    def test_saved_baseline_preserves_original_bytes_and_failed_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'raw';raw.mkdir()
            for name in ['units','objects']:(root/name).mkdir()
            rows=[dict(function='failed',compiled=False,compiler_stage='assembly'),
                  dict(function='caller',compiled=True,compiler_stage='compiled')]
            with gzip.open(root/'compilation-only.jsonl.gz','wt') as stream:
                for row in rows:stream.write(json.dumps(row)+'\n')
            for folder,suffix in [('units','.bc.gz'),('objects','.o.gz')]:
                (root/folder/('23'+suffix)).write_bytes(gzip.compress(folder.encode()))
            result=saved_baseline(root,raw,['caller','failed'],dict(caller=23,failed=9))
            self.assertEqual([(r['function'],r['source_id'],r['compiled']) for r in result],
                             [('caller',23,True),('failed',9,False)])
            self.assertEqual((raw/'before-23-object.o.gz').read_bytes(),(root/'objects/23.o.gz').read_bytes())
            self.assertEqual((raw/'before-23-lowered.bc.gz').read_bytes(),(root/'units/23.bc.gz').read_bytes())
            self.assertFalse((raw/'before-9-object.o.gz').exists())
            (root/'objects/23.o.gz').unlink()
            with self.assertRaises(FileNotFoundError):
                saved_baseline(root,raw,['caller'],dict(caller=23))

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
