"""Source archives retain their original objects under readable archive names."""
import importlib.util
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('assembly_prepare',Path(__file__).with_name('prepare-batch.py'))
prepare=importlib.util.module_from_spec(spec);spec.loader.exec_module(prepare)


class SourceInputs(unittest.TestCase):
    def archive(self, path, objects):
        with tarfile.open(path,'w:gz') as tar:
            for name,data in objects:
                member=tarfile.TarInfo(path.name.removesuffix('.tar.gz')+'/source-objects/'+name)
                member.size=len(data);tar.addfile(member,io.BytesIO(data))
        return path

    def test_identical_objects_survive_different_archives_and_member_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);objects=[('arch/a.o',b'object A'),('lib/b.o',b'object B')]
            a=self.archive(root/'first.tar.gz',objects)
            b=self.archive(root/'second.tar.gz',list(reversed(objects)))
            folder,count=prepare.restore_source_objects(a,root/'inputs')
            again,n=prepare.restore_source_objects(b,root/'inputs')
            self.assertEqual((folder.name,again.name),('first','second'))
            self.assertEqual(count,n)
            self.assertEqual(count,2)
            for name,data in objects:
                self.assertEqual((folder/name).read_bytes(),data)
                self.assertEqual((again/name).read_bytes(),data)
            self.assertFalse(list(folder.rglob('*.tmp')))

    def test_named_archives_retain_their_own_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            variants=[[('a.o',b'original')],[('a.o',b'changed!')],[('b.o',b'original')]]
            folders=[]
            for i,objects in enumerate(variants):
                archive=self.archive(root/f'{i}.tar.gz',objects)
                folder,_=prepare.restore_source_objects(archive,root/'inputs');folders.append(folder)
                self.assertEqual((folder/objects[0][0]).read_bytes(),objects[0][1])
            self.assertEqual(len(set(folders)),3)
            self.assertEqual((folders[0]/'a.o').read_bytes(),b'original')


if __name__=='__main__':unittest.main()
