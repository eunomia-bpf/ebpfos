"""Cold native-output transport and differential receipt controls."""
import gzip,json,tempfile,unittest
from pathlib import Path
from runtime.link.pipeline import packed,stage_native_oracles
from runtime.link.transactions import check_replies
class NativeOracle(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  self.work=self.root/'work';self.work.mkdir();self.out=self.root/'out';self.files={}
  packed(self.out/'native/launch.rc.gz',b'0\n');packed(self.out/'native/answer.gz',b'native\0bytes\n')
  self.command=dict(op='exec',argv=['client'],native_stdout='answer')
 def stage(self):
  (self.work/'commands-0.jsonl').write_text(json.dumps(self.command)+'\n')
  stage_native_oracles(self.work,self.out,self.files,[{}])
 def test_actual_native_bytes_and_exported_requests(self):
  self.stage();command=json.loads((self.work/'commands-0.jsonl').read_text())
  self.assertNotIn('native_stdout',command);self.assertEqual(command['expected_stdout'],'/native-oracle-0-0')
  self.assertEqual(self.files['native-oracle-0-0'].read_bytes(),b'native\0bytes\n')
  self.assertEqual(gzip.decompress((self.out/'session-0-requests.jsonl.gz').read_bytes()),(self.work/'commands-0.jsonl').read_bytes())
 def test_failed_native_run_cannot_supply_oracle(self):
  packed(self.out/'native/launch.rc.gz',b'1\n')
  with self.assertRaisesRegex(RuntimeError,'native oracle launch failed'):self.stage()
 def test_missing_reference_cannot_supply_oracle(self):
  self.command['native_stdout']='absent'
  with self.assertRaises(FileNotFoundError):self.stage()
 def test_ambiguous_or_background_oracle_refuses(self):
  for update in [dict(op='spawn'),dict(expected_stdout='/other'),dict(native_stdout='../escape')]:
   original=dict(self.command);self.command.update(update)
   with self.assertRaises(ValueError):self.stage()
   self.command=original
 def test_false_success_or_missing_differential_rejected(self):
  command=dict(op='exec',expected_stdout='/oracle')
  reply=dict(op='exec',errno=0,pid=42,children_drained=True)
  with self.assertRaisesRegex(RuntimeError,'missing completed'):check_replies([command],[reply],scope='task')
  reply['differential']=dict(checked=True,equal=False)
  with self.assertRaisesRegex(RuntimeError,'mismatched workload'):check_replies([command],[reply],scope='task')
 def test_output_mismatch_requires_successful_process_and_failed_comparison(self):
  command=dict(op='exec',expected_stdout='/oracle',expect_errno=-74)
  reply=dict(op='exec',errno=-74,pid=42,children_drained=True,workload_errno=0,differential=dict(checked=True,equal=False))
  check_replies([command],[reply],scope='task')
  for field,value in [('workload_errno',-10),('differential',dict(checked=True,equal=True))]:
   altered=dict(reply);altered[field]=value
   with self.assertRaisesRegex(RuntimeError,'invalid output-only'):check_replies([command],[altered],scope='task')
class ActualOracleReceipts(unittest.TestCase):
 def test_wrong_exported_oracle_cannot_replay_a_mismatch_receipt(self):
  import csv
  from runtime.link.pipeline import check_plan
  source=Path(__file__).resolve().parents[2]/'experiments/rt-live/file-oracle-20261019-01-data'
  with(source/'application/commands.csv').open()as stream:records=list(csv.DictReader(stream))
  with(source/'oracles.csv').open()as stream:oracles=list(csv.DictReader(stream))
  with tempfile.TemporaryDirectory()as tmp:
   target=Path(tmp);plan=dict(sessions=[dict(scope='task'),dict(scope='task')])
   for arm in ['native','compiled']:packed(target/arm/'launch.rc.gz',b'0\n')
   for session in range(2):
    sequence=[r for r in records if r['run']=='mismatch'and int(r['session'])==session]
    packed(target/f'session-{session}-requests.jsonl.gz',('\n'.join(r['request']for r in sequence)+'\n').encode())
    packed(target/f'compiled/session-{session}/commands.jsonl.gz',('\n'.join(r['reply']for r in sequence)+'\n').encode())
    packed(target/f'compiled/session-{session}/rc.gz',b'0\n')
    for r in oracles:
     if r['run']!='mismatch'or int(r['session'])!=session:continue
     command=json.loads(sequence[int(r['command'])]['request'])
     packed(target/(command['expected_stdout'].removeprefix('/')+'.gz'),bytes.fromhex(r['expected_hex']))
     packed(target/'compiled'/(command['stdout'].removeprefix('/output/')+'.gz'),bytes.fromhex(r['actual_hex']))
   check_plan(plan,target)
   negative=next(r for r in oracles if r['run']=='mismatch'and r['equal']=='False')
   command=json.loads(next(r for r in records if r['run']=='mismatch'and r['session']==negative['session']and r['command']==negative['command'])['request'])
   packed(target/(command['expected_stdout'].removeprefix('/')+'.gz'),bytes.fromhex(negative['actual_hex']))
   with self.assertRaisesRegex(RuntimeError,'exported bytes'):check_plan(plan,target)
if __name__=='__main__':unittest.main()
