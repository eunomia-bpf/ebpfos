"""Application evidence must include real errors, same-file recovery and isolation."""
import gzip,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from runtime.measure.measurement import report_file_trials


class FileTrialReport(unittest.TestCase):
 def setUp(self):
  temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
  self.raw=Path(temporary.name);self.boot=self.raw/'run/object-link';self.boot.mkdir(parents=True);(self.raw/'extract').mkdir()
  self.commands=[dict(op='spawn',id='peer'),dict(op='prepare',expect_errno=-91),dict(op='exec',view='fault',argv=['/file-app','dd','fault','5','1'],rollback_on_failure=True)]
  self.replies=[{},dict(reason='source_effects_differ'),dict(binding_revoked=True,rollback_errno=0,children_drained=True,revocation_ns=20)]
  self.admission=dict(mode='native-comparison',native_publications=1,refused_batches=1)
  for name,app,error,begin,end in [('baseline_dd','dd',0,10,20),('baseline_gzip','gzip',0,20,30),('fault','dd',5,40,50),('recovered_fault','dd',0,60,70)]:
   self.application(name,app,error,begin,end)
  self.probes='tag,phase,result,errno,begin_ns,end_ns\nfault,before,-1,5,35,36\nrecovered_fault,after,1,0,55,56\n'
  self.write('peer.csv',self.header()+'dd,peer,0,1,0,0,1,2,33554432,1\ndd,peer,0,1,0,0,80,90,33554432,1\n')
  self.write('peer.stderr','8192+0 records out\n')
  for name,error in [('pinned',-11),('unload',0)]:self.write(name+'.csv','module_errno\n'+str(error)+'\n')

 def write(self,name,text):
  (self.boot/(name+'.gz')).write_bytes(gzip.compress(text.encode()))

 def header(self):return 'app,tag,expected_errno,probe_result,probe_errno,exit_status,begin_ns,end_ns,requested_bytes,task_global\n'

 def application(self,name,app,error,begin,end):
  self.write(name+'.csv',self.header()+f'{app},{name},{error},{-1 if error else 1},{error},{1 if error else 0},{begin},{end},33554432,1\n')
  self.write(name+'.stderr','Input/output error\n' if error else '8192+0 records out\n')

 def report(self):
  self.write('held-probes.csv',self.probes)
  self.write('object-session.jsonl',''.join(json.dumps(row)+'\n' for row in self.replies))
  (self.raw/'run/prepared-session.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(row)+'\n' for row in self.commands).encode()))
  with patch('runtime.measure.measurement.report_object_link',return_value=self.admission):
   return report_file_trials(self.raw,self.raw/'extract')

 def test_complete_application_evidence(self):
  self.assertEqual(self.report()['same_file_recoveries'],1)

 def test_retained_file_still_faulting_refuses(self):
  self.probes=self.probes.replace('after,1,0','after,-1,5')
  with self.assertRaisesRegex(ValueError,'same open file'):self.report()

 def test_peer_failure_refuses(self):
  self.write('peer.csv',self.header()+'dd,peer,0,-1,5,1,1,90,33554432,1\n')
  with self.assertRaisesRegex(ValueError,'peer I/O'):self.report()

 def test_missing_revocation_refuses(self):
  self.replies[-1]['binding_revoked']=False
  with self.assertRaisesRegex(ValueError,'revoke'):self.report()

 def test_fake_application_error_refuses(self):
  self.write('fault.stderr','synthetic controller error\n')
  with self.assertRaisesRegex(ValueError,'actual I/O error'):self.report()


 def verified(self):
  self.admission.update(mode='verified-comparison',native_publications=0,verified_publications=1,refused_batches=2)
  self.replies[1].update(program_ids=[],kernel_publications=0)
  self.commands.append(dict(op='prepare',expect_errno=-2))
  self.replies.append(dict(reason='replacement_load_refused',kernel_publications=0))
  for alive in [1,0]:
   self.commands.append(dict(op='status'))
   self.replies.append(dict(op='status',name='fault',programs_alive=alive,programs=1))
  for row in self.replies:row.setdefault('op','exec')

 def test_verified_application_evidence(self):
  self.verified();self.assertTrue(self.report()['replacement_verified'])

 def test_verifier_program_retired_while_file_open_refuses(self):
  self.verified();self.replies[-2]['programs_alive']=0
  with self.assertRaisesRegex(ValueError,'last open file'):self.report()

 def test_verifier_program_leaked_after_file_close_refuses(self):
  self.verified();self.replies[-1]['programs_alive']=1
  with self.assertRaisesRegex(ValueError,'last open file'):self.report()

 def test_incompatible_source_loaded_before_check_refuses(self):
  self.verified();self.replies[1]['program_ids']=[7]
  with self.assertRaisesRegex(ValueError,'callback loading'):self.report()


if __name__=='__main__':unittest.main()
