"""Real local-Git controls for the observed concurrent shared-row trap."""
from pathlib import Path
import difflib,fcntl,json,subprocess,tempfile,unittest
from unittest.mock import patch
from owned_rows import commit_selected,publish
from publication import integrate_remote

class OwnedRowTests(unittest.TestCase):




 def test_gitlink_updates_the_index_and_preserves_foreign_stage(self):
  with tempfile.TemporaryDirectory(prefix='wk-owned-gitlink-')as directory:
   root=Path(directory);child=root/'kernel';child.mkdir()
   for repo in [root,child]:
    subprocess.check_output(['git', *('init', '-b', 'main')], cwd=repo, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('config', 'user.email', 'test@example.invalid')], cwd=repo, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('config', 'user.name', 'control')], cwd=repo, stderr=subprocess.DEVNULL)
   (child/'source').write_text('before');subprocess.check_output(['git', *('add', '--', 'source')], cwd=child, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('commit', '-m', 'initial kernel')], cwd=child, stderr=subprocess.DEVNULL)
   (root/'foreign').write_text('before');subprocess.check_output(['git', *('add', '--', 'kernel', 'foreign')], cwd=root, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('commit', '-m', 'initial parent')], cwd=root, stderr=subprocess.DEVNULL)
   (child/'source').write_text('after');subprocess.check_output(['git', *('add', '--', 'source')], cwd=child, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('commit', '-m', 'kernel step')], cwd=child, stderr=subprocess.DEVNULL)
   expected=subprocess.check_output(['git', *('rev-parse', 'HEAD')], cwd=child, stderr=subprocess.DEVNULL).strip()
   (child/'source').write_text('foreign kernel work')
   (root/'foreign').write_text('staged');subprocess.check_output(['git', *('add', '--', 'foreign')], cwd=root, stderr=subprocess.DEVNULL);(root/'foreign').write_text('working')
   evidence=root/'evidence';(evidence/'nested').mkdir(parents=True)
   (evidence/'receipt.json').write_text('recorded receipt\n')
   (evidence/'nested/raw log').write_text('retained output\n')
   commit_selected(root,['kernel','evidence'],{},'WK: gitlink and directory control')
   self.assertEqual(subprocess.check_output(['git', *('rev-parse', 'HEAD:kernel')], cwd=root, stderr=subprocess.DEVNULL).strip(),expected)
   self.assertEqual(subprocess.check_output(['git', *('rev-parse', ':kernel')], cwd=root, stderr=subprocess.DEVNULL).strip(),expected)
   self.assertEqual(subprocess.check_output(['git', *('ls-files', '--', 'evidence')], cwd=root, stderr=subprocess.DEVNULL),b'evidence/nested/raw log\nevidence/receipt.json\n')
   self.assertEqual(subprocess.check_output(['git', *('show', ':evidence/nested/raw log')], cwd=root, stderr=subprocess.DEVNULL),b'retained output\n')
   self.assertEqual(subprocess.check_output(['git', *('show', 'HEAD:evidence/receipt.json')], cwd=root, stderr=subprocess.DEVNULL),b'recorded receipt\n')
   self.assertEqual(subprocess.check_output(['git', *('diff', '--cached', '--name-only')], cwd=root, stderr=subprocess.DEVNULL),b'foreign\n')
   self.assertEqual(subprocess.check_output(['git', *('show', ':foreign')], cwd=root, stderr=subprocess.DEVNULL),b'staged');self.assertEqual((root/'foreign').read_text(),'working')
   self.assertEqual((child/'source').read_text(),'foreign kernel work')
   self.assertFalse((root/'.git/index.lock').exists())
   # Keep the running-image checkout at its old commit while incoming
   # parent pins advance twice. A submodule checkout is not an unstaged
   # parent gitlink edit to merge back into upstream's newer pin.
   def git(repo,*args,data=None):
    return subprocess.check_output(['git',*args],cwd=repo,input=data,stderr=subprocess.DEVNULL).strip()
   git(root,'config','submodule.recurse','true')
   child_tree=git(child,'rev-parse','HEAD^{tree}');pinned=expected
   for step in (1,2):
    incoming_child=git(child,'commit-tree',child_tree.decode(),'-p',pinned.decode(),
                       '-m',f'incoming kernel {step}')
    entries=git(root,'ls-tree','HEAD').splitlines()
    entries=[b'160000 commit '+incoming_child+b'\tkernel'
             if row.endswith(b'\tkernel') else row for row in entries]
    contents=f'incoming ordinary file {step}'.encode()
    blob=git(root,'hash-object','-w','--stdin',data=contents)
    entries.append(b'100644 blob '+blob+f'\tclean{step}'.encode())
    tree=git(root,'mktree',data=b'\n'.join(entries)+b'\n')
    remote=git(root,'commit-tree',tree.decode(),'-p',git(root,'rev-parse','HEAD').decode(),
               '-m',f'incoming parent {step}')
    integrate_remote(root,remote.decode())
    self.assertEqual(git(root,'rev-parse','HEAD:kernel'),incoming_child)
    self.assertEqual(git(root,'rev-parse',':kernel'),incoming_child)
    self.assertEqual(git(child,'rev-parse','HEAD'),expected)
    self.assertEqual((child/'source').read_text(),'foreign kernel work')
    self.assertEqual(git(root,'show',':foreign'),b'staged')
    self.assertEqual((root/'foreign').read_text(),'working')
    self.assertEqual((root/f'clean{step}').read_bytes(),contents)
    self.assertFalse((root/'.git/index.lock').exists())
    pinned=incoming_child

   # Incoming additions can already exist as another publisher's untracked
   # file. Adopt identical bytes without rewriting them; preserve a distinct
   # local draft and both tracked draft layers on Git's add/add refusal.
   unrelated=root/'still-untracked';unrelated.write_text('unrelated draft\n')
   for name,local,incoming,local_mode,incoming_mode in [
       ('concurrent-input',b'incoming source\n',b'incoming source\n',0o644,0o644),
       ('mode-input',b'same source\n',b'same source\n',0o644,0o755),
       ('executable-input',b'same executable\n',b'same executable\n',0o755,0o644),
       ('draft-input',b'local unfinished\n',b'remote source\n',0o644,0o644)]:
    candidate=root/name;candidate.write_bytes(local);candidate.chmod(local_mode);before=candidate.stat()
    parent=git(root,'rev-parse','HEAD');index=(root/'.git/index').read_bytes()
    entries=git(root,'ls-tree','HEAD').splitlines()
    blob=git(root,'hash-object','-w','--stdin',data=incoming)
    entries.append(f'{0o100000 | incoming_mode:o} blob '.encode()+blob+b'\t'+name.encode())
    tree=git(root,'mktree',data=b'\n'.join(entries)+b'\n')
    remote=git(root,'commit-tree',tree.decode(),'-p',parent.decode(),'-m','incoming addition')
    if local==incoming:
     integrate_remote(root,remote.decode())
     self.assertEqual(git(root,'rev-parse','HEAD'),remote)
     self.assertEqual(git(root,'show',':'+name),incoming.strip())
     self.assertTrue(git(root,'ls-files','-s','--',name).startswith(
         f'{0o100000 | incoming_mode:o} '.encode()))
    else:
     with self.assertRaises(RuntimeError):integrate_remote(root,remote.decode())
     self.assertEqual(git(root,'rev-parse','HEAD'),parent)
     self.assertEqual((root/'.git/index').read_bytes(),index)
    self.assertEqual(candidate.read_bytes(),local)
    self.assertEqual(candidate.stat().st_mode & 0o777,local_mode)
    self.assertEqual((candidate.stat().st_ino,candidate.stat().st_mtime_ns),
                     (before.st_ino,before.st_mtime_ns))
    self.assertEqual(git(root,'show',':foreign'),b'staged')
    self.assertEqual((root/'foreign').read_text(),'working')
    self.assertEqual(unrelated.read_text(),'unrelated draft\n')
    self.assertEqual(git(root,'ls-files','--','still-untracked'),b'')
    self.assertFalse((root/'.git/index.lock').exists())

   # Publication commits actual current rows despite a stale queued snapshot,
   # preserving unrelated staged and working edits through real Git.
   import publication
   path=publication.state_path(root);path.parent.mkdir(parents=True,exist_ok=True)
   observed=root/'observed.csv';observed.write_text('value \n')
   state=dict(paths={'observed.csv':'older selection\n'})
   with patch.object(publication,'_push'):
    self.assertTrue(publication._flush(root,path,state,0))
   self.assertEqual(git(root,'show','HEAD:observed.csv'),b'value')
   self.assertEqual(state['committed']['paths']['observed.csv'],'value \n')
   self.assertEqual(git(root,'show',':foreign'),b'staged')
   self.assertEqual((root/'foreign').read_text(),'working')
   with patch.object(publication,'_flush',return_value=False),patch.object(publication,'published',return_value=False):
    self.assertFalse(publication.submit_locked(root,path,[],removed=['observed.csv']))
   self.assertEqual(json.loads(path.read_text())['paths']['observed.csv'],'value \n')
   self.assertEqual(observed.read_text(),'value \n')

   self.assertEqual(publication.contents(__import__('owned_rows').replace_row(b'item,1\nitem,2\n','item,','item,3')), 'item,3\nitem,3\n')
   self.assertEqual(__import__('owned_rows').replace_row(b'other,1\n','item,','item,3'),b'other,1\nitem,3\n')
   self.assertEqual(__import__('owned_rows').replace_row(b'item,1\n','item,','other,2\nextra,3'),b'other,2\nextra,3\n')

   # The command forwards the requested paths even if the old expected
   # snapshot differs; actual publishing remains covered by real Git above.
   import gzip,sys
   from tools.eval.whole_image import publish_step
   request=root/'selection.json.gz';receipt=root/'selection-receipt.json.gz'
   request.write_bytes(gzip.compress(json.dumps(dict(expected={'observed.csv':'older'},paths=['observed.csv'],row_edits={},note='WK: observed values')).encode()))
   with patch.object(publish_step,'ROOT',root),patch.object(sys,'argv',['publish-step','--selection',str(request),'--receipt',str(receipt)]),patch('owned_rows._publish_reserved',return_value=git(root,'rev-parse','HEAD').decode()) as selected:
    publish_step.main()
   self.assertEqual(selected.call_args.args[1],['observed.csv'])
   self.assertTrue(json.loads(gzip.decompress(receipt.read_bytes()))['pushed'])

   # Retained raw records leave the published index without deleting bytes
   # or consuming another writer's distinct staged and working layers.
   before=observed.read_bytes()
   commit_selected(root,[],{},'ORG: retained record control',removed_paths=['observed.csv'])
   self.assertEqual(git(root,'ls-files','--','observed.csv'),b'')
   self.assertEqual(observed.read_bytes(),before)
   self.assertEqual(git(root,'show',':foreign'),b'staged')
   self.assertEqual((root/'foreign').read_text(),'working')
