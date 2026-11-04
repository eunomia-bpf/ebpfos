#!/usr/bin/env python3
"""A ready measurement must expose a closed archive,including on slow/failing writes."""
import gzip,importlib.util,json,tarfile,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('cohort_runner',HERE/'run.py');runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
class ArchiveCompletion(unittest.TestCase):
 def layout(self,parent):
  out=parent/'out';work=parent/'scratch';backing=parent/'raw'
  for path in [out,work,backing]:path.mkdir()
  (work/'payload').write_bytes(b'kept data\n');(out/'work.tar.gz').symlink_to(backing/'work.tar.gz');return out,work,backing
 def test_complete_follows_archive_close(self):
  with tempfile.TemporaryDirectory(prefix='wk-archive-control-',dir='/var/tmp')as directory:
   out,work,backing=self.layout(Path(directory));entered=threading.Event();release=threading.Event();original=tarfile.open;errors=[]
   def delayed(*args,**kwargs):
    archive=original(*args,**kwargs)
    class Writer:
     def __enter__(self):entered.set();release.wait(5);return archive.__enter__()
     def __exit__(self,*args):return archive.__exit__(*args)
    return Writer()
   def produce():
    try:runner.archive_work(out,work,backing,dict(complete=True,phase='archiving'))
    except Exception as error:errors.append(error)
   with patch.object(runner.tarfile,'open',delayed):
    thread=threading.Thread(target=produce);thread.start();self.assertTrue(entered.wait(5));self.assertFalse(json.loads(gzip.decompress((out/'state.json.gz').read_bytes()))['complete']);self.assertFalse((out/'work.tar.gz').exists());release.set();thread.join(5);self.assertFalse(thread.is_alive())
   self.assertEqual(errors,[]);self.assertTrue(json.loads(gzip.decompress((out/'state.json.gz').read_bytes()))['complete'])
   with tarfile.open(out/'work.tar.gz','r:gz')as archive:self.assertEqual(archive.extractfile('work/payload').read(),b'kept data\n')
 def test_failed_write_never_publishes_complete(self):
  with tempfile.TemporaryDirectory(prefix='wk-archive-failure-',dir='/var/tmp')as directory:
   out,work,backing=self.layout(Path(directory))
   with patch.object(tarfile.TarFile,'add',side_effect=OSError('observed incomplete archive')):
    with self.assertRaises(OSError):runner.archive_work(out,work,backing,dict(complete=True,phase='archiving'))
   self.assertFalse(json.loads(gzip.decompress((out/'state.json.gz').read_bytes()))['complete']);self.assertFalse((out/'work.tar.gz').exists())
if __name__=='__main__':unittest.main()
