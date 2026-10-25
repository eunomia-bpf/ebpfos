"""Resident switching must preserve the actual preflight candidate binding."""
import csv,gzip,io,json,tempfile,unittest,zipfile
from pathlib import Path
from runtime.measure.measurement import report

class ResidentMeasurement(unittest.TestCase):
 def setUp(self):
  self.temporary=tempfile.TemporaryDirectory();self.root=Path(self.temporary.name)
  self.raw=self.root/'raw';self.raw.mkdir();self.out=self.root/'tables';self.boot=self.raw/'kvm/priced'
  self.boot.mkdir(parents=True)
  self.plan=dict(scope='task',resident_reuse=True,functions=['body'],rounds=1,samples=1,warmups=0,workloads=[dict(name='app',argv=['/workload'])])
  self.archive()
  for name in ['clock-before','clock-after']:self.pack(name,'tsc')
  self.write('measurement-summary.csv',[dict(native=0,errors=0,jobs=3,clock='CLOCK_MONOTONIC_RAW')])
  jobs=[dict(job=i,round=0,phase=i,variant='compiled'if i==1 else'native',workload='app',warmup=0,linked=int(i==1),pid=10+i,scope='task',begin_ns=100,end_ns=110+i,elapsed_ns=10+i,exit_status=0,clock='CLOCK_MONOTONIC_RAW')for i in range(3)]
  self.write('measurement-jobs.csv',jobs);self.pack('controller.rc','0')
  self.pack('workload-replies.jsonl',''.join(json.dumps(dict(op='exec',errno=0,pid=r['pid'],wait_status=0,children_drained=True))+'\n'for r in jobs))
  self.write('server/task-journal.csv',[dict(step='select',result=0,exports=0,pending=0)])
  self.commands=[dict(command=i,operation=op,begin_ns=10,end_ns=20,elapsed_ns=10,errno=0,partial=0,recovery_pending=0,active_matches=1,clock='CLOCK_MONOTONIC_RAW')for i,op in enumerate(['link','unlink','unlink','rollback','unlink'])]
  self.replies=[dict(op=r['operation'],errno=0,partial=False,recovery_pending=False,active=['body']if i in [0,3]else[],bindings=[dict(function='body',candidate=7)]if i in [0,3]else[])for i,r in enumerate(self.commands)]
  self.command_files()
 def tearDown(self):self.temporary.cleanup()
 def archive(self):
  with zipfile.ZipFile(self.raw/'consumed-inputs.zip','w')as z:z.writestr('build/plan.json',json.dumps(self.plan))
 def pack(self,name,value):
  path=self.boot/(name+'.gz');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(value.encode()))
 def write(self,name,rows):
  text=io.StringIO();w=csv.DictWriter(text,list(rows[0]));w.writeheader();w.writerows(rows);self.pack(name,text.getvalue())
 def command_files(self):
  self.write('command-times.csv',self.commands);self.pack('command-replies.jsonl',''.join(json.dumps(r)+'\n'for r in self.replies))
 def test_existing_candidate_is_reported_as_resident_selection(self):
  result=report(self.raw,self.out);self.assertEqual(result['commands'],5)
  costs=list(csv.DictReader(io.StringIO((self.out/'measurement-command-costs.csv').read_text())))
  self.assertEqual(next(r['requests']for r in costs if r['kind']=='resident_select'),'1')
  self.assertIn('no fresh program load',next(r['scope']for r in costs if r['kind']=='resident_select'))
  self.assertIn('service initialization',next(r['scope']for r in costs if r['kind']=='verify_materialize_link'))
 def test_other_resident_version_is_not_the_unchanged_candidate(self):
  self.replies[3]['bindings'][0]['candidate']=8;self.command_files()
  with self.assertRaisesRegex(AssertionError,'resident candidate'):report(self.raw,self.out)
 def test_reoffering_a_body_is_not_a_resident_switch(self):
  self.commands[3]['operation']='link';self.replies[3]['op']='link';self.command_files()
  with self.assertRaises(AssertionError):report(self.raw,self.out)
 def test_multiple_phase_versions_refuse_resident_reuse(self):
  self.plan['phases']=[dict(name='native'),dict(name='compiled',catalog='/other'),dict(name='native')];self.archive()
  with self.assertRaisesRegex(ValueError,'single-candidate'):report(self.raw,self.out)

if __name__=='__main__':unittest.main()
