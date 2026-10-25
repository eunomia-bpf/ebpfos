"""Reject misleading candidate/decision receipts in the shared reader."""
import csv,gzip,io,json,tempfile,unittest,zipfile
from pathlib import Path
from runtime.measure.measurement import report
class Versions(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.raw=self.root/'raw';self.raw.mkdir();self.boot=self.raw/'kvm/priced';self.boot.mkdir(parents=True)
  self.plan=dict(functions=['body'],rounds=2,samples=1,warmups=0,reverse_rounds=True,phases=[dict(name='native'),dict(name='original',catalog='/original'),dict(name='native'),dict(name='proposal',catalog='/proposal'),dict(name='native')],workloads=[dict(name='app',argv=['/app'])],evolution=dict(proposal='proposal',reference='original',workload='app',future_jobs=1,minimum_gain=.05,minimum_win_fraction=.75))
  with zipfile.ZipFile(self.raw/'consumed-inputs.zip','w')as z:z.writestr('build/plan.json',json.dumps(self.plan))
  self.pack('controller.rc','0');self.pack('clock-before','tsc');self.pack('clock-after','tsc')
  jobs=[]
  for r in range(2):
   order=self.plan['phases'][::-1]if r else self.plan['phases']
   for phase,p in enumerate(order):
    elapsed=90 if p['name']=='proposal'else 100
    jobs.append(dict(job=len(jobs),round=r,phase=phase,linked=int(p['name']!='native'),workload='app',warmup=0,begin_ns=100,end_ns=100+elapsed,elapsed_ns=elapsed,exit_status=0,clock='CLOCK_MONOTONIC_RAW',variant=p['name']))
  jobs.append(dict(jobs[0],job=10,round=2,phase=0,variant='native',linked=0));self.write('measurement-jobs.csv',jobs)
  self.write('measurement-summary.csv',[dict(errors=0,native=0,jobs=11,round_ns=1000,clock='CLOCK_MONOTONIC_RAW')])
  self.write('measurement-decision.csv',[dict(proposal='proposal',reference='original',workload='app',wins=2,samples=2,median_gain=.1,future_jobs=1,projected_credit_ns=10,known_cost_ns=1000000000,predecision_guest_ns=20,charged_cost_ns=1000000020,keep=0,native=0,observed=0,clock='CLOCK_MONOTONIC_RAW')])
  ops=['link','unlink']*2+['unlink','link','unlink','link','unlink']*2+['unlink','unlink'];commands=[];replies=[]
  for i,op in enumerate(ops):
   commands.append(dict(command=i,operation=op,begin_ns=i*10,end_ns=i*10+5,elapsed_ns=5,errno=0,partial=0,recovery_pending=0,active_matches=1,clock='CLOCK_MONOTONIC_RAW'))
   replies.append(dict(op=op,errno=0,partial=False,recovery_pending=False,active=['body']if op=='link'else[]))
  self.write('command-times.csv',commands);self.pack('command-replies.jsonl',''.join(json.dumps(r)+'\n'for r in replies));self.write('server/entry-bytes.csv',[dict(matched=1)])
 def tearDown(self):self.tmp.cleanup()
 def pack(self,name,value):
  p=self.boot/(name+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(value.encode()))
 def write(self,name,data):
  out=io.StringIO();w=csv.DictWriter(out,list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data);self.pack(name,out.getvalue())
 def mutate(self,name,field,value,row=0):
  p=self.boot/(name+'.gz');data=list(csv.DictReader(gzip.decompress(p.read_bytes()).decode().splitlines()));data[row][field]=value;self.write(name,data)
 def test_real_rejection_with_positive_benefit(self):self.assertEqual(report(self.raw,self.root/'out')['keeps'],0)
 def test_wrong_reverse_order_is_refused(self):
  self.mutate('measurement-jobs.csv','variant','original',6)
  with self.assertRaises(AssertionError):report(self.raw,self.root/'out')
 def test_unselected_future_is_refused(self):
  self.mutate('measurement-jobs.csv','linked','1',10)
  with self.assertRaises(AssertionError):report(self.raw,self.root/'out')
 def test_false_keep_is_refused(self):
  self.mutate('measurement-decision.csv','keep','1')
  with self.assertRaises(AssertionError):report(self.raw,self.root/'out')
 def test_wrong_cost_sum_is_refused(self):
  self.mutate('measurement-decision.csv','charged_cost_ns','20')
  with self.assertRaises(AssertionError):report(self.raw,self.root/'out')
if __name__=='__main__':unittest.main()
