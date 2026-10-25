"""Run the public C API's preparation/ownership failures without host BPF dispatch."""
import os,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

class RecoveryPreparation(unittest.TestCase):
    def test_actual_api_retains_descriptors_and_rejects_foreign_owner(self):
        sdk=Path(os.environ.get('RT_TEST_SDK',ROOT/'.build/rt-distinct-components-image-20261018-01/source'))
        libbpf=Path(os.environ.get('RT_TEST_LIBBPF',ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'))
        if not(sdk/'tools/lib/bpf/bpf.h').exists()or not libbpf.exists():self.skipTest('retained runtime SDK/libbpf not available')
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);source=root/'control.c';binary=root/'control'
            source.write_text(r'''
#include <string.h>
#include <sys/wait.h>
#include "runtime/link/include/cooperative_views.h"
int main(void){
 struct rt_cooperative_views state={};
 if(rt_cooperative_recover(&state,"/no-rt-recovery-manager")!=-EINVAL)return 1;
 state.owner=(struct rt_task_view_owner)RT_TASK_VIEW_OWNER_INITIALIZER;
 state.owner.initialized=syscall(SYS_gettid);state.owner.record=&state.owner;
 if(rt_cooperative_recover(&state,"/no-rt-recovery-manager")!=-EINVAL)return 2;
 state.owner.active=state.owner.published=1;
 if(rt_cooperative_recover(&state,"/no-rt-recovery-manager")!=-EINVAL)return 3;
 state.owner.published=0;
 state.owner.current=open("/dev/null",O_RDONLY|O_CLOEXEC);
 state.owner.previous=dup(state.owner.current);
 if(state.owner.current<0||state.owner.previous<0)return 4;
 struct rt_task_view_owner saved=state.owner;
 if(rt_cooperative_recover(&state,"/no-rt-recovery-manager")!=-ENOENT||
    memcmp(&saved,&state.owner,sizeof(saved))||state.manager||
    fcntl(saved.current,F_GETFD)<0||fcntl(saved.previous,F_GETFD)<0)return 5;
 pid_t child=fork();if(child<0)return 6;
 if(!child)_exit(rt_cooperative_recover(&state,"/no-rt-recovery-manager")==-EXDEV?0:7);
 int status=0;if(waitpid(child,&status,0)!=child||status)return 8;
 if(fcntl(saved.current,F_GETFD)<0||fcntl(saved.previous,F_GETFD)<0)return 9;
 close(saved.current);close(saved.previous);return 0;
}
''')
            built=subprocess.run(['clang-18','-O2','-I'+str(ROOT),'-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),str(source),str(libbpf),'-lelf','-lz','-lzstd','-o',str(binary)],capture_output=True,text=True)
            self.assertEqual(built.returncode,0,built.stderr)
            result=subprocess.run([str(binary)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)

if __name__=='__main__':unittest.main()
