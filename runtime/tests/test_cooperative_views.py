"""Real worker fd transfer and retained KVM capability-receipt controls."""
import copy,json,os,subprocess,tempfile,unittest
from pathlib import Path
from runtime.link.transactions import check_replies
ROOT=Path(__file__).resolve().parents[2]

class CapabilityReceipts(unittest.TestCase):
 def replay(self,change=None):
  from runtime.link.named_cohort import rows
  data=rows(ROOT/'experiments/rt-live/cooperative-20261019-01-data/live/named-commands.csv')
  data=[r for r in data if r['session']=='0']
  commands=[json.loads(r['request'])for r in data];replies=[json.loads(r['reply'])for r in data]
  if change:change(commands,replies)
  return check_replies(commands,replies,scope='task',require_bindings=True)
 def test_real_kvm_capabilities_match_previously_checked_history(self):self.assertEqual(self.replay()['active'],{})
 def alter(self,change):
  def mutate(c,r):
   i=next(i for i,x in enumerate(r)if'inherited_views'in x);change(c[i],r[i])
  with self.assertRaises(RuntimeError):self.replay(mutate)
 def test_wrong_candidate_refuses(self):self.alter(lambda c,r:r['inherited_views'][0]['bindings'][0].update(candidate=9))
 def test_wrong_version_refuses(self):self.alter(lambda c,r:r['inherited_views'][0]['bindings'][0].update(version=9))
 def test_wrong_history_refuses(self):self.alter(lambda c,r:r['inherited_views'][0].update(history=2))
 def test_missing_receipt_refuses(self):self.alter(lambda c,r:r.pop('inherited_views'))
 def test_unsolicited_capabilities_refuse(self):self.alter(lambda c,r:c.pop('inherit_views'))
 def test_boolean_is_not_a_journal_position(self):self.alter(lambda c,r:c.update(inherit_views=[True,2,0]))

