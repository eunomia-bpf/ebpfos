"""Actual cold owner API and real descriptors; no host BPF dispatch."""
import os,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

class TaskOwnerAlias(unittest.TestCase):
 def test_copied_journal_refuses_before_dispatch_or_descriptor_release(self):
  sdk=Path(os.environ.get('RT_TEST_SDK',ROOT/'.build/rt-distinct-components-image-20261018-01/source'))
  lib=Path(os.environ.get('RT_TEST_LIBBPF',ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'))
  if not(sdk/'tools/lib/bpf/bpf.h').exists()or not lib.exists():self.skipTest('retained SDK/libbpf missing')
  with tempfile.TemporaryDirectory()as tmp:
   root=Path(tmp);source=root/'test.c';binary=root/'test'
   source.write_text(r'''
#define _GNU_SOURCE
#include <sys/mman.h>
#include <string.h>
#include "runtime/link/include/cooperative_views.h"
int main(void){
 int fd=memfd_create("task-journal",MFD_CLOEXEC);if(fd<0)return 1;
 struct rt_task_view_owner owner={.current=dup(fd),.previous=dup(fd),.active=1,.initialized=syscall(SYS_gettid),.published=1,.record=&owner};
 if(owner.current<0||owner.previous<0)return 2;
 struct rt_task_view_owner copy=owner,saved=owner;int previous=owner.previous;
 if(rt_task_view_owner_check(&owner)||rt_task_view_owner_check(&copy)!=-EXDEV)return 3;
 if(rt_task_view_trial_finish(&copy,NULL,1)!=-EXDEV||fcntl(previous,F_GETFD)<0)return 4;
 if(rt_task_view_trial_finish(&copy,NULL,0)!=-EXDEV||rt_task_view_trial_begin(&copy,NULL,-1)!=-EXDEV||rt_task_view_owner_choose(&copy,NULL,-1)!=-EXDEV||rt_task_view_owner_init(&copy,NULL)!=-EXDEV||rt_task_view_owner_close(&copy,NULL)!=-EXDEV)return 5;
 if(memcmp(&owner,&saved,sizeof(owner))||fcntl(owner.current,F_GETFD)<0||fcntl(previous,F_GETFD)<0)return 6;
 // Committing an acknowledged trial dispatches no BPF; the actual owner alone
 // owns its backup. Real rollback dispatch is checked by the paired KVM run.
 if(rt_task_view_trial_finish(&owner,NULL,1)||fcntl(previous,F_GETFD)>=0)return 7;
 int unrelated=memfd_create("unrelated-file",MFD_CLOEXEC);if(unrelated!=previous)return 8;
 if(rt_task_view_trial_finish(&copy,NULL,1)!=-EXDEV||fcntl(unrelated,F_GETFD)<0)return 9;
 struct rt_cooperative_views outer={.owner=owner};
 if(rt_cooperative_retire(&outer,0)!=-EXDEV||rt_cooperative_close(&outer)!=-EXDEV)return 10;
 close(unrelated);close(owner.current);close(fd);return 0;
}
''')
   built=subprocess.run(['clang-18','-O2','-I'+str(ROOT),'-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),str(source),str(lib),'-lelf','-lz','-lzstd','-o',str(binary)],capture_output=True,text=True)
   self.assertEqual(built.returncode,0,built.stderr)
   result=subprocess.run([str(binary)],capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)

if __name__=='__main__':unittest.main()
