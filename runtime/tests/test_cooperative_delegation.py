"""Actual pipe/file leases and owner controls; no host BPF execution."""
import os,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
class Delegation(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
  sdk=Path(os.environ.get('RT_TEST_SDK',ROOT/'.build/rt-distinct-components-image-20261018-01/source'))
  lib=Path(os.environ.get('RT_TEST_LIBBPF',ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'))
  if not(sdk/'tools/lib/bpf/bpf.h').exists()or not lib.exists():raise unittest.SkipTest('retained SDK missing')
  source=cls.root/'test.c';cls.binary=cls.root/'test'
  source.write_text(r'''
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/wait.h>
#include "runtime/link/include/cooperative_views.h"
int main(int argc,char**argv){
 int mode=atoi(argv[1]),wire[2],ack[2];if(pipe2(wire,O_CLOEXEC)||pipe2(ack,O_CLOEXEC))return 1;
 int fd=memfd_create("view-transport-control",MFD_CLOEXEC);if(fd<0||write(fd,"graph",5)!=5)return 2;
 struct rt_cooperative_views v={};v.owner=(struct rt_task_view_owner)RT_TASK_VIEW_OWNER_INITIALIZER;v.owner.initialized=syscall(SYS_gettid);v.owner.record=&v.owner;
 v.descriptors=malloc(sizeof(int));v.descriptors[0]=fd;v.count=1;unsigned index=99;
 struct rt_cooperative_transfer t={};
 if(mode==0){
  if(rt_cooperative_delegate_begin(&v,0,wire[1],&t)||rt_cooperative_retire(&v,0))return 3;
  int reused=memfd_create("different-file",MFD_CLOEXEC);if(reused!=fd||write(reused,"wrong",5)!=5)return 24;
  struct rt_view_offer queued;if(read(wire[0],&queued,sizeof(queued))!=sizeof(queued)||queued.descriptor!=t.descriptor)return 25;
  int incoming=dup(queued.descriptor);char text[6]={};
  if(incoming<0||pread(incoming,text,5,0)!=5||strcmp(text,"graph")||!(fcntl(t.descriptor,F_GETFD)&FD_CLOEXEC))return 4;
  struct rt_view_ack reply={0,3};if(rt_view_write(ack[1],&reply,sizeof(reply))||rt_cooperative_delegate_finish(&t,ack[0],3)||t.owner)return 5;
  if(pread(incoming,text,5,0)!=5)return 6;close(incoming);close(reused);
 }else if(mode==1){
  if(rt_cooperative_delegate_begin(&v,0,wire[1],&t))return 7;int pin=t.descriptor;
  struct rt_view_ack reply={0,9};if(rt_view_write(ack[1],&reply,sizeof(reply))||rt_cooperative_delegate_finish(&t,ack[0],3)!=-EPROTO||!t.owner||fcntl(pin,F_GETFD)<0)return 8;
  if(write(ack[1],"x",1)!=1||rt_cooperative_delegate_finish(&t,ack[0],3)!=-EPROTO||fcntl(pin,F_GETFD)<0)return 9;
  // The simulated receiver is drained;release only after that boundary.
  close(wire[0]);wire[0]=-1;if(rt_cooperative_delegate_release(&t)||fcntl(pin,F_GETFD)!=-1)return 10;
 }else if(mode==2){
  if(rt_view_send(wire[1],-2)||rt_cooperative_import(&v,wire[0],ack[1],-1,&index)!=-EPROTO||v.count!=1)return 11;
  struct rt_view_ack reply;if(read(ack[0],&reply,sizeof(reply))!=sizeof(reply)||reply.error!=-EPROTO)return 12;
  if(rt_view_send(wire[1],-1)||rt_cooperative_import(&v,wire[0],ack[1],-1,&index)||index!=1||v.descriptors[index]!=-1)return 13;
 }else if(mode==3){
  if(rt_cooperative_delegate_begin(&v,0,wire[1],&t))return 14;pid_t child=fork();if(child<0)return 15;
  if(!child)_exit(rt_cooperative_delegate_release(&t)==-EXDEV&&rt_cooperative_delegate_finish(&t,ack[0],0)==-EXDEV&&rt_cooperative_import(&v,wire[0],ack[1],-1,&index)==-EXDEV?0:1);
  int status;if(waitpid(child,&status,0)!=child||status||fcntl(t.descriptor,F_GETFD)<0)return 16;rt_cooperative_delegate_release(&t);
 }else if(mode==4){
  if(rt_view_send(wire[1],-1))return 17;v.owner.active=1;
  if(rt_cooperative_delegate_begin(&v,0,wire[1],&t)!=-EBUSY||rt_cooperative_import(&v,wire[0],ack[1],-1,&index)!=-EBUSY||v.count!=1)return 18;
  v.owner.active=0;if(rt_cooperative_import(&v,wire[0],ack[1],-1,&index)||index!=1)return 19;
 }else if(mode==5){
  if(rt_cooperative_delegate_begin(&v,3,wire[1],&t)!=-EINVAL||t.owner||rt_cooperative_import(&v,wire[0],ack[1],-1,NULL)!=-EINVAL)return 20;
  v.descriptors[0]=-2;if(rt_cooperative_delegate_begin(&v,0,wire[1],&t)!=-EBADF||t.owner)return 21;
 }else if(mode==6){
  close(wire[0]);wire[0]=-1;
  if(rt_cooperative_delegate_begin(&v,0,wire[1],&t)!=-EPIPE||!t.owner||fcntl(t.descriptor,F_GETFD)<0)return 22;
  if(rt_cooperative_delegate_release(&t))return 23;
 }else if(mode==7){
  if(rt_cooperative_delegate_begin(&v,0,wire[1],&t))return 26;
  int pin=t.descriptor;struct rt_cooperative_transfer copy=t;
  if(rt_cooperative_delegate_release(&copy)!=-EXDEV||fcntl(pin,F_GETFD)<0||!t.owner||!copy.owner)return 27;
  if(rt_cooperative_delegate_release(&t)||fcntl(pin,F_GETFD)!=-1)return 28;
  int reused=memfd_create("unrelated-resource",MFD_CLOEXEC);if(reused!=pin)return 29;
  if(rt_cooperative_delegate_release(&copy)!=-EXDEV||fcntl(reused,F_GETFD)<0)return 30;
  close(reused);
 }else if(mode==8){
  if(rt_cooperative_delegate_begin(&v,0,wire[1],&t))return 31;
  int pin=t.descriptor;struct rt_cooperative_transfer copy=t;
  struct rt_view_ack reply={0,3};if(rt_view_write(ack[1],&reply,sizeof(reply)))return 32;
  if(rt_cooperative_delegate_finish(&copy,ack[0],3)!=-EXDEV||fcntl(pin,F_GETFD)<0)return 33;
  if(rt_cooperative_delegate_finish(&t,ack[0],3)||t.owner||fcntl(pin,F_GETFD)!=-1)return 34;
 }
 if(mode!=0)close(fd);free(v.descriptors);for(int i=0;i<2;++i){if(wire[i]>=0)close(wire[i]);close(ack[i]);}return 0;
}
''')
  args=['clang-18','-O2','-I'+str(ROOT),'-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),str(source),str(lib),'-lelf','-lz','-lzstd','-o',str(cls.binary)]
  p=subprocess.run(args,capture_output=True,text=True);assert p.returncode==0,p.stderr
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def run_case(self,mode):
  p=subprocess.run([str(self.binary),str(mode)],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr)
 def test_sender_retirement_does_not_destroy_queued_capability(self):self.run_case(0)
 def test_lost_or_wrong_acknowledgement_retains_source_lease(self):self.run_case(1)
 def test_malformed_offer_refuses_and_native_offer_imports(self):self.run_case(2)
 def test_fork_cannot_use_copied_owner_or_steal_queued_message(self):self.run_case(3)
 def test_pending_trial_leaves_message_queued(self):self.run_case(4)
 def test_bad_slot_and_output_refuse_before_receive(self):self.run_case(5)
 def test_closed_peer_is_error_not_sigpipe(self):self.run_case(6)
 def test_same_thread_copy_cannot_release_original_or_reused_descriptor(self):self.run_case(7)
 def test_same_thread_copy_cannot_consume_original_acknowledgement(self):self.run_case(8)
if __name__=='__main__':unittest.main()