class Transfer(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);source=cls.root/'control.cpp'
  source.write_text(r'''
#include <string>
#include <vector>
#include <fstream>
#include <iostream>
#include <fcntl.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/FormatVariadic.h>
#include "experiments/rt-live/workload_processes.h"
#include "runtime/link/host/workload.h"
int main(int argc,char **argv){
 if(argc==2){
  int pipefd[2];if(pipe(pipefd))return 2;close(pipefd[0]);
  sigset_t mask,old,pending;sigemptyset(&mask);sigaddset(&mask,SIGPIPE);
  if(std::string(argv[1])=="pending"){
   if(sigprocmask(SIG_BLOCK,&mask,&old)||raise(SIGPIPE))return 3;
   if(rt_view_send(pipefd[1],-1)!=-EPIPE||sigpending(&pending)||!sigismember(&pending,SIGPIPE))return 4;
   struct timespec zero{};if(sigtimedwait(&mask,nullptr,&zero)!=SIGPIPE)return 5;
   return sigprocmask(SIG_SETMASK,&old,nullptr)?6:0;
  }
  if(rt_view_send(pipefd[1],-1)!=-EPIPE||sigpending(&pending)||sigismember(&pending,SIGPIPE))return 7;
  return 0;
 }
 int fd=open(argv[2],O_RDONLY|O_CLOEXEC);if(fd<0)return 2;
 RtLinkWorkload work;std::string line;std::vector<int> exports{-1,fd,fd};
 while(std::getline(std::cin,line)){auto v=llvm::json::parse(line);if(!v)return 2;auto &c=*v->getAsObject();
 auto op=c.getString("op");
 if(op=="reuse"){
  close(fd);std::string replacement=std::string(argv[2])+".replacement";
  int other=open(replacement.c_str(),O_RDONLY|O_CLOEXEC);if(other!=fd)return 8;
  std::ofstream(std::string(argv[1])+"/reused")<<"ready";
  llvm::outs()<<"{\"op\":\"reuse\",\"errno\":0}\n";llvm::outs().flush();continue;
 }
 auto result=op=="join"?work.join():op=="offer_view"?work.offer_view(fd):
  work.start(c,argv[1],op=="spawn",c.getBoolean("test_exports").value_or(false)?&exports:nullptr);
 result["parent_cloexec"]=bool(fcntl(fd,F_GETFD)&FD_CLOEXEC);
 llvm::outs()<<llvm::formatv("{0}\n",llvm::json::Value(std::move(result)));llvm::outs().flush();}
 close(fd);return work.finish()?1:0;}
''')
  flags=subprocess.check_output(['llvm-config-18','--ldflags','--system-libs','--libs','support'],text=True).split();cls.binary=cls.root/'control'
  subprocess.run(['clang++-18','-std=c++17','-O2','-I'+str(ROOT),'-I/usr/lib/llvm-18/include',str(source),*flags,'-o',str(cls.binary)],capture_output=True,check=True)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def run_worker(self,command):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);cap=root/'capability';cap.write_text('leased data');command['stdout']=str(root/'output')
   p=subprocess.run([str(self.binary),str(root),str(cap)],input=json.dumps(command)+'\n',capture_output=True,text=True,env=dict(os.environ,RT_WORKLOAD_VIEW_FDS='stale'));self.assertEqual(p.returncode,0,p.stderr)
   return json.loads(p.stdout),(root/'output').read_text()if(root/'output').exists()else None
 def test_fd_survives_exec_but_parent_cloexec_is_unchanged(self):
  code="import os;v=[int(x)for x in os.environ['RT_WORKLOAD_VIEW_FDS'].split(',')];assert v[0]==-1 and v[1]==v[2];print(os.read(v[1],64).decode())"
  r,text=self.run_worker(dict(op='exec',argv=['python3','-c',code],inherit_views=[0,1,2],test_exports=True))
  self.assertEqual(r['errno'],0);self.assertTrue(r['children_drained']);self.assertTrue(r['parent_cloexec']);self.assertEqual(text,'leased data\n')
 def test_ordinary_exec_cannot_inherit_stale_capability_environment(self):
  r,text=self.run_worker(dict(op='exec',argv=['python3','-c',"import os;assert 'RT_WORKLOAD_VIEW_FDS'not in os.environ;print('clean')"]))
  self.assertEqual((r['errno'],text),(0,'clean\n'))
 def test_generic_workload_cannot_invent_task_view_exports(self):
  r,text=self.run_worker(dict(op='exec',argv=['true'],inherit_views=[0]))
  self.assertEqual(r['errno'],-22);self.assertNotIn('pid',r);self.assertIsNone(text)
 def sequence(self,code,extra):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);cap=root/'capability';cap.write_text('leased data');(root/'capability.replacement').write_text('wrong replacement')
   code=code.replace('TEST_DIRECTORY',str(root))
   commands=[dict(op='spawn',argv=['python3','-c',code],inherit_views=[0,1,2],test_exports=True,view_channel=True,stdout=str(root/'output')),*extra,dict(op='join')]
   p=subprocess.run([str(self.binary),str(root),str(cap)],input=''.join(json.dumps(c)+'\n'for c in commands),capture_output=True,text=True,timeout=30)
   self.assertEqual(p.returncode,0,p.stderr);return [json.loads(r)for r in p.stdout.splitlines()],(root/'output').read_text()
 receiver="""import os,struct
readfd,writefd,producer=[int(v)for v in os.environ['RT_WORKLOAD_VIEW_CHANNEL'].split(',')]
data=os.read(readfd,4);descriptor,=struct.unpack('i',data)
assert descriptor>=0
# Host tests cover pipe framing/acknowledgement only. Actual pidfd_getfd and
# CLOEXEC capabilities are exercised by the worker in the KVM experiment.
inherited=[int(v)for v in os.environ['RT_WORKLOAD_VIEW_FDS'].split(',')]
print(os.read(inherited[1],64).decode(),flush=True)
"""
 def test_running_worker_acknowledges_new_lease_slot(self):
  r,text=self.sequence(self.receiver+"os.write(writefd,struct.pack('iI',0,3))\n",[dict(op='offer_view')])
  self.assertEqual(r[1]['retained_offer_leases'],0);self.assertEqual(r[-1]['released_offer_leases'],0);self.assertEqual(r[1]['errno'],0);self.assertEqual(r[1]['view_index'],3);self.assertTrue(r[1]['acknowledged']);self.assertTrue(r[1]['delivered']);self.assertEqual(text,'leased data\n');self.assertTrue(r[-1]['children_drained'])
 def test_lost_reply_closes_channel_without_claiming_worker_selection(self):
  r,text=self.sequence(self.receiver,[dict(op='offer_view'),dict(op='offer_view')])
  self.assertEqual(r[1]['retained_offer_leases'],1);self.assertEqual(r[-1]['released_offer_leases'],1);self.assertEqual(r[-1]['retained_offer_leases'],0);self.assertEqual(r[1]['errno'],-71);self.assertTrue(r[1]['delivered']);self.assertFalse(r[1]['acknowledged']);self.assertEqual(r[2]['errno'],-107);self.assertEqual(text,'leased data\n')
 def test_wrong_ack_index_refuses_and_closes_channel(self):
  r,text=self.sequence(self.receiver+"os.write(writefd,struct.pack('iI',0,99))\n",[dict(op='offer_view'),dict(op='offer_view')])
  self.assertEqual(r[1]['retained_offer_leases'],1);self.assertEqual(r[-1]['released_offer_leases'],1);self.assertEqual(r[1]['errno'],-71);self.assertFalse(r[1]['acknowledged']);self.assertEqual(r[2]['errno'],-107)
 def test_receiver_error_never_claims_ownership(self):
  r,text=self.sequence(self.receiver+"os.write(writefd,struct.pack('iI',-12,3))\n",[dict(op='offer_view')])
  self.assertEqual(r[1]['retained_offer_leases'],1);self.assertEqual(r[-1]['released_offer_leases'],1);self.assertEqual(r[1]['errno'],-12);self.assertFalse(r[1]['acknowledged'])
 def retained_after_reuse(self,detached):
  code="""import os,struct,time
from pathlib import Path
readfd,writefd,producer=[int(v)for v in os.environ['RT_WORKLOAD_VIEW_CHANNEL'].split(',')]
source=os.getppid();descriptor,=struct.unpack('i',os.read(readfd,4))
assert descriptor>=0
"""
  if detached:code+="if os.fork():os._exit(0)\nos.setpgid(0,0)\n"
  code+="""os.write(writefd,struct.pack('iI',0,99))
while not Path('TEST_DIRECTORY/reused').exists():time.sleep(.001)
with open('/proc/%d/fd/%d'%(source,descriptor))as f:assert f.read()=='leased data'
print('private source lease survives reuse',flush=True)
"""
  r,text=self.sequence(code,[dict(op='offer_view'),dict(op='reuse')])
  self.assertEqual(r[1]['errno'],-71);self.assertEqual(r[1]['retained_offer_leases'],1)
  self.assertTrue(r[-1]['children_drained']);self.assertEqual(r[-1]['released_offer_leases'],1);self.assertEqual(r[-1]['retained_offer_leases'],0)
  self.assertEqual(text,'private source lease survives reuse\n')
 def test_lost_ack_source_survives_original_fd_reuse(self):self.retained_after_reuse(False)
 def test_source_lease_survives_leader_exit_until_detached_descendant_drains(self):self.retained_after_reuse(True)
 def test_closed_receiver_does_not_kill_producer(self):
  subprocess.run([str(self.binary),'closed'],check=True,capture_output=True)
 def test_preexisting_pending_sigpipe_is_preserved(self):
  subprocess.run([str(self.binary),'pending'],check=True,capture_output=True)

