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
    subprocess.check_output(['git', *('init', '-b', 'main')], cwd=repo, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('config', 'user.email', 'test@example.invalid')], cwd=repo, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('config', 'user.name', 'control')], cwd=repo, stderr=subprocess.DEVNULL)
   (child/'source').write_text('before');subprocess.check_output(['git', *('add', '--', 'source')], cwd=child, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('commit', '-m', 'initial kernel')], cwd=child, stderr=subprocess.DEVNULL)
   (root/'foreign').write_text('before');subprocess.check_output(['git', *('add', '--', 'kernel', 'foreign')], cwd=root, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('commit', '-m', 'initial parent')], cwd=root, stderr=subprocess.DEVNULL)
   (child/'source').write_text('after');subprocess.check_output(['git', *('add', '--', 'source')], cwd=child, stderr=subprocess.DEVNULL);subprocess.check_output(['git', *('commit', '-m', 'kernel step')], cwd=child, stderr=subprocess.DEVNULL)
   expected=subprocess.check_output(['git', *('rev-parse', 'HEAD')], cwd=child, stderr=subprocess.DEVNULL).strip()
   (child/'source').write_text('foreign kernel work')
   (root/'foreign').write_text('staged');subprocess.check_output(['git', *('add', '--', 'foreign')], cwd=root, stderr=subprocess.DEVNULL);(root/'foreign').write_text('working')
   commit_selected(root,['kernel'],{},'WK: gitlink control')
   self.assertEqual(subprocess.check_output(['git', *('rev-parse', 'HEAD:kernel')], cwd=root, stderr=subprocess.DEVNULL).strip(),expected)
   self.assertEqual(subprocess.check_output(['git', *('rev-parse', ':kernel')], cwd=root, stderr=subprocess.DEVNULL).strip(),expected)
   self.assertEqual(subprocess.check_output(['git', *('diff', '--cached', '--name-only')], cwd=root, stderr=subprocess.DEVNULL),b'foreign\n')
   self.assertEqual(subprocess.check_output(['git', *('show', ':foreign')], cwd=root, stderr=subprocess.DEVNULL),b'staged');self.assertEqual((root/'foreign').read_text(),'working')
   self.assertEqual((child/'source').read_text(),'foreign kernel work')
   self.assertFalse((root/'.git/index.lock').exists())
