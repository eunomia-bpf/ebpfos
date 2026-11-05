"""Real local-Git controls for the observed concurrent shared-row trap."""
from pathlib import Path
import difflib,fcntl,json,subprocess,tempfile,unittest
from unittest.mock import patch
from owned_rows import commit_selected,publish

class OwnedRowTests(unittest.TestCase):




 def test_gitlink_updates_the_index_and_preserves_foreign_stage(self):
  with tempfile.TemporaryDirectory(prefix='wk-owned-gitlink-')as directory:
   root=Path(directory);child=root/'kernel';child.mkdir()
   def git(where,*args):return subprocess.check_output(['git',*args],cwd=where,stderr=subprocess.DEVNULL)
   for repo in [root,child]:
    git(repo,'init','-b','main');git(repo,'config','user.email','test@example.invalid');git(repo,'config','user.name','control')
   (child/'source').write_text('before');git(child,'add','--','source');git(child,'commit','-m','initial kernel')
   (root/'foreign').write_text('before');git(root,'add','--','kernel','foreign');git(root,'commit','-m','initial parent')
   (child/'source').write_text('after');git(child,'add','--','source');git(child,'commit','-m','kernel step')
   expected=git(child,'rev-parse','HEAD').strip()
   (child/'source').write_text('foreign kernel work')
   (root/'foreign').write_text('staged');git(root,'add','--','foreign');(root/'foreign').write_text('working')
   commit_selected(root,['kernel'],{},'WK: gitlink control')
   self.assertEqual(git(root,'rev-parse','HEAD:kernel').strip(),expected)
   self.assertEqual(git(root,'rev-parse',':kernel').strip(),expected)
   self.assertEqual(git(root,'diff','--cached','--name-only'),b'foreign\n')
   self.assertEqual(git(root,'show',':foreign'),b'staged');self.assertEqual((root/'foreign').read_text(),'working')
   self.assertEqual((child/'source').read_text(),'foreign kernel work')
   self.assertFalse((root/'.git/index.lock').exists())