class ManagerLayout(unittest.TestCase):
 def test_real_manager_elf_matches_default_and_refuses_short_client(self):
  manager=ROOT/'.build/rt-distinct-components-image-20261018-01/cooperative/controller/task_views.bpf.o'
  sdk=ROOT/'.build/rt-distinct-components-image-20261018-01/source'
  if not manager.exists():self.skipTest('active scoped manager ELF was retired; restore inputs.zip to replay')
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);source=root/'shape.c'
   source.write_text('#include "runtime/link/include/cooperative_views.h"\nint main(int argc,char **argv){struct bpf_object *o=bpf_object__open_file(argv[1],0);if(libbpf_get_error(o))return 2;int r=rt_cooperative_manager_shape(o);bpf_object__close(o);return r==atoi(argv[2])?0:1;}\n')
   for define,expected in [([],0),(['-DRT_TASK_EXPORTS=8'],-91)]:
    binary=root/'shape';args=['clang-18','-O2',*define,'-I'+str(ROOT),'-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),str(source),str(ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'),'-lelf','-lz','-lzstd','-o',str(binary)]
    subprocess.run(args,capture_output=True,check=True);subprocess.run([str(binary),str(manager),str(expected)],capture_output=True,check=True)

class PostLaunchReceipts(unittest.TestCase):
 def replay(self,change=None):
  from runtime.link.named_cohort import rows
  data=rows(ROOT/'experiments/rt-live/delivery-20261019-01-data/live/named-commands.csv')
  data=[r for r in data if r['session']=='0']
  commands=[json.loads(r['request'])for r in data];replies=[json.loads(r['reply'])for r in data]
  if change:
   i=next(i for i,r in enumerate(replies)if r.get('acknowledged'));change(commands[i],replies[i])
  return check_replies(commands,replies,scope='task',require_bindings=True)
 def test_real_kvm_post_launch_history(self):self.assertEqual(self.replay()['active'],{})
 def refuses(self,change):
  with self.assertRaises(RuntimeError):self.replay(change)
 def test_missing_acknowledgement(self):self.refuses(lambda c,r:r.pop('acknowledged'))
 def test_wrong_slot(self):self.refuses(lambda c,r:r.update(view_index=0))
 def test_boolean_slot(self):self.refuses(lambda c,r:r.update(view_index=True))
 def test_wrong_candidate(self):self.refuses(lambda c,r:r['offered_view']['bindings'][0].update(candidate=8))
 def test_wrong_version(self):self.refuses(lambda c,r:r['offered_view']['bindings'][0].update(version=8))
 def test_wrong_history(self):self.refuses(lambda c,r:r['offered_view'].update(history=0))
 def test_undelivered_acknowledgement(self):self.refuses(lambda c,r:r.update(delivered=False))

