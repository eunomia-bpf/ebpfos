"""Actual Git readbacks must include nested CSVs before raw deletion."""
from pathlib import Path
import subprocess,tempfile,unittest
from retire_eval_raw import pushed_extracts

class RecursiveExtractTests(unittest.TestCase):
 def test_nested_extract_is_checked_and_unpushed_change_refuses(self):
  with tempfile.TemporaryDirectory(prefix='wk-recursive-data-')as d:
   root=Path(d);out=root/'study';(out/'nested').mkdir(parents=True)
   def git(*args):return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.DEVNULL)
   git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','control')
   (out/'analysis.md').write_text('diagnostic\n');(out/'nested/key.csv').write_text('count\n1\n');git('add','--','study/analysis.md','study/nested/key.csv');git('commit','-m','initial');git('update-ref','refs/remotes/origin/main','HEAD')
   self.assertEqual(pushed_extracts(root,out),{'study/analysis.md','study/nested/key.csv'})
   (out/'nested/key.csv').write_text('count\n2\n')
   with self.assertRaises(AssertionError):pushed_extracts(root,out)

if __name__=='__main__':unittest.main()
