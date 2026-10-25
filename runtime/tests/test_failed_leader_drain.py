"""A failed leader does not cancel descendants; readiness cancellation still does."""
import csv, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from runtime.tests import test_task_workload as harness

class FailedLeaderDrain(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  harness.TaskWorkload.setUpClass()
  cls.binary=harness.TaskWorkload.binary
 @classmethod
 def tearDownClass(cls):harness.TaskWorkload.tearDownClass()
 def execute(self,root,commands):
  result=subprocess.run([str(self.binary),str(root)],input=''.join(json.dumps(v)+'\n'for v in commands),capture_output=True,text=True,timeout=5)
  self.assertEqual(result.returncode,0,result.stderr)
  return [json.loads(v)for v in result.stdout.splitlines()]
 def test_failed_leader_finishes_child_output_without_stealing_background(self):
  with tempfile.TemporaryDirectory(prefix='rt-failed-leader-')as temporary:
   root=Path(temporary);oracle=root/'oracle';oracle.write_text('late\n')
   release=root/'release'
   background="import os,struct,time;os.write(int(os.environ['RT_WORKLOAD_READY_FD']),struct.pack('q',os.getpid()));\nwhile not os.path.exists("+repr(str(release))+"):time.sleep(.001)"
   foreground="import os,time;child=os.fork();\nif child==0:\n time.sleep(.1);os.write(1,b'late\\n');os._exit(0)\nos._exit(7)"
   replies=self.execute(root,[dict(op='spawn',argv=[sys.executable,'-c',background],ready=True,stdout=str(root/'background')),dict(op='exec',argv=[sys.executable,'-c',foreground],stdout=str(root/'foreground'),expected_stdout=str(oracle)),dict(op='job_status'),dict(op='exec',argv=[sys.executable,'-c',"open("+repr(str(release))+",'w').write('release')"],stdout=str(root/'release-output')),dict(op='join')])
   spawned,failed,status,released,joined=replies
   self.assertEqual(released['errno'],0)
   self.assertEqual(failed['errno'],-10);self.assertEqual(failed['wait_status'],7<<8)
   self.assertTrue(failed['children_drained']);self.assertTrue(failed['differential']['equal'])
   self.assertEqual((root/'foreground').read_text(),'late\n')
   self.assertEqual(status['pid'],spawned['pid']);self.assertTrue(status['running'])
   self.assertEqual(joined['pid'],spawned['pid']);self.assertEqual(joined['errno'],0)
   events=list(csv.reader((root/'workload-lifecycle.csv').read_text().splitlines()))
   self.assertFalse(any(v[0]=='cancel-group'for v in events))
   self.assertTrue(any(v[0]=='descendant-reaped'and v[2]=='0'for v in events))
 def test_bad_readiness_still_cancels_the_whole_group(self):
  with tempfile.TemporaryDirectory(prefix='rt-cancel-readiness-')as temporary:
   root=Path(temporary)
   source="import os,struct,time;r,w=os.pipe();child=os.fork();\nif child==0:\n os.close(r);os.write(w,b'x');time.sleep(60);os._exit(0)\nos.close(w);os.read(r,1);os.write(int(os.environ['RT_WORKLOAD_READY_FD']),struct.pack('q',os.getpid()+1));time.sleep(60)"
   reply=self.execute(root,[dict(op='spawn',argv=[sys.executable,'-c',source],ready=True,stdout=str(root/'cancelled'))])[0]
   self.assertEqual(reply['errno'],-71);self.assertTrue(reply['children_drained'])
   events=list(csv.reader((root/'workload-lifecycle.csv').read_text().splitlines()))
   self.assertTrue(any(v[0]=='cancel-group'for v in events))
   self.assertTrue(any(v[0]=='descendant-reaped'and v[2]=='9'for v in events))

if __name__=='__main__':unittest.main()