class LateOfferReceipts(unittest.TestCase):
 def replay(self,change=None):
  from runtime.link.named_cohort import rows
  data=rows(ROOT/'experiments/rt-live/late-offer-20261019-01-data/live/named-commands.csv')
  commands=[json.loads(r['request'])for r in data];replies=[json.loads(r['reply'])for r in data]
  if change:change(commands,replies)
  return check_replies(commands,replies,scope='task',require_bindings=True)
 def test_lost_ack_is_possible_ownership_not_successful_selection(self):
  result=self.replay();self.assertEqual(result['active'],{})
  offers=result['uncertain_workload_views'];self.assertEqual(len(offers),1)
  self.assertEqual({v['candidate']for v in offers[0]['bindings']},{4,5})
  self.assertEqual({v['version']for v in offers[0]['bindings']},{3})
 def refuses(self,change):
  with self.assertRaises(RuntimeError):self.replay(change)
 def test_premature_source_release_refuses(self):self.refuses(lambda c,r:r[4].update(retained_offer_leases=0))
 def test_boolean_lease_count_refuses(self):self.refuses(lambda c,r:r[4].update(retained_offer_leases=True))
 def test_drain_must_release_lease(self):self.refuses(lambda c,r:r[13].update(retained_offer_leases=1))
 def test_drain_release_count_matches(self):self.refuses(lambda c,r:r[13].update(released_offer_leases=0))
 def test_missing_drain_lease_receipt_refuses(self):self.refuses(lambda c,r:r[13].pop('retained_offer_leases'))
 def test_lost_ack_cannot_claim_selection(self):self.refuses(lambda c,r:r[4].update(acknowledged=True))
 def test_uncertain_offer_cannot_borrow_another_workload(self):self.refuses(lambda c,r:r[4].update(pid=999999))

if __name__=='__main__':unittest.main()
