"""Real local-Git controls for the observed concurrent shared-row trap."""
from pathlib import Path
import json,subprocess,tempfile,unittest
from unittest.mock import patch
from owned_rows import commit_selected,publish

class OwnedRowTests(unittest.TestCase):
 def test_foreign_working_and_staged_rows_and_unrelated_stage_survive(self):
  with tempfile.TemporaryDirectory(prefix='wk-owned-git-')as d:
   r=Path(d)
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control')
   (r/'table.md').write_text('| WK | old |\n| RT | old |\n| P | old |\n');(r/'other').write_text('old\n');(r/'data.csv').write_text('count\n0\n');git('add','--','table.md','other','data.csv');git('commit','-m','initial')
   (r/'table.md').write_text('| WK | old |\n| RT | staged |\n| P | old |\n');(r/'other').write_text('foreign\n');git('add','--','table.md','other')
   (r/'table.md').write_text('| WK | new |\n| RT | staged |\n| P | working |\n');(r/'data.csv').write_text('count\n1\n');working=(r/'table.md').read_bytes()
   commit=commit_selected(r,['data.csv'],{'table.md':('| WK |','| WK | new |')},'WK: checked control')
   self.assertEqual(git('show',commit+':table.md'),b'| WK | new |\n| RT | old |\n| P | old |\n')
   self.assertEqual(git('show',':table.md'),b'| WK | new |\n| RT | staged |\n| P | old |\n')
   self.assertEqual((r/'table.md').read_bytes(),working);self.assertEqual(git('show',':other'),b'foreign\n');self.assertEqual(git('show',commit+':other'),b'old\n')
   self.assertEqual(set(git('diff','--cached','--name-only').decode().splitlines()),{'table.md','other'})
   self.assertEqual(git('show',commit+':data.csv'),b'count\n1\n')

 def test_missing_owned_row_refuses_without_commit_or_index_change(self):
  with tempfile.TemporaryDirectory(prefix='wk-owned-git-')as d:
   r=Path(d)
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control');(r/'table.md').write_text('| RT | old |\n');git('add','--','table.md');git('commit','-m','initial')
   before=git('rev-parse','HEAD');index=(r/'.git/index').read_bytes()
   with self.assertRaises(ValueError):commit_selected(r,[],{'table.md':('| WK |','| WK | new |')},'WK: must refuse')
   self.assertEqual(git('rev-parse','HEAD'),before);self.assertEqual((r/'.git/index').read_bytes(),index)
   self.assertFalse((r/'.git/index.lock').exists())

 def test_paginated_extract_addition_and_retirement_are_explicit(self):
  with tempfile.TemporaryDirectory(prefix='wk-owned-git-')as d:
   r=Path(d)
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control');(r/'jobs.csv').write_text('count\n0\n');git('add','--','jobs.csv');git('commit','-m','initial')
   (r/'jobs.csv').unlink();(r/'jobs-01.csv').write_text('count\n1\n')
   commit=commit_selected(r,['jobs.csv','jobs-01.csv'],{},'WK: checked pagination')
   self.assertEqual(git('ls-tree','--name-only',commit),b'jobs-01.csv\n')
   self.assertEqual(git('status','--porcelain'),b'')

 def test_push_clears_stale_owned_hashes_and_preserves_newer_whole_status(self):
  import publication
  with tempfile.TemporaryDirectory(prefix='wk-owned-push-')as d:
   base=Path(d);r=base/'repository';r.mkdir();remote=base/'origin.git'
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control')
   for name in ['table.md','status.md']:(r/name).write_text('| WK | old |\n| RT | old |\n')
   (r/'data.csv').write_text('count\n0\n');git('add','--','table.md','status.md','data.csv');git('commit','-m','initial');git('init','--bare',str(remote));git('remote','add','origin',str(remote));git('push','-u','origin','main')
   state=r/'.build/wk-whole-kernel/publication.json';state.parent.mkdir(parents=True);state.write_text(json.dumps(dict(last=0,notes=[],paths={n:publication.digest((r/n).read_bytes())for n in ['table.md','status.md','data.csv']})))
   (r/'table.md').write_text('| WK | new |\n| RT | foreign |\n');(r/'status.md').write_text('| WK | new |\n| RT | newer WK status data |\n');(r/'data.csv').write_text('count\n1\n')
   with patch.object(publication,'INTERVAL',0):commit=publish(r,['data.csv'],{n:('| WK |','| WK | new |')for n in ['table.md','status.md']},'local checked control',pending_whole_files=('status.md',))
   queued=json.loads(state.read_text());self.assertEqual(queued['paths'],{'status.md':publication.digest((r/'status.md').read_bytes())})
   self.assertEqual(git('show','origin/main:table.md'),b'| WK | new |\n| RT | old |\n');self.assertEqual(git('rev-parse','origin/main').decode().strip(),commit)

if __name__=='__main__':unittest.main()
