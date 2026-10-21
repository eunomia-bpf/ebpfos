"""Keep all-stage reruns honest when an observed frontier refuses."""
import gzip,importlib.util,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('wk_evaluation_command',Path(__file__).with_name('run-wk.py'))
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)

class RerunFailureTests(unittest.TestCase):
 def exercise(self,keep):
  with tempfile.TemporaryDirectory()as directory:
   out=Path(directory)/'run';invoked=[]
   def execute(argv,**kwargs):
    invoked.append(argv);return subprocess.CompletedProcess(argv,1 if len(invoked)==1 else 0)
   argv=['run-wk.py','--out',str(out),'--compiler',str(Path(directory)/'compiler')]+(['--keep-going']if keep else[])
   with patch.object(sys,'argv',argv),patch.object(runner.subprocess,'run',side_effect=execute):
    with self.assertRaises(SystemExit)as error:runner.main()
   self.assertEqual(error.exception.code,1)
   receipt=json.loads(gzip.decompress((out/'orchestration.json.gz').read_bytes()))
   self.assertEqual(len(receipt),len(invoked));self.assertEqual(receipt[0]['returncode'],1)
   if keep:
    self.assertGreater(len(invoked),1);self.assertEqual(receipt[-1]['returncode'],0)
   else:self.assertEqual(len(invoked),1)
 def test_default_stops_and_records_first_failure(self):self.exercise(False)
 def test_keep_going_attempts_later_stages_and_still_fails(self):self.exercise(True)

if __name__=='__main__':unittest.main()
