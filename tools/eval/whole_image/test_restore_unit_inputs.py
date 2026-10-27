"""A removed cache blob cannot remove an archived compiler input."""
import gzip,hashlib,json,tarfile,tempfile,unittest,sys
from pathlib import Path
from io import BytesIO
sys.path.insert(0,str(Path(__file__).resolve().parent))
from restore_unit_inputs import restore,aggregate


class RestoreInputs(unittest.TestCase):
    def fixture(self,root,corrupt=False):
        cache=root/'cache';cache.mkdir();units=root/'units';units.mkdir();variant=root/'variant';variant.mkdir()
        payloads={0:b'original LLVM input zero',1:b'original LLVM input one'}
        for index,data in payloads.items():
            identity=hashlib.sha256(data).hexdigest();blob=cache/(identity+'.gz')
            if index==0:blob.write_bytes(gzip.compress(data,compresslevel=1,mtime=0))
            (units/f'{index}.bc.gz').symlink_to(blob)
        (variant/'19.bc.gz').symlink_to((units/'1.bc.gz').readlink())
        archive=root/'archive.tar.gz';manifest=[]
        with tarfile.open(archive,'w:gz')as stream:
            for index,data in payloads.items():
                name=f'{index}/component-final.bc';member=tarfile.TarInfo(name)
                actual=b'wrong archive input' if corrupt and index==1 else data
                member.size=len(actual);stream.addfile(member,BytesIO(actual))
                manifest.append(dict(path=name,kind='file',sha256=hashlib.sha256(data).hexdigest()))
        frozen=root/'frozen.json.gz';frozen.write_bytes(gzip.compress(json.dumps(dict(old=['zero','one'],current=['one'])).encode()))
        description=root/'manifest.json.gz';description.write_bytes(gzip.compress(json.dumps(manifest).encode()))
        def expected(ids):
            result=hashlib.sha256()
            for index,source in ids:
                result.update(str(index).encode());result.update(hashlib.sha256(gzip.compress(payloads[source],compresslevel=1,mtime=0)).digest())
            return result.hexdigest()
        inputs={}
        for label,path,rows,identity in [('baseline',units,{0:dict(function='zero',compiled=True,admitted=True),1:dict(function='one',compiled=True,admitted=False)},expected([(0,0),(1,1)])),('C',variant,{19:dict(function='one',compiled=True,admitted=False)},expected([(19,1)]))]:
            rows_file=root/(label+'.json.gz');rows_file.write_bytes(gzip.compress(json.dumps(rows).encode()))
            inputs[label]=dict(rows=str(rows_file),units=str(path),input_aggregate_sha256=identity)
        return dict(inputs=inputs,frozen_file=str(frozen)),archive,description,cache,units,variant

    def test_recovers_archive_and_matches_variants_by_content_not_id(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp/ebpfos-p')as directory:
            root=Path(directory);config,archive,manifest,cache,units,variant=self.fixture(root)
            original_cache={path.name:path.read_bytes()for path in cache.iterdir()}
            summary=restore(config,archive,manifest,root/'raw',root/'out')
            self.assertEqual([row['missing_inputs_restored']for row in summary],[1,1])
            self.assertTrue(all(not path.is_symlink()for path in [units/'0.bc.gz',units/'1.bc.gz',variant/'19.bc.gz']))
            self.assertEqual((units/'1.bc.gz').read_bytes(),(variant/'19.bc.gz').read_bytes())
            self.assertEqual({path.name:path.read_bytes()for path in cache.iterdir()},original_cache)
            for path in cache.iterdir():path.unlink()
            self.assertEqual(aggregate(units,[0,1]),config['inputs']['baseline']['input_aggregate_sha256'])

    def test_same_id_different_archive_input_stays_missing_and_retry_preserves_identity(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp/ebpfos-p')as directory:
            root=Path(directory);config,archive,manifest,cache,units,variant=self.fixture(root)
            wrong=b'other LLVM serialization'
            entries=json.loads(gzip.decompress(manifest.read_bytes()))
            entries[1]['sha256']=hashlib.sha256(wrong).hexdigest()
            manifest.write_bytes(gzip.compress(json.dumps(entries).encode()))
            with tarfile.open(archive,'w:gz') as stream:
                for index,data in [(0,b'original LLVM input zero'),(1,wrong)]:
                    member=tarfile.TarInfo(f'{index}/component-final.bc');member.size=len(data)
                    stream.addfile(member,BytesIO(data))
            summary=restore(config,archive,manifest,root/'raw',root/'out')
            self.assertEqual([row['missing_after']for row in summary],[1,1])
            self.assertTrue(all(not row['all_inputs_recovered']for row in summary))
            self.assertFalse((units/'0.bc.gz').is_symlink())
            self.assertFalse((units/'1.bc.gz').exists())
            initial=(root/'raw/initial-links.json.gz').read_bytes()
            repeated=restore(config,archive,manifest,root/'raw',root/'out')
            self.assertEqual((root/'raw/initial-links.json.gz').read_bytes(),initial)
            self.assertEqual([row['readable_initial']for row in repeated],[1,0])
            missing=json.loads(gzip.decompress((root/'raw/missing-inputs.json.gz').read_bytes()))
            self.assertTrue(all(not row['archive_has_exact_content']for row in missing))

    def test_wrong_archived_bytes_do_not_replace_the_missing_input(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp/ebpfos-p')as directory:
            root=Path(directory);config,archive,manifest,cache,units,variant=self.fixture(root,corrupt=True)
            with self.assertRaisesRegex(AssertionError,'archive content identity'):
                restore(config,archive,manifest,root/'raw',root/'out')
            self.assertFalse((units/'1.bc.gz').exists())
            self.assertTrue((units/'1.bc.gz').is_symlink())
            self.assertFalse((variant/'19.bc.gz').exists())


if __name__=='__main__':unittest.main()
