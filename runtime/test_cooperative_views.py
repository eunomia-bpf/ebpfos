"""Real worker fd transfer and retained KVM capability-receipt controls."""
import copy,json,os,subprocess,tempfile,unittest
from pathlib import Path
from runtime.transactions import check_replies
ROOT=Path(__file__).resolve().parents[1]

class CapabilityReceipts(unittest.TestCase):
 def replay(self,change=None):
  from runtime.named_cohort import rows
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
#include "runtime/host/workload.h"
int main(int argc,char **argv){int fd=open(argv[2],O_RDONLY|O_CLOEXEC);if(fd<0)return 2;
 RtLinkWorkload work;std::string line;std::vector<int> exports{-1,fd,fd};
 while(std::getline(std::cin,line)){auto v=llvm::json::parse(line);if(!v)return 2;auto &c=*v->getAsObject();
 auto result=work.start(c,argv[1],false,c.getBoolean("test_exports").value_or(false)?&exports:nullptr);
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

class ManagerLayout(unittest.TestCase):
 def test_real_manager_elf_matches_default_and_refuses_short_client(self):
  manager=ROOT/'.build/rt-distinct-components-image-20261018-01/cooperative/controller/task_views.bpf.o'
  sdk=ROOT/'.build/rt-distinct-components-image-20261018-01/source'
  if not manager.exists():self.skipTest('active scoped manager ELF was retired; restore inputs.zip to replay')
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);source=root/'shape.c'
   source.write_text('#include "runtime/include/cooperative_views.h"\nint main(int argc,char **argv){struct bpf_object *o=bpf_object__open_file(argv[1],0);if(libbpf_get_error(o))return 2;int r=rt_cooperative_manager_shape(o);bpf_object__close(o);return r==atoi(argv[2])?0:1;}\n')
   for define,expected in [([],0),(['-DRT_TASK_EXPORTS=8'],-91)]:
    binary=root/'shape';args=['clang-18','-O2',*define,'-I'+str(ROOT),'-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),str(source),str(ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'),'-lelf','-lz','-lzstd','-o',str(binary)]
    subprocess.run(args,capture_output=True,check=True);subprocess.run([str(binary),str(manager),str(expected)],capture_output=True,check=True)

if __name__=='__main__':unittest.main()
