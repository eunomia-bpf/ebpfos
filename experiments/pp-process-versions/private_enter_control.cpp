// SPDX-License-Identifier: GPL-2.0-only
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <pthread.h>
#include <sched.h>
#include <fcntl.h>
#include <grp.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include "abi.h"
#include "aligned.h"
#include "../rt-live/function_views_client.h"
#include "../rt-live/function_view_process.h"
extern bpf_object *pp_rt_manager;
#define CHECK(value) do{if(!(value)){printf("private-error,%d,%d\n",__LINE__,errno);return 100;}}while(0)
static int token(int fd,char value,bool sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))==1&&actual==value;}
static int expected(unsigned version,unsigned shared,unsigned long address)
{return version==0||(version==2&&(!shared||(address&65535)))?-22:0;}
static int generation(int fd)
{
 char path[80],buffer[1024];snprintf(path,sizeof(path),"/proc/thread-self/fdinfo/%d",fd);
 int input=open(path,O_RDONLY);if(input<0)return -1;
 int length=read(input,buffer,sizeof(buffer)-1);close(input);if(length<0)return -1;buffer[length]=0;
 char *p=strstr(buffer,"generation:\t");return p?atoi(p+12):-1;
}
static unsigned char *mapping(int device,unsigned shared,unsigned kind)
{
 unsigned long length=PP_ALIGNED_LENGTH+131072;
 void *reservation=mmap(nullptr,length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(reservation==MAP_FAILED)return (unsigned char*)MAP_FAILED;
 unsigned long start=((unsigned long)reservation+65535)&~65535UL;if(kind)start+=61440;
 int file=open("/file-store/launch-policy",O_RDWR);if(file<0)return (unsigned char*)MAP_FAILED;
 auto *p=(unsigned char*)mmap((void*)start,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,(shared?MAP_SHARED:MAP_PRIVATE)|MAP_FIXED,file,0);close(file);
 if(p==MAP_FAILED)return p;
 if(start>(unsigned long)reservation)munmap(reservation,start-(unsigned long)reservation);
 unsigned long end=start+PP_ALIGNED_LENGTH,limit=(unsigned long)reservation+length;if(end<limit)munmap((void*)end,limit-end);
 pp_file_bind request={start,PP_ALIGNED_LENGTH};if(ioctl(device,PP_FILE_BIND,&request)){munmap(p,PP_ALIGNED_LENGTH);return (unsigned char*)MAP_FAILED;}return p;
}
static int credentials()
{return syscall(SYS_setgroups,0,nullptr)||syscall(SYS_setresgid,1000,1000,1000)||syscall(SYS_setresuid,1000,1000,1000);}
struct child_request {unsigned mode,test,files,version;int source,device,input,output,sentinel;unsigned char *mapping;};
static int shared_child(void *argument)
{
 const auto &r=*(child_request*)argument;
 if(setpgid(0,0)||credentials())_exit(1);
 r.mapping[1048576]=0x70+r.test;
 errno=0;int result=r.mode?rt_function_view_enter_private(r.source,PP_PROCESS_VIEW_FD):rt_function_view_enter(r.source,PP_PROCESS_VIEW_FD),error=errno;
 int gen=generation(PP_PROCESS_VIEW_FD),changed=-1;
 if(r.mode?(result!=-1||error!=EINVAL):result!=PP_PROCESS_VIEW_FD)_exit(2);
 if(!r.mode){changed=ioctl(r.device,PP_FILE_REBIND);if(changed<=0)_exit(3);}
 if(fcntl(r.sentinel,F_SETFD,FD_CLOEXEC))_exit(4);
 printf("private-child,%u,%u,%u,%d,%d,%d,%d,%ld,%d,%d,%u,%d,1000,1000\n",r.mode,r.test,r.files,result,error,gen,changed,syscall(SYS_gettid),getpid(),getpgrp(),r.version,getppid());
 if(!token(r.output,'s',true)||!token(r.input,'x',false))_exit(5);_exit(0);
}
struct observation {int ready[2],finish[2];int mode,gen,flags,tid;};
static void *observe_thread(void *argument)
{
 auto &r=*(observation*)argument;
 if(!token(r.ready[0],'a',false))return (void*)1;
 r.gen=generation(PP_PROCESS_VIEW_FD);r.flags=fcntl(200,F_GETFD);r.tid=syscall(SYS_gettid);
 return token(r.finish[1],'b',true)?nullptr:(void*)1;
}
struct exec_request {unsigned group;int source,device,input,output;unsigned char *mapping;};
static int exec_child(void *argument)
{
 const auto &r=*(exec_request*)argument;
 if(!token(r.input,'v',false))_exit(1);
 if(setpgid(0,0)||credentials())_exit(1);
 r.mapping[1048576+8*r.group]=0x80+r.group;
 errno=0;int result=rt_function_view_enter_private(r.source,PP_PROCESS_VIEW_FD),error=errno;
 printf("private-before-exec,%u,%d,%d,%d,%d\n",r.group,getpid(),result,error,generation(PP_PROCESS_VIEW_FD));
 if(result!=-1||error!=EINVAL||rt_function_view_enter(r.source,PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(2);
 char command[256];snprintf(command,sizeof(command),"exec /private-enter-exec 1 0 %u %u %u 0 %d %d %d",r.group,r.group+1,r.group+1,r.device,r.input,r.output);
 execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
}
int pp_private_enter_main(bool compiled)
{
 alarm(90);auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);CHECK(!libbpf_get_error(types));
 unsigned native=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);CHECK(native);
 int device=open("/dev/pp-versions",O_RDWR),file=open("/file-store/launch-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 CHECK(device>=0&&file>=0&&!ftruncate(file,PP_ALIGNED_LENGTH)&&!fchown(file,1000,1000)&&dup2(file,200)==200);
 int views[3];bpf_object *objects[3]={};
 for(unsigned version=0;version<3;version++){
  pp_view_create request{};request.source={-1,native,0,version};
  if(compiled){
   static char log[1<<20];memset(log,0,sizeof(log));
   LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
   objects[version]=bpf_object__open_file(version==2?"/aligned.o":version?"/allow.o":"/deny.o",&options);
   int error=libbpf_get_error(objects[version]);if(!error)error=bpf_object__load(objects[version]);
   std::ofstream("/output/private-"+std::to_string(version)+".verifier")<<log;CHECK(!error);
   request.source.program=bpf_program__fd(bpf_object__next_program(objects[version],nullptr));
   request.source.compiled_function=btf__find_by_name_kind(bpf_object__btf(objects[version]),"special_mapping_split",BTF_KIND_FUNC);
   rt_function_view_request publication{};publication.generation=version;publication.program_type=BPF_PROG_TYPE_RAW_TRACEPOINT;
   publication.source_bytes=sizeof(publication.sources[0]);publication.sources[0]={(unsigned)request.source.program,native,request.source.compiled_function};
   CHECK(!rt_function_view_publish(pp_rt_manager,&publication)&&publication.result>=0);views[version]=publication.result;
   bpf_prog_info info{};unsigned size=sizeof(info);CHECK(!bpf_obj_get_info_by_fd(request.source.program,&info,&size));
   printf("private-loaded,%u,%u,%u,%u\n",version,info.id,info.verified_insns,info.nr_func_info);
  }else{CHECK(!ioctl(device,PP_VIEW_CREATE,&request));views[version]=request.descriptor;}
 }
 for(unsigned mode=0;mode<2;mode++)for(unsigned test=0;test<3;test++)for(unsigned files=0;files<2;files++){
  unsigned before=test,after=(test+1)%3,shared=test==2,kind=test!=0;
  CHECK(rt_function_view_enter_private(views[before],PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD&&!fcntl(200,F_SETFD,0));
  unsigned char *p=mapping(device,shared,kind);CHECK(p!=MAP_FAILED);
  void *stack=mmap(nullptr,1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);CHECK(stack!=MAP_FAILED);
  int input[2],output[2];CHECK(!pipe(input)&&!pipe(output));
  child_request request={mode,test,files,after,views[after],device,input[0],output[1],200,p};
  pid_t child=clone(shared_child,(char*)stack+1024*1024,CLONE_VM|SIGCHLD|(files?CLONE_FILES:0),&request);CHECK(child>0);
  CHECK(token(output[0],'s',false)&&generation(PP_PROCESS_VIEW_FD)==(int)before&&p[1048576]==0x70+test);
  int flags=fcntl(200,F_GETFD);CHECK(flags==(mode&&files?FD_CLOEXEC:0));
  unsigned effective=mode?before:after;unsigned long address=(unsigned long)p+4096;int want=expected(effective,shared,address);
  for(unsigned window=0;window<32;window++){
   pp_file_measure sample{};sample.address=(unsigned long)p;CHECK(!ioctl(device,PP_FILE_MEASURE,&sample)&&sample.result.calls==1024&&sample.result.sum==1024*want);
   printf("private-cost,%u,%u,%u,%u,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",mode,test,files,before,effective,shared,kind,window,address,
    (unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
  }
  errno=0;int rc=mprotect((void*)address,65536,PROT_READ),error=errno;
  int result=rc==-1&&error==EINVAL?-22:rc==0?0:1;CHECK(result==want);
  if(!result)CHECK(!mprotect((void*)address,65536,PROT_READ|PROT_WRITE));
  auto *alias=(unsigned char*)mmap(nullptr,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);CHECK(alias!=MAP_FAILED&&alias[1048576]==(shared?0x70+test:0));
  p[1048576]=0;CHECK(!munmap(alias,PP_ALIGNED_LENGTH));
  printf("private-parent,%u,%u,%u,%u,%u,%u,%u,%d,%d,%d,%u,1\n",mode,test,files,before,effective,shared,kind,result,expected(before,shared,address),flags,child);
  CHECK(token(input[1],'x',true));int status=0;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));
  for(int fd:input)close(fd);for(int fd:output)close(fd);CHECK(!munmap(stack,1024*1024)&&!munmap(p,PP_ALIGNED_LENGTH));
 }
 for(unsigned mode=0;mode<2;mode++){
  CHECK(rt_function_view_enter_private(views[0],PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD&&!fcntl(200,F_SETFD,0));
  observation r{};r.mode=mode;CHECK(!pipe(r.ready)&&!pipe(r.finish));pthread_t thread;
  CHECK(!pthread_create(&thread,nullptr,observe_thread,&r));errno=0;
  int result=mode?rt_function_view_enter_private(views[1],PP_PROCESS_VIEW_FD):rt_function_view_enter(views[1],PP_PROCESS_VIEW_FD),error=errno;
  CHECK(mode?(result==-1&&error==EINVAL):result==PP_PROCESS_VIEW_FD);
  CHECK(!fcntl(200,F_SETFD,FD_CLOEXEC)&&token(r.ready[1],'a',true)&&token(r.finish[0],'b',false));
  void *returned;CHECK(!pthread_join(thread,&returned)&&!returned&&r.gen==0&&r.flags==(mode?FD_CLOEXEC:0));
  int caller=generation(PP_PROCESS_VIEW_FD);CHECK(caller==(mode?0:1));
  printf("private-thread,%u,%d,%d,%d,%d,%d,%d,%ld,%d,1\n",mode,result,error,caller,r.gen,r.flags,getpid(),syscall(SYS_gettid),r.tid);
  for(int fd:r.ready)close(fd);for(int fd:r.finish)close(fd);
 }
 CHECK(rt_function_view_enter_private(views[0],PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
 auto *parent=mapping(device,0,0);CHECK(parent!=MAP_FAILED);exec_request requests[2];int pipes[2][2][2];void *stacks[2];pid_t children[2];
 for(unsigned group=0;group<2;group++){
  CHECK(!pipe(pipes[group][0])&&!pipe(pipes[group][1]));stacks[group]=mmap(nullptr,1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);CHECK(stacks[group]!=MAP_FAILED);
 }
 for(unsigned group=0;group<2;group++){
  requests[group]={group,views[group+1],device,pipes[group][0][0],pipes[group][1][1],parent};
  children[group]=clone(exec_child,(char*)stacks[group]+1024*1024,CLONE_VM|CLONE_FILES|SIGCHLD,&requests[group]);CHECK(children[group]>0);
 }
 /* CLONE_VM alone does not give glibc separate TLS/stdio ownership. Serialize
  * this launch code until exec installs each child's own userspace runtime. */
 for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][0][1],'v',true)&&token(pipes[group][1][0],'t',false));
 pp_file_measure sample{};sample.address=(unsigned long)parent;CHECK(!ioctl(device,PP_FILE_MEASURE,&sample)&&sample.result.sum==-22528&&generation(PP_PROCESS_VIEW_FD)==0);
 CHECK(parent[1048576]==0x80&&parent[1048584]==0x81);
 printf("private-exec-parent,0,%llu,%lld,128,129,1\n",(unsigned long long)sample.result.calls,(long long)sample.result.sum);
 for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][0][1],'g',true));
 for(unsigned map=0;map<4;map++)for(char stage:std::string("ac")){
  for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][1][0],stage,false));
  for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][0][1],stage+1,true));
 }
 for(unsigned group=0;group<2;group++){
  int status=0;CHECK(waitpid(children[group],&status,0)==children[group]&&WIFEXITED(status)&&!WEXITSTATUS(status));
  CHECK(!munmap(stacks[group],1024*1024));for(auto &direction:pipes[group])for(int fd:direction)close(fd);
 }
 CHECK(!munmap(parent,PP_ALIGNED_LENGTH));close(PP_PROCESS_VIEW_FD);close(200);close(file);close(device);
 for(unsigned i=0;i<3;i++){close(views[i]);if(objects[i])bpf_object__close(objects[i]);}btf__free(types);alarm(0);
 printf("private-summary,%s,12,2,2,0\n",compiled?"compiled":"native");return 0;
}
