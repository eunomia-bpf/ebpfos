"""Join actual service descendants; reject native peer hits and lost counts."""
import csv,gzip,io,json,tempfile,unittest
from pathlib import Path
from runtime.measurement import checked_task_measurement_boot
class TaskMeasurement(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'counted';self.root.mkdir()
  self.plan=dict(functions=['body'],native_peer=True)
  self.write('measurement-summary.csv',[dict(native=0)])
  self.jobs=[dict(job=i,pid=10+i,scope='task',round=0,variant='compiled'if i==1 else'native',workload='app',linked=int(i==1))for i in range(3)]
  self.write('measurement-jobs.csv',self.jobs)
  self.pack('workload-replies.jsonl',''.join(json.dumps(dict(op='exec',errno=0,pid=r['pid'],wait_status=0,children_drained=True))+'\n'for r in self.jobs))
  for i in range(3):self.write(f'job-{i}-peer-receipt.csv',[dict(pid=30+i,begin_ns=10,end_ns=20,elapsed_ns=10,exit_status=0,clock='CLOCK_MONOTONIC_RAW')])
  self.write('server/call-counts.csv',[dict(function='body',version=1,cpu=0,calls=7)])
  self.write('server/sample-attachments.csv',[dict(rc=0)]);self.write('server/sample-misses.csv',[dict(recursion_misses=0)])
  self.write('server/call-counts-pid.csv',[dict(function='body',version=1,tgid=11,pid=11,calls=5),dict(function='body',version=1,tgid=99,pid=99,calls=2)])
 def tearDown(self):self.tmp.cleanup()
 def pack(self,name,data):
  p=self.root/(name+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data.encode()))
 def write(self,name,data):
  out=io.StringIO();w=csv.DictWriter(out,list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data);self.pack(name,out.getvalue())
 def test_selected_descendant_and_native_peers(self):
  data=checked_task_measurement_boot(self.root,self.plan);self.assertEqual([r['compiled_entries']for r in data['engagement']],[0,5,0])
 def test_unselected_peer_hit_refuses_before_pricing(self):
  self.write('server/call-counts-pid.csv',[dict(function='body',version=1,tgid=31,pid=44,calls=5),dict(function='body',version=1,tgid=99,pid=99,calls=2)])
  with self.assertRaises(AssertionError):checked_task_measurement_boot(self.root,self.plan)
 def test_native_phase_hit_refuses(self):
  self.write('server/call-counts-pid.csv',[dict(function='body',version=1,tgid=10,pid=10,calls=7)])
  with self.assertRaises(AssertionError):checked_task_measurement_boot(self.root,self.plan)
 def test_dropped_pid_counts_refuse(self):
  self.write('server/call-counts.csv',[dict(function='body',version=1,cpu=0,calls=8)])
  with self.assertRaises(AssertionError):checked_task_measurement_boot(self.root,self.plan)
 def test_false_exec_pid_refuses(self):
  self.pack('workload-replies.jsonl',''.join(json.dumps(dict(op='exec',errno=0,pid=999,wait_status=0,children_drained=True))+'\n'for _ in self.jobs))
  with self.assertRaises(AssertionError):checked_task_measurement_boot(self.root,self.plan)
 def test_worker_threads_sum_to_selected_process(self):
  self.write('server/call-counts-pid.csv',[dict(function='body',version=1,tgid=11,pid=11,calls=3),dict(function='body',version=1,tgid=11,pid=50,calls=4)])
  self.assertEqual(checked_task_measurement_boot(self.root,self.plan)['engagement'][1]['compiled_entries'],7)
 def offered_versions(self):
  self.plan['phases']=[dict(name='native'),dict(name='compiled',catalog='/v1'),dict(name='native'),dict(name='other',catalog='/v2'),dict(name='native')]
  replies=[dict(op='link',errno=0,bindings=[dict(function='body',candidate=0,version=1)]),dict(op='unlink',errno=0,bindings=[]),dict(op='link',errno=0,bindings=[dict(function='body',candidate=1,version=2)]),dict(op='unlink',errno=0,bindings=[])]
  self.pack('command-replies.jsonl',''.join(json.dumps(r)+'\n'for r in replies))
 def test_real_second_execution_version_is_joined(self):
  self.offered_versions();self.jobs[1]['variant']='other';self.write('measurement-jobs.csv',self.jobs)
  self.write('server/call-counts.csv',[dict(function='body',version=2,cpu=0,calls=7)])
  self.write('server/call-counts-pid.csv',[dict(function='body',version=2,tgid=11,pid=11,calls=7)])
  row=checked_task_measurement_boot(self.root,self.plan)['engagement'][1]
  self.assertEqual((row['compiled_entries'],row['execution_version']),(7,2))
 def test_call_from_another_offered_version_refuses(self):
  self.offered_versions();self.jobs[1]['variant']='other';self.write('measurement-jobs.csv',self.jobs)
  with self.assertRaises(AssertionError):checked_task_measurement_boot(self.root,self.plan)
 def test_unknown_version_refuses(self):
  self.offered_versions()
  self.write('server/call-counts.csv',[dict(function='body',version=3,cpu=0,calls=7)])
  self.write('server/call-counts-pid.csv',[dict(function='body',version=3,tgid=11,pid=11,calls=7)])
  with self.assertRaises(AssertionError):checked_task_measurement_boot(self.root,self.plan)
 def test_second_version_native_peer_hit_refuses(self):
  self.offered_versions()
  self.write('server/call-counts.csv',[dict(function='body',version=2,cpu=0,calls=7)])
  self.write('server/call-counts-pid.csv',[dict(function='body',version=2,tgid=31,pid=31,calls=7)])
  with self.assertRaises(AssertionError):checked_task_measurement_boot(self.root,self.plan)
 def test_partial_version_metadata_refuses(self):
  self.offered_versions()
  self.pack('command-replies.jsonl',json.dumps(dict(op='link',errno=0,bindings=[dict(function='body',version=1)]))+'\n{}\n'+json.dumps(dict(op='link',errno=0,bindings=[dict(function='body')]))+'\n{}\n')
  with self.assertRaises(AssertionError):checked_task_measurement_boot(self.root,self.plan)
if __name__=='__main__':unittest.main()
