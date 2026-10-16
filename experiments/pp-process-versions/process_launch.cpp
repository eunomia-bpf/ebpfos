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
#include <sched.h>
#include <fcntl.h>
#include <grp.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include "abi.h"
#include "../rt-live/function_views_client.h"
#include "../rt-live/function_view_process.h"
extern bpf_object *pp_rt_manager;
static int token(int fd,char value,bool sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))!=1||actual!=value;}
struct launch {
 unsigned mode,test,group,desired,effective,missing;
 int device,views[3],input,output,sentinel;
};
static int execute_worker(const launch &a)
{
 char command[256];
 snprintf(command,sizeof(command),"exec /process-launch-worker %u %u %u %u %u %u %d %d %d",
  a.mode,a.test,a.group,a.desired,a.effective,a.missing,a.device,a.input,a.output);
 execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);return 127;
}
static int credentials()
{return setgroups(0,nullptr)||setresgid(1000,1000,1000)||setresuid(1000,1000,1000);}
static int start_shared(void *argument)
{
 const auto &a=*(launch*)argument;
 if(setpgid(0,0)||credentials())_exit(1);
 if(!a.group&&fcntl(a.sentinel,F_SETFD,FD_CLOEXEC))_exit(2);
 if(token(a.output,'r',true)||token(a.input,'b',false))_exit(3);
 int result=a.mode?rt_function_view_enter(a.views[a.desired],PP_PROCESS_VIEW_FD):dup2(a.views[a.desired],PP_PROCESS_VIEW_FD);
 if(result!=PP_PROCESS_VIEW_FD)_exit(4);
 if(!a.group&&fcntl(a.sentinel,F_SETFD,0))_exit(5);
 if(lseek(a.sentinel,100+10*a.test+a.group,SEEK_SET)<0)_exit(6);
 if(token(a.output,'s',true)||token(a.input,'x',false))_exit(7);
 _exit(execute_worker(a));
}
static int drive(launch *children,unsigned count)
{
 for(unsigned i=0;i<count;i++)if(token(children[i].output,'t',false))return 1;
 for(unsigned i=0;i<count;i++)if(token(children[i].input,'g',true))return 2;
 for(unsigned mapping=0;mapping<4;mapping++)for(char stage:std::string("ac")){
  for(unsigned i=0;i<count;i++)if(token(children[i].output,stage,false))return 3;
  for(unsigned i=0;i<count;i++)if(token(children[i].input,stage+1,true))return 4;
 }
 return 0;
}
int pp_process_launch_main(bool compiled)
{
 alarm(60);
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 1;
 unsigned native=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);
 int device=open("/dev/pp-versions",O_RDWR),file=open("/file-store/launch-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 if(!native||device<0||file<0||ftruncate(file,2*1024*1024)||fchown(file,1000,1000))return 2;
 const int sentinel=200;
 if(dup2(file,sentinel)!=sentinel)return 3;
 int views[3];bpf_object *objects[3]={};
 for(unsigned version=0;version<3;version++){
  pp_view_create request{};request.source={-1,native,0,version};
  if(compiled){
   static char log[1<<20];memset(log,0,sizeof(log));
   LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
   objects[version]=bpf_object__open_file(version==2?"/aligned.o":version?"/allow.o":"/deny.o",&options);
   int error=libbpf_get_error(objects[version]);if(!error)error=bpf_object__load(objects[version]);
   std::ofstream("/output/launch-"+std::to_string(version)+".verifier")<<log;
   if(error)return 4;
   request.source.program=bpf_program__fd(bpf_object__next_program(objects[version],nullptr));
   request.source.compiled_function=btf__find_by_name_kind(bpf_object__btf(objects[version]),"special_mapping_split",BTF_KIND_FUNC);
   bpf_prog_info info{};unsigned size=sizeof(info);
   if(bpf_obj_get_info_by_fd(request.source.program,&info,&size))return 5;
   rt_function_view_request publication{};publication.generation=version;
   publication.source_bytes=sizeof(publication.sources[0]);publication.program_type=BPF_PROG_TYPE_RAW_TRACEPOINT;
   publication.sources[0]={(unsigned)request.source.program,native,request.source.compiled_function};
   if(rt_function_view_publish(pp_rt_manager,&publication)||publication.result<0)return 6;
   views[version]=publication.result;
   printf("launch-loaded,%u,%u,%u,%u\n",version,info.id,info.verified_insns,info.nr_func_info);
  }else{if(ioctl(device,PP_VIEW_CREATE,&request))return 7;views[version]=request.descriptor;}
 }
 for(unsigned mode=0;mode<2;mode++)for(unsigned test=0;test<3;test++){
  if(dup2(views[2],PP_PROCESS_VIEW_FD)<0||fcntl(sentinel,F_SETFD,0))return 8;
  launch children[2];pid_t ids[2];void *stacks[2];int pipes[2][2][2];
  for(unsigned group=0;group<2;group++)if(pipe(pipes[group][0])||pipe(pipes[group][1]))return 9;
  for(unsigned group=0;group<2;group++){
   children[group]={mode,test,group,(test+group)%3,mode?(test+group)%3:(test+1)%3,0,
    device,{views[0],views[1],views[2]},pipes[group][0][0],pipes[group][1][1],sentinel};
   stacks[group]=mmap(nullptr,1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);
   if(stacks[group]==MAP_FAILED)return 10;
   ids[group]=clone(start_shared,(char*)stacks[group]+1024*1024,CLONE_FILES|SIGCHLD,&children[group]);
   if(ids[group]<0)return 11;
   setpgid(ids[group],ids[group]);
   printf("launch-spawn,%u,%u,%u,%d,1\n",mode,test,group,ids[group]);
  }
  for(unsigned group=0;group<2;group++)if(token(pipes[group][1][0],'r',false))return 12;
  if(fcntl(sentinel,F_GETFD)!=FD_CLOEXEC)return 13;
  for(unsigned group=0;group<2;group++){
   if(token(pipes[group][0][1],'b',true)||token(pipes[group][1][0],'s',false))return 14;
   int flags=fcntl(sentinel,F_GETFD);off_t position=lseek(sentinel,0,SEEK_CUR);
   if(flags!=(mode?FD_CLOEXEC:0)||position!=(off_t)(100+10*test+group))return 15;
   printf("launch-files,%u,%u,%u,%d,%lld,1\n",mode,test,group,flags,(long long)position);
  }
  launch control[2]= {children[0],children[1]};
  for(unsigned group=0;group<2;group++){
   control[group].input=pipes[group][0][1];control[group].output=pipes[group][1][0];
   if(token(control[group].input,'x',true))return 16;
  }
  if(drive(control,2))return 17;
  for(unsigned group=0;group<2;group++){
   int status;if(waitpid(ids[group],&status,0)!=ids[group]||!WIFEXITED(status)||WEXITSTATUS(status))return 18;
   if(munmap(stacks[group],1024*1024))return 19;
   for(unsigned direction=0;direction<2;direction++)for(unsigned end=0;end<2;end++)close(pipes[group][direction][end]);
  }
 }
 for(unsigned mode=0;mode<2;mode++)for(unsigned version=0;version<3;version++){
  int pipes[2][2];if(pipe(pipes[0])||pipe(pipes[1]))return 20;
  pid_t child=fork();if(child<0)return 21;
  if(!child){
   if(setpgid(0,0)||credentials()||dup2(views[version],PP_PROCESS_VIEW_FD)<0||fcntl(PP_PROCESS_VIEW_FD,F_SETFD,FD_CLOEXEC))_exit(22);
   int result=mode?rt_function_view_enter(PP_PROCESS_VIEW_FD,PP_PROCESS_VIEW_FD):dup2(PP_PROCESS_VIEW_FD,PP_PROCESS_VIEW_FD);
   if(result!=PP_PROCESS_VIEW_FD)_exit(23);
   launch a={mode,version+3,0,version,version,1-mode,device,{views[0],views[1],views[2]},pipes[0][0],pipes[1][1],sentinel};
   _exit(execute_worker(a));
  }
  setpgid(child,child);
  printf("launch-spawn,%u,%u,0,%d,0\n",mode,version+3,child);
  launch control{};control.input=pipes[0][1];control.output=pipes[1][0];
  if(drive(&control,1))return 24;
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))return 25;
  for(unsigned direction=0;direction<2;direction++)for(unsigned end=0;end<2;end++)close(pipes[direction][end]);
 }
 close(PP_PROCESS_VIEW_FD);close(sentinel);close(file);close(device);
 for(unsigned version=0;version<3;version++){close(views[version]);if(objects[version])bpf_object__close(objects[version]);}
 btf__free(types);alarm(0);printf("launch-summary,%s,18,72,0\n",compiled?"compiled":"native");return 0;
}
