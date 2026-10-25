"""A reused output directory cannot overwrite a previous guest's evidence."""
import gzip,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from runtime.link.pipeline import run_plan
class RunOutputOwnership(unittest.TestCase):
 def invoke(self,root):
  plan=root/'plan.json';plan.write_text(json.dumps(dict(files={},sessions=[])))
  return ['--plan',str(plan),'--work',str(root/'work'),'--out',str(root/'output')]
 def test_existing_export_stops_before_staging_or_guest(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);out=root/'output';out.mkdir();export=out/'native-output.tar.gz';payload=gzip.compress(b'previous complete guest export');export.write_bytes(payload)
   with patch('runtime.link.catalogs.stage_sessions')as stage:
    with self.assertRaisesRegex(FileExistsError,'already contains evidence'):run_plan(self.invoke(root))
   stage.assert_not_called();self.assertEqual(export.read_bytes(),payload);self.assertFalse((root/'work').exists());self.assertEqual(list(out.iterdir()),[export])
 def test_new_and_precreated_empty_outputs_reach_staging(self):
  for precreated in [False,True]:
   with self.subTest(precreated=precreated),tempfile.TemporaryDirectory()as temporary:
    root=Path(temporary)
    if precreated:(root/'output').mkdir()
    with patch('runtime.link.catalogs.stage_sessions',side_effect=RuntimeError('stop before guest'))as stage:
     with self.assertRaisesRegex(RuntimeError,'stop before guest'):run_plan(self.invoke(root))
    stage.assert_called_once();self.assertTrue((root/'work').is_dir());self.assertEqual(list((root/'output').iterdir()),[])
if __name__=='__main__':unittest.main()
