"""The object report must distinguish queued-code ownership from later dispatch."""
import gzip
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from runtime.measure.measurement import report_object_retirement


class ObjectRetirementReport(unittest.TestCase):
 def setUp(self):
  self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
  self.root=Path(self.directory.name);self.boot=self.root/'run/object-link';self.boot.mkdir(parents=True)
  (self.root/'extract').mkdir()
  self.replies=[dict(op='exec',errno=-10,binding_revoked=True,rollback_errno=0,
                     rollback_scope='future_object_dispatch; old callbacks and shared writes are retained'),
                dict(op='exec',errno=-130),
                dict(op='status',errno=0,name='seven',programs_alive=1,programs=1),
                dict(op='status',errno=0,name='seven',programs_alive=0,programs=1),
                dict(op='status',errno=0,name='nine',programs_alive=0,programs=1)]
  for name,version,saved in [('held',0,7),('peer',9,-1),('global',0,-1),('after',0,-1)]:
   self.write(name+'.csv',f'version,calls,saved_callback,errors\n{version},131072,{saved},0\n')
  self.write('fault.csv','result,errno\n-1,14\n')
  # Admission and verifier-log integrity are checked separately by the twelve
  # ObjectAdmission tests; these controls exercise the new lifetime evidence.
  self.admission=dict(mode='verified-comparison',verified_publications=2,refused_batches=1)

 def write(self,name,value):
  (self.boot/(name+'.gz')).write_bytes(gzip.compress(value.encode()))

 def report(self):
  self.write('object-session.jsonl',''.join(json.dumps(row)+'\n' for row in self.replies))
  with patch('runtime.measure.measurement.report_object_link',return_value=self.admission):
   return report_object_retirement(self.root,self.root/'extract')

 def test_queued_callback_retains_code_until_final_close(self):
  self.assertEqual(self.report()['verified_publications'],2)

 def test_early_code_release_refuses(self):
  self.replies[2]['programs_alive']=0
  with self.assertRaisesRegex(ValueError,'code lease'):self.report()

 def test_code_leak_after_close_refuses(self):
  self.replies[3]['programs_alive']=1
  with self.assertRaisesRegex(ValueError,'code lease'):self.report()

 def test_peer_fallback_is_not_private_execution(self):
  self.write('peer.csv','version,calls,saved_callback,errors\n0,131072,-1,0\n')
  with self.assertRaisesRegex(ValueError,'differential'):self.report()

 def test_queued_pointer_replaced_by_global_refuses(self):
  self.write('held.csv','version,calls,saved_callback,errors\n0,131072,0,0\n')
  with self.assertRaisesRegex(ValueError,'differential'):self.report()

 def test_missing_revocation_refuses(self):
  self.replies[0]['binding_revoked']=False
  with self.assertRaisesRegex(ValueError,'did not revoke'):self.report()

 def test_revoked_view_reuse_refuses(self):
  self.replies[1]['errno']=0
  with self.assertRaisesRegex(ValueError,'was reused'):self.report()


if __name__=='__main__':unittest.main()
