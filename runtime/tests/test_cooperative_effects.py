"""Real resource ownership/CLONE_FILES diagnostics; no host BPF execution claim."""
import os,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

class ResourceOwnership(unittest.TestCase):
 def test_foreign_shared_fd_table_and_retry_tombstones(self):
  sdk=Path(os.environ.get('RT_TEST_SDK',ROOT/'.build/rt-distinct-components-image-20261018-01/source'))
  libbpf=Path(os.environ.get('RT_TEST_LIBBPF',ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'))
  if not(sdk/'tools/lib/bpf/bpf.h').exists()or not libbpf.exists():self.skipTest('retained SDK/libbpf missing')
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);source=root/'resources.c';binary=root/'resources'
   source.write_text(r'''
#define _GNU_SOURCE
#include <sched.h>
#include <string.h>
#include <sys/wait.h>
#include "runtime/link/include/cooperative_effects.h"
static int foreign(void *opaque){return rt_cooperative_effect_unwind(opaque)==-EXDEV?0:1;}
int main(void){
 struct rt_cooperative_effect_trial empty={};
 if(rt_cooperative_effect_unwind(&empty)!=-EINVAL)return 1;
 char path[]="/tmp/rt-resource-owner-XXXXXX",data[4096]={};int fd=mkstemp(path);unlink(path);
 if(fd<0||write(fd,data,sizeof(data))!=sizeof(data))return 2;
 void *original=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,0);if(original==MAP_FAILED)return 3;
 /* Supply only the view owner's host diagnostic state. Begin/select/restore
  * remain unexecuted; the separate KVM pair tests those paths. */
 struct rt_cooperative_views views={};views.owner.initialized=syscall(SYS_gettid);views.owner.record=&views.owner;views.owner.active=views.owner.published=1;
 struct rt_cooperative_resource records[3]={};
 struct rt_cooperative_effect_trial trial={.views=&views,.records=records,.capacity=3};
 void *refused=NULL,*a=NULL,*b=NULL;int duplicate=-1,extra=-1;
 if(rt_cooperative_effect_map(&trial,original,4096,PROT_READ,MAP_FIXED|MAP_SHARED,fd,0,&refused)!=-EINVAL||refused)return 4;
 if(rt_cooperative_effect_dup(&trial,fd,&duplicate)||rt_cooperative_effect_map(&trial,NULL,4096,PROT_READ,MAP_SHARED,duplicate,0,&a)||rt_cooperative_effect_map(&trial,NULL,4096,PROT_READ,MAP_SHARED,duplicate,0,&b))return 5;
 if(rt_cooperative_effect_dup(&trial,fd,&extra)!=-ENOSPC||extra!=-1)return 6;
 char *stack=malloc(65536);if(!stack)return 7;
 pid_t child=clone(foreign,stack+65536,CLONE_FILES|SIGCHLD,&trial);int status=0;
 if(child<0||waitpid(child,&status,0)!=child||status||fcntl(duplicate,F_GETFD)<0)return 8;free(stack);
 if(rt_cooperative_effect_unwind(&trial)||trial.count||!trial.aborting)return 9;
 unsigned char resident;errno=0;if(mincore(a,4096,&resident)!=-1||errno!=ENOMEM)return 10;
 errno=0;if(mincore(b,4096,&resident)!=-1||errno!=ENOMEM)return 11;
 errno=0;if(fcntl(duplicate,F_GETFD)!=-1||errno!=EBADF||mincore(original,4096,&resident))return 12;
 int reused=fcntl(fd,F_DUPFD_CLOEXEC,duplicate);if(reused!=duplicate)return 13;
 if(rt_cooperative_effect_unwind(&trial)||fcntl(reused,F_GETFD)<0)return 14;
 if(rt_cooperative_effect_finish(&trial,1)!=-EOWNERDEAD||rt_cooperative_effect_dup(&trial,fd,&extra)!=-EOWNERDEAD)return 15;
 if(rt_cooperative_effect_recover(&trial,"/missing-manager")!=-EINVAL||!trial.views)return 16;
 close(reused);munmap(original,4096);close(fd);return 0;
}
''')
   command=['clang-18','-O2','-I'+str(ROOT),'-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),str(source),str(libbpf),'-lelf','-lz','-lzstd','-o',str(binary)]
   result=subprocess.run(command,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)
   result=subprocess.run([str(binary)],capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)

if __name__=='__main__':unittest.main()
