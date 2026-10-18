"""Counterfactual controls over one retained real named-session cohort."""
import csv,shutil,tempfile,unittest
from pathlib import Path
from runtime.named_cohort import checked_tables,rows,write
SOURCE=Path(__file__).resolve().parents[1]/'experiments/p-asm-files/binding-next-20261018/live'
class NamedCohort(unittest.TestCase):
 def test_current_catalog_fields_survive_extraction(self):
  source=SOURCE.parent.parent/'source-prototypes-20261018/live'
  functions,metrics=checked_tables(source)
  self.assertEqual(metrics['normal_restored'],len(functions))
  data=rows(source/'named-outcomes.csv')
  self.assertIn('candidate',data[0])
  with tempfile.TemporaryDirectory()as temporary:
   path=Path(temporary)/'outcomes.csv'
   write(path,data,['command','function','reason','stage','errno','applied'])
   self.assertEqual(rows(path),data)
 def test_real_shared_session(self):
  functions,metrics=checked_tables(SOURCE)
  self.assertGreater(len(functions),0)
  self.assertEqual(metrics['normal_restored'],len(functions))
  self.assertEqual(metrics['forced_failure_guests'],0)
 def test_false_receipts_are_rejected(self):
  def command_error(data):data[0]['errno']='-22'
  def wrong_active(data):data[0]['active']='[]'
  def wrong_workload(data):data[-1]['sha256']='different'
  def wrong_jump(data):next(r for r in data if int(r['target']))['word0']='0'
  def missing_restore(data):
   name=next(r['function']for r in data if int(r['target']))
   data[:]=[r for r in data if r['function']!=name or int(r['target'])]
  def invalid_load(data):next(r for r in data if r['applied']in {'True','true','1'})['errno']='-22'
  def false_calls(data):data[0]['execution_hits']=str(int(data[0]['execution_hits'])+1)if data[0]['execution_hits'].isdigit()else'1'
  for filename,change in [('named-commands.csv',command_error),('named-commands.csv',wrong_active),('named-workload.csv',wrong_workload),('entry-bytes.csv',wrong_jump),('entry-bytes.csv',missing_restore),('named-outcomes.csv',invalid_load),('functions.csv',false_calls)]:
   with self.subTest(mutation=change.__name__),tempfile.TemporaryDirectory()as temporary:
    out=Path(temporary)/'data';shutil.copytree(SOURCE,out)
    file=out/filename;data=rows(file);change(data);write(file,data)
    with self.assertRaises(AssertionError):checked_tables(out)
if __name__=='__main__':unittest.main()
