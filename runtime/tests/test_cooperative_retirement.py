"""Actual public C API, real fd aliases and a foreign CLONE_FILES task; no host BPF."""
import os,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

class CapabilityRetirement(unittest.TestCase):
 def test_shared_fd_owner_and_independent_trial_pins(self):
  sdk=Path(os.environ.get('RT_TEST_SDK',ROOT/'.build/rt-distinct-components-image-20261018-01/source'))
  libbpf=Path(os.environ.get('RT_TEST_LIBBPF',ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'))
  if not(sdk/'tools/lib/bpf/bpf.h').exists()or not libbpf.exists():self.skipTest('retained SDK/libbpf missing')
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);source=root/'retire.c';binary=root/'retire'
   source.write_text(r'''
#define _GNU_SOURCE
#include <sched.h>
#include <string.h>
#include <sys/wait.h>
#include "runtime/link/include/cooperative_views.h"
static int foreign(void *opaque){return rt_cooperative_retire(opaque,0)==-EXDEV?0:1;}
int main(void){
 struct rt_cooperative_views state={};
 if(rt_cooperative_retire(&state,0)!=-EINVAL)return 1;
 int fd=open("/dev/null",O_RDONLY|O_CLOEXEC);if(fd<0)return 2;
 int slots[]={fd,fd,-1};state.descriptors=slots;state.count=3;
 state.owner=(struct rt_task_view_owner){.current=dup(fd),.previous=dup(fd),.active=1,.initialized=syscall(SYS_gettid),.record=&state.owner};
 if(state.owner.current<0||state.owner.previous<0)return 3;
 struct rt_task_view_owner saved=state.owner;
 char *stack=malloc(65536);if(!stack)return 4;
 pid_t task=clone(foreign,stack+65536,CLONE_FILES|SIGCHLD,&state);int status=0;
 if(task<0||waitpid(task,&status,0)!=task||status||fcntl(fd,F_GETFD)<0)return 5;
 free(stack);
 if(rt_cooperative_retire(&state,3)!=-EINVAL||slots[0]!=fd||slots[1]!=fd)return 6;
 if(rt_cooperative_retire(&state,0)||slots[0]!=-2||fcntl(fd,F_GETFD)<0)return 7;
 if(rt_cooperative_retire(&state,0)!=-EBADF)return 8;
 if(rt_cooperative_retire(&state,1)||slots[1]!=-2||fcntl(fd,F_GETFD)!=-1||errno!=EBADF)return 9;
 if(memcmp(&saved,&state.owner,sizeof(saved))||fcntl(saved.current,F_GETFD)<0||fcntl(saved.previous,F_GETFD)<0)return 10;
 if(rt_cooperative_retire(&state,2)||slots[2]!=-2)return 11;
 state.owner.active=0;
 if(rt_cooperative_begin(&state,0)!=-EBADF||state.owner.active||state.owner.current!=saved.current)return 12;
 close(saved.current);close(saved.previous);return 0;
}
''')
   p=subprocess.run(['clang-18','-O2','-I'+str(ROOT),'-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),str(source),str(libbpf),'-lelf','-lz','-lzstd','-o',str(binary)],capture_output=True,text=True)
   self.assertEqual(p.returncode,0,p.stderr)
   p=subprocess.run([str(binary)],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr)

if __name__=='__main__':unittest.main()
