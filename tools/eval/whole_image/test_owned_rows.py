"""Real local-Git controls for the observed concurrent shared-row trap."""
from pathlib import Path
import difflib,fcntl,json,subprocess,tempfile,unittest
from unittest.mock import patch
from owned_rows import commit_selected,publish

class OwnedRowTests(unittest.TestCase):
 def test_foreign_rename_keeps_both_paths_out_of_owned_commit(self):
  with tempfile.TemporaryDirectory(prefix='p-owned-rename-')as directory:
   root=Path(directory)
   def git(*args):return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control')
   for name in ['owned','old']:(root/name).write_text(name)
   git('add','--','owned','old');git('commit','-m','initial');git('mv','old','new')
   (root/'owned').write_text('changed');commit_selected(root,['owned'],{},'P: foreign rename control')
   self.assertEqual(git('show','HEAD:old'),b'old');self.assertEqual(git('show',':new'),b'old')
   self.assertEqual(git('ls-tree','--name-only','HEAD','--','new'),b'')
   self.assertEqual(git('ls-files','--','old'),b'');self.assertEqual((root/'new').read_text(),'old')

 def test_already_staged_owned_edit_preserves_adjacent_foreign_deletion(self):
  with tempfile.TemporaryDirectory(prefix='p-owned-adjacent-')as directory:
   root=Path(directory)
   def git(*args):return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control')
   path=root/'test.py';path.write_text('old_method\n\nmain\n');git('add','--','test.py');git('commit','-m','initial')
   path.write_text('new_method\n\nmain\n');patch=git('diff','--','test.py')
   path.write_text('new_method\n');git('add','--','test.py')
   commit_selected(root,[],{},'P: adjacent index control',patch_edits={'test.py':patch},preserved_patch_edits={'test.py':b''})
   self.assertEqual(git('show','HEAD:test.py'),b'new_method\n\nmain\n')
   self.assertEqual(git('show',':test.py'),b'new_method\n');self.assertEqual(path.read_text(),'new_method\n')

 def test_gitfile_uses_the_actual_index_and_preserves_foreign_stage(self):
  with tempfile.TemporaryDirectory(prefix='p-owned-gitfile-')as directory:
   root=Path(directory)/'checkout';storage=Path(directory)/'storage';root.mkdir()
   def git(*args):return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.DEVNULL)
   git('init','-b','main','--separate-git-dir',str(storage));git('config','user.email','test@example.invalid');git('config','user.name','control')
   for name in ['owned','foreign']:(root/name).write_text('before')
   git('add','--','owned','foreign');git('commit','-m','initial')
   (root/'foreign').write_text('staged');git('add','--','foreign');(root/'foreign').write_text('working')
   (root/'owned').write_text('after');commit_selected(root,['owned'],{},'P: gitfile control')
   self.assertEqual(git('show','HEAD:owned'),b'after');self.assertEqual(git('show','HEAD:foreign'),b'before')
   self.assertEqual(git('show',':foreign'),b'staged');self.assertEqual((root/'foreign').read_text(),'working')
   self.assertFalse((storage/'index.lock').exists())
   from publication import index_ready
   (storage/'index.lock').write_text('active')
   with self.assertRaisesRegex(RuntimeError,'Git index lock is active'):
    index_ready(root,gitdir=storage)
   (storage/'index.lock').unlink()


 def test_two_owned_rows_preserve_adjacent_committed_staged_and_working_rows(self):
  with tempfile.TemporaryDirectory(prefix='wk-owned-adjacent-')as d:
   r=Path(d)
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control')
   old='| WK census | old |\n| RT | old |\n| WK study | old |\n'
   (r/'table.md').write_text(old);git('add','--','table.md');git('commit','-m','initial')
   (r/'table.md').write_text(old.replace('| RT | old |','| RT | committed |'));git('add','--','table.md');git('commit','-m','foreign')
   (r/'table.md').write_text(old.replace('| RT | old |','| RT | staged |'));git('add','--','table.md')
   working=old.replace('| RT | old |','| RT | working |');(r/'table.md').write_text(working)
   edits=[('| WK census |','| WK census | new |'),('| WK study |','| WK study | new |')]
   commit=commit_selected(r,[],{'table.md':edits},'WK: two rows')
   self.assertEqual(git('show',commit+':table.md'),old.replace('old','new').replace('| RT | new |','| RT | committed |').encode())
   self.assertEqual(git('show',':table.md'),old.replace('old','new').replace('| RT | new |','| RT | staged |').encode())
   self.assertEqual((r/'table.md').read_text(),working)

 def test_failed_index_copy_cleans_own_temporary_and_preserves_shared_index(self):
  with tempfile.TemporaryDirectory(prefix='wk-owned-full-disk-')as d:
   r=Path(d)
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control');(r/'data.csv').write_text('count\n0\n');git('add','--','data.csv');git('commit','-m','initial')
   before=git('rev-parse','HEAD');index=(r/'.git/index').read_bytes()
   def failed_copy(source,destination):
    Path(destination).write_bytes(Path(source).read_bytes()[:3]);raise OSError(28,'No space left on device')
   with patch('owned_rows.shutil.copy2',side_effect=failed_copy),self.assertRaises(OSError):commit_selected(r,['data.csv'],{},'must refuse')
   self.assertEqual(git('rev-parse','HEAD'),before);self.assertEqual((r/'.git/index').read_bytes(),index)
   self.assertFalse((r/'.git/index.lock').exists());self.assertEqual(list((r/'.git').glob('wk-*')),[])

 def test_owned_phase_coalesces_checked_census_and_whole_status_preserving_foreign_rows(self):
  import publication
  with tempfile.TemporaryDirectory(prefix='wk-owned-coalesce-')as d:
   r=Path(d)/'repository';r.mkdir();remote=Path(d)/'origin.git'
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control')
   for name in ['shared.md','status.md']:(r/name).write_text('| WK | old |\n| RT | old |\n')
   (r/'census.csv').write_text('count\n0\n');git('add','--','shared.md','status.md','census.csv');git('commit','-m','initial');git('init','--bare',str(remote));git('remote','add','origin',str(remote));git('push','-u','origin','main')
   (r/'shared.md').write_text('| WK | new |\n| RT | staged |\n');git('add','--','shared.md');(r/'shared.md').write_text('| WK | new |\n| RT | working |\n')
   (r/'status.md').write_text('| WK | new |\ncurrent census:64\n');(r/'census.csv').write_text('count\n64\n')
   state=r/'.build/wk-whole-kernel/publication.json';state.parent.mkdir(parents=True);state.write_text(json.dumps(dict(last=0,notes=['census advanced'],paths={n:publication.digest((r/n).read_bytes())for n in ['shared.md','status.md','census.csv']})))
   with patch.object(publication,'INTERVAL',0):commit=publish(r,[],{n:('| WK |','| WK | new |')for n in ['shared.md','status.md']},'owned step',pending_whole_files=('status.md',),coalesce_pending=True)
   self.assertEqual(git('show','origin/main:census.csv'),b'count\n64\n');self.assertEqual(git('show','origin/main:status.md'),(r/'status.md').read_bytes());self.assertEqual(git('show','origin/main:shared.md'),b'| WK | new |\n| RT | old |\n')
   self.assertEqual(git('show',':shared.md'),b'| WK | new |\n| RT | staged |\n');self.assertEqual((r/'shared.md').read_bytes(),b'| WK | new |\n| RT | working |\n');self.assertEqual(json.loads(state.read_text())['paths'],{});self.assertEqual(json.loads(state.read_text())['notes'],[])

 def test_stale_queued_extract_refuses_before_coalesced_commit(self):
  import publication
  with tempfile.TemporaryDirectory(prefix='wk-owned-stale-')as d:
   r=Path(d)
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control');(r/'census.csv').write_text('count\n0\n');git('add','--','census.csv');git('commit','-m','initial');before=git('rev-parse','HEAD')
   state=r/'.build/wk-whole-kernel/publication.json';state.parent.mkdir(parents=True);state.write_text(json.dumps(dict(last=0,paths={'census.csv':publication.digest((r/'census.csv').read_bytes())})));(r/'census.csv').write_text('count\n64\n')
   with patch.object(publication,'INTERVAL',0),self.assertRaisesRegex(RuntimeError,'changed before coalescing'):publish(r,[],{},'must refuse',coalesce_pending=True)
   self.assertEqual(git('rev-parse','HEAD'),before);self.assertFalse((r/'.git/index.lock').exists())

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

 def test_owned_multiline_patch_merges_committed_staged_and_working_foreign_text(self):
  with tempfile.TemporaryDirectory(prefix='wk-owned-patch-')as d:
   r=Path(d)
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control')
   old='heading\n\na\nb\nc\nd\ne\nf\nforeign-old\n';new=old.replace('heading\n','heading\nWK first\nWK second\n')
   (r/'lesson.md').write_text(old);git('add','--','lesson.md');git('commit','-m','initial')
   a=git('rev-parse','HEAD:lesson.md').decode().strip();b=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=r,input=new.encode()).decode().strip()
   patch_bytes=('diff --git a/lesson.md b/lesson.md\nindex '+a+'..'+b+' 100644\n'+''.join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/lesson.md',tofile='b/lesson.md'))).encode()
   (r/'lesson.md').write_text(old.replace('foreign-old','foreign-committed'));git('add','--','lesson.md');git('commit','-m','foreign committed')
   (r/'lesson.md').write_text((r/'lesson.md').read_text()+'foreign-staged\n');git('add','--','lesson.md');(r/'lesson.md').write_text((r/'lesson.md').read_text()+'foreign-working\n');working=(r/'lesson.md').read_bytes()
   commit=commit_selected(r,[],{},'WK: owned multiline',patch_edits={'lesson.md':patch_bytes})
   expected=new.replace('foreign-old','foreign-committed').encode();self.assertEqual(git('show',commit+':lesson.md'),expected);self.assertEqual(git('show',':lesson.md'),expected+b'foreign-staged\n');self.assertEqual((r/'lesson.md').read_bytes(),working)

 def test_regular_watcher_defers_to_live_owned_publisher_then_resumes(self):
  import publication
  with tempfile.TemporaryDirectory(prefix='wk-owned-priority-')as d:
   r=Path(d)/'repository';r.mkdir();remote=Path(d)/'origin.git'
   def git(*args):return subprocess.check_output(['git',*args],cwd=r,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control');(r/'data.csv').write_text('count\n0\n');git('add','--','data.csv');git('commit','-m','initial');git('init','--bare',str(remote));git('remote','add','origin',str(remote));git('push','-u','origin','main');before=git('rev-parse','HEAD');(r/'data.csv').write_text('count\n1\n')
   directory=r/'.build/wk-whole-kernel';directory.mkdir(parents=True)
   with (directory/'publication-owned.lock').open('a')as owner:
    fcntl.flock(owner,fcntl.LOCK_EX)
    with patch.object(publication,'INTERVAL',0):publication.submit(r,['data.csv'])
    self.assertEqual(git('rev-parse','HEAD'),before)
   with patch.object(publication,'INTERVAL',0):publication.submit(r,['data.csv'])
   self.assertEqual(git('show','origin/main:data.csv'),b'count\n1\n')
