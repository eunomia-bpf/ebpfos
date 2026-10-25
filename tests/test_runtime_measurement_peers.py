"""Real native subprocesses check the shared job tag and independent peer argv."""
import csv,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from runtime.measure.measurement_build import build_measurement
class MeasurementPeers(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  if not {0,1}.issubset(os.sched_getaffinity(0)):raise unittest.SkipTest('native diagnostic needs CPU0/1 like the guest')
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.binary=build_measurement(cls.root/'build',cls.root/'receipts')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def run_plan(self,peer=True):
  folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup);out=Path(folder.name);script='import sys;print("|".join(sys.argv[1:]))'
  w=dict(name='role',argv=[sys.executable,'-c',script,'selected','@JOB@','@OUTPUT@'])
  if peer:w['peer_argv']=[sys.executable,'-c',script,'other-role','@JOB@','@OUTPUT@']
  plan=dict(scope='task',native_peer=True,functions=['diagnostic'],rounds=1,samples=1,warmups=0,clock='CLOCK_MONOTONIC',workloads=[w]);p=out/'plan.json';p.write_text(json.dumps(plan))
  subprocess.run([str(self.binary),'-','-','-',str(out),'native',str(p)],check=True,capture_output=True)
  return out,list(csv.DictReader((out/'measurement-jobs.csv').read_text().splitlines()))
 def test_distinct_peer_role_shared_tag_and_unique_outputs(self):
  out,rows=self.run_plan();self.assertEqual(len(rows),3)
  for r in rows:
   tag='job-'+r['job'];self.assertEqual((out/(tag+'.log')).read_text().strip(),'selected|'+tag+'|'+str(out/tag))
   self.assertEqual((out/(tag+'-peer.log')).read_text().strip(),'other-role|'+tag+'|'+str(out/(tag+'-peer')))
   self.assertEqual(r['exit_status'],'0');self.assertEqual(r['linked'],'0')
 def test_legacy_peer_keeps_same_role_with_distinct_output(self):
  out,rows=self.run_plan(False)
  for r in rows:
   tag='job-'+r['job'];self.assertEqual((out/(tag+'-peer.log')).read_text().strip(),'selected|'+tag+'|'+str(out/(tag+'-peer')))
if __name__=='__main__':unittest.main()
