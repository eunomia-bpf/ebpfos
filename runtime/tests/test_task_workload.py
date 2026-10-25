"""Real process ownership and readiness controls for the common workload service."""
import json,os,struct,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
class TaskWorkload(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
  cpp=cls.root/'control.cpp';cpp.write_text(r'''
#include <string>
#include <vector>
#include <fstream>
#include <iostream>
#include <fcntl.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/FormatVariadic.h>
#include "experiments/rt-live/workload_processes.h"
#include "runtime/link/host/workload.h"
int main(int argc,char **argv){RtLinkWorkload work;std::string line;
 while(std::getline(std::cin,line)){auto v=llvm::json::parse(line);if(!v)return 2;auto &c=*v->getAsObject();auto op=c.getString("op");
 auto r=op=="join"?work.join():op=="job_status"?work.status():work.start(c,argv[1],op=="spawn");
 llvm::outs()<<llvm::formatv("{0}\n",llvm::json::Value(std::move(r)));llvm::outs().flush();}
 return work.finish()?1:0;}
''')
  flags=subprocess.check_output(['llvm-config-18','--ldflags','--system-libs','--libs','support'],text=True).split()
  cls.binary=cls.root/'control';subprocess.run(['clang++-18','-std=c++17','-O2','-I'+str(ROOT),'-I/usr/lib/llvm-18/include',str(cpp),*flags,'-o',str(cls.binary)],check=True,capture_output=True)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def start(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name)
  process=subprocess.Popen([str(self.binary),str(root)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  self.addCleanup(lambda:process.poll()is None and process.kill())
  return process,root
 def command(self,p,**row):
  p.stdin.write(json.dumps(row)+'\n');p.stdin.flush();return json.loads(p.stdout.readline())
 def ready(self,tail):return ['python3','-c',"import os,struct,time;fd=int(os.environ['RT_WORKLOAD_READY_FD']);os.write(fd,struct.pack('q',os.getpid()));os.close(fd);"+tail]
 def close(self,p):
  p.stdin.close();self.assertEqual(p.wait(timeout=5),0,p.stderr.read());p.stdout.close();p.stderr.close()
 def test_exec_has_separate_owner_and_second_spawn_is_refused(self):
  p,r=self.start();first=self.command(p,op='spawn',argv=self.ready("time.sleep(.1);print('done')"),stdout=str(r/'job'),ready=True)
  self.assertEqual(first['errno'],0);self.assertFalse(first['children_drained'])
  self.assertTrue(self.command(p,op='job_status')['running'])
  done=self.command(p,op='exec',argv=['true'],stdout=str(r/'foreground'))
  self.assertEqual(done['errno'],0);self.assertTrue(done['children_drained']);self.assertNotEqual(done['supervisor_pid'],first['pid'])
  self.assertEqual(self.command(p,op='spawn',argv=['true'],stdout=str(r/'other'))['errno'],-16)
  joined=self.command(p,op='join');self.assertEqual(joined['errno'],0);self.assertEqual(joined['pid'],first['pid']);self.assertTrue(joined['children_drained'])
  self.assertEqual((r/'job').read_text(),'done\n');self.assertEqual(self.command(p,op='join')['errno'],-2);self.close(p)
 def test_no_ready_ack_is_a_drained_failure(self):
  p,r=self.start();reply=self.command(p,op='spawn',argv=['/no-such-program'],stdout=str(r/'job'),ready=True)
  self.assertEqual(reply['errno'],-71);self.assertTrue(reply['children_drained']);self.assertEqual(self.command(p,op='join')['errno'],-2);self.close(p)
 def test_wrong_pid_cannot_acknowledge_readiness(self):
  p,r=self.start();argv=['python3','-c',"import os,struct,time,signal;signal.signal(signal.SIGTERM,signal.SIG_IGN);os.write(int(os.environ['RT_WORKLOAD_READY_FD']),struct.pack('q',os.getpid()+1));time.sleep(60)"]
  reply=self.command(p,op='spawn',argv=argv,stdout=str(r/'job'),ready=True);self.assertEqual(reply['errno'],-71);self.assertTrue(reply['children_drained']);self.close(p)
 def test_finish_drains_detached_descendant(self):
  p,r=self.start();marker=r/'descendant';tail="child=os.fork();"+"\nif child==0:\n os.setsid();time.sleep(.1);open("+repr(str(marker))+",'w').write('drained');os._exit(0)\nos._exit(0)"
  self.assertEqual(self.command(p,op='spawn',argv=self.ready(tail),stdout=str(r/'job'),ready=True)['errno'],0);self.close(p);self.assertEqual(marker.read_text(),'drained')


 def test_output_oracle_preserves_binary_bytes(self):
  p,r=self.start();oracle=r/'oracle';oracle.write_bytes(b'zero\0tail\n')
  row=self.command(p,op='exec',argv=['python3','-c',"import os;os.write(1,b'zero\\0tail\\n')"],stdout=str(r/'job'),expected_stdout=str(oracle))
  self.assertEqual(row['errno'],0);self.assertTrue(row['differential']['equal']);self.assertEqual(row['workload_errno'],0);self.close(p)
 def test_successful_exit_with_wrong_output_is_failure(self):
  p,r=self.start();oracle=r/'oracle';oracle.write_text('native\n')
  row=self.command(p,op='exec',argv=['/bin/echo','wrong'],stdout=str(r/'job'),expected_stdout=str(oracle))
  self.assertEqual(row['errno'],-74);self.assertEqual(row['wait_status'],0);self.assertEqual(row['workload_errno'],0);self.assertTrue(row['children_drained']);self.assertFalse(row['differential']['equal']);self.close(p)
 def test_oracle_checks_after_detached_descendant_drains(self):
  p,r=self.start();oracle=r/'oracle';oracle.write_text('late\n')
  child="import os,time;pid=os.fork();\nif pid==0:\n os.setsid();time.sleep(.05);os.write(1,b'late\\n');os._exit(0)\nos._exit(0)"
  row=self.command(p,op='exec',argv=['python3','-c',child],stdout=str(r/'job'),expected_stdout=str(oracle))
  self.assertEqual(row['errno'],0);self.assertTrue(row['children_drained']);self.assertTrue(row['differential']['equal']);self.close(p)
 def test_bad_oracle_cannot_start_a_workload(self):
  p,r=self.start()
  for value in [123,str(r/'missing')]:
   row=self.command(p,op='exec',argv=['true'],stdout=str(r/'job'),expected_stdout=value)
   self.assertLess(row['errno'],0);self.assertNotIn('pid',row)
  oracle=r/'oracle';oracle.write_text('')
  self.assertEqual(self.command(p,op='spawn',argv=['true'],stdout=str(r/'job'),expected_stdout=str(oracle))['errno'],-22);self.close(p)

class BackgroundReceipts(unittest.TestCase):
 def check(self,commands,replies,scope='task'):
  from runtime.link.transactions import check_replies
  return check_replies(commands,replies,scope=scope)
 def pair(self):return [dict(op='spawn'),dict(op='join')],[dict(op='spawn',errno=0,pid=123,children_drained=False),dict(op='join',errno=0,pid=123,children_drained=True)]
 def test_owned_join(self):c,r=self.pair();self.assertEqual(self.check(c,r)['active'],{})
 def test_missing_join(self):c,r=self.pair();self.assertRaisesRegex(RuntimeError,'unjoined',self.check,c[:1],r[:1])
 def test_wrong_tree(self):c,r=self.pair();r[1]['pid']=124;self.assertRaisesRegex(RuntimeError,'not drained',self.check,c,r)
 def test_false_retirement(self):c,r=self.pair();r[1]['children_drained']=False;self.assertRaisesRegex(RuntimeError,'not drained',self.check,c,r)
 def test_failed_join_can_report_complete_drain(self):
  c,r=self.pair();c[1]['expect_errno']=-10;r[1]['errno']=-10;self.check(c,r)
 def test_failed_start_cannot_hide_live_tree(self):
  c=[dict(op='spawn',expect_errno=-71)];r=[dict(op='spawn',errno=-71,pid=123,children_drained=False)];self.assertRaisesRegex(RuntimeError,'undrained',self.check,c,r)
 def test_global_background_refuses(self):self.check([dict(op='spawn',expect_errno=-95)],[dict(op='spawn',errno=-95)],scope='global')
 def test_global_background_cannot_start(self):self.assertRaisesRegex(RuntimeError,'outside task',self.check,[dict(op='spawn')],[dict(op='spawn',errno=0)],'global')
 def isolated(self):
  c,r=self.pair();c.insert(1,dict(op='exec'));r.insert(1,dict(op='exec',errno=0,pid=125,supervisor_pid=124,children_drained=True,released_offer_leases=0,retained_offer_leases=0));return c,r
 def test_isolated_exec_preserves_owned_job(self):c,r=self.isolated();self.check(c,r)
 def test_exec_requires_separate_drained_owner(self):
  for update in [dict(supervisor_pid=None),dict(supervisor_pid=123),dict(pid=123),dict(pid=124),dict(children_drained=False)]:
   c,r=self.isolated();r[1].update(update)
   self.assertRaisesRegex(RuntimeError,'without a drained supervisor',self.check,c,r)
 def test_isolated_exec_does_not_release_background_offer_lease(self):
  c,r=self.isolated();r[0]['retained_offer_leases']=1;r[2].update(retained_offer_leases=0,released_offer_leases=1);self.check(c,r)
  r[1]['released_offer_leases']=1;self.assertRaisesRegex(RuntimeError,'changed background source leases',self.check,c,r)


class TaskBirthVersions(unittest.TestCase):
 def test_old_receipts_without_version_metadata_still_replay(self):
  from runtime.process.task_cohort import checked_tables
  _,metrics=checked_tables(ROOT/'experiments/rt-live/task-catalog-20261018-01-data/live')
  self.assertEqual(metrics['positive_compiled_calls'],354)
 def test_parent_selection_cannot_relabel_a_running_child(self):
  import csv,shutil
  from runtime.process.task_cohort import checked_tables
  from runtime.link.named_cohort import rows,write
  source=ROOT/'experiments/rt-live/groups-inflight-20261019-01-data/live'
  _,metrics=checked_tables(source);self.assertEqual(metrics['positive_compiled_calls'],16992)
  commands=rows(source/'named-commands.csv');spawn=next(json.loads(x['reply'])for x in commands if json.loads(x['request'])['op']=='spawn'and json.loads(x['reply'])['errno']==0)
  with tempfile.TemporaryDirectory()as tmp:
   target=Path(tmp)/'data';shutil.copytree(source,target);data=rows(target/'task-counts.csv')
   row=next(x for x in data if int(x['pid'])==spawn['pid']and int(x['calls'])>0);row['version']='3'
   write(target/'task-counts.csv',data)
   with self.assertRaises(AssertionError):checked_tables(target)

if __name__=='__main__':unittest.main()
