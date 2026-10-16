// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <poll.h>
#include <fcntl.h>
#include <grp.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"
#include "aligned.h"
#include "../rt-live/function_views_client.h"
#include "../rt-live/function_view_compose_client.h"
#include "../rt-live/function_view_process.h"
#include "../rt-live/function_view_resolver.h"
extern bpf_object *pp_rt_manager;
#define CHECK(value) do{if(!(value)){printf("resolve-control-error,%d,%d\n",__LINE__,errno);return 100;}}while(0)
static int token(int fd,char value,bool sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))==1&&actual==value;}
struct graph {unsigned id;int phase,group;};
static std::vector<graph> graphs;
static bpf_object *load(const char *path,const std::string &role,int phase,int group,unsigned version,int &error)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(path,&options);error=libbpf_get_error(object);
 if(!error){
  if(role=="manager"){bpf_program *p;bpf_object__for_each_program(p,object)bpf_program__set_flags(p,BPF_F_SLEEPABLE);}
  error=bpf_object__load(object);
 }
 std::ofstream("/output/resolve-"+role+"-"+std::to_string(phase)+"-"+std::to_string(group)+".verifier")<<log;
 if(error){if(!libbpf_get_error(object))bpf_object__close(object);printf("resolve-load-refusal,%d,%d,%u,%d\n",phase,group,version,error);return nullptr;}
 bpf_prog_info info={};unsigned size=sizeof(info);
 if(bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(object,nullptr)),&info,&size)){bpf_object__close(object);error=-errno;return nullptr;}
 printf("resolve-loaded,%s,%d,%d,%u,%u,%u,%u\n",role.c_str(),phase,group,version,info.id,info.verified_insns,info.nr_func_info);
 if(role!="manager")graphs.push_back({info.id,phase,group});return object;
}
static pp_select source(bpf_object *object,unsigned native,const char *name,unsigned version)
{return {bpf_program__fd(bpf_object__next_program(object,nullptr)),native,
 unsigned(btf__find_by_name_kind(bpf_object__btf(object),name,BTF_KIND_FUNC)),version};}
static int publish(const std::vector<pp_select> &sources,unsigned generation)
{
 rt_function_view_request request={};request.generation=generation;request.program_type=BPF_PROG_TYPE_RAW_TRACEPOINT;
 request.source_bytes=sources.size()*sizeof(request.sources[0]);
 for(unsigned i=0;i<sources.size();i++)request.sources[i]={(unsigned)sources[i].program,sources[i].native_function,sources[i].compiled_function};
 if(rt_function_view_publish(pp_rt_manager,&request))return -1;return request.result;
}
static int lifetime(int phase,bool final)
{
 for(auto graph:graphs){
  bool expected=!final&&(graph.phase==-2||graph.phase==-1&&phase<0||graph.phase==0&&phase<2||graph.phase==2);
  bool present=true;unsigned attempt=0;
  do{int fd=bpf_prog_get_fd_by_id(graph.id);present=fd>=0;if(present)close(fd);if(present==expected)break;usleep(1000);}while(++attempt<2000);
  printf("resolve-lifetime,%d,%u,%u,%u,%u\n",final?4:phase,graph.id,present,expected,present==expected);
  if(present!=expected)return 1;
 }
 return 0;
}
static int courier(int view,rt_function_view_offer &offer,int &release)
{
 int command[2],ready[2];if(pipe(command)||pipe(ready))return -1;
 pid_t child=fork();if(child<0)return -1;
 if(!child){
  int sources[3]={view,command[0],ready[1]},copies[3];
  for(unsigned i=0;i<3;i++){copies[i]=fcntl(sources[i],F_DUPFD_CLOEXEC,200);if(copies[i]<0)_exit(2);}
  for(unsigned i=0;i<3;i++)if(dup2(copies[i],3+i)!=int(3+i))_exit(3);
  if(syscall(SYS_close_range,6u,~0u,0))_exit(4);
  close(0);close(1);close(2);execl("/resolve-courier","resolve-courier",(char*)nullptr);_exit(127);
 }
 close(command[0]);close(ready[1]);release=command[1];
 int error=rt_function_view_transfer(ready[0],&offer,sizeof(offer),0);close(ready[0]);
 if(error||offer.owner!=child||offer.descriptor!=3)return -1;return child;
}
int pp_resolve_main(bool compiled)
{
 alarm(90);graphs.clear();auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);CHECK(!libbpf_get_error(types));
 unsigned memory=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);
 unsigned scheduler=compiled?btf__find_by_name_kind(types,"to_ratio",BTF_KIND_FUNC):0;CHECK(memory&&(!compiled||scheduler));
 int device=open("/dev/pp-versions",O_RDWR),file=open("/file-store/resolve-policy",O_CREAT|O_TRUNC|O_RDWR,0600),error=0;
 CHECK(device>=0&&file>=0&&!ftruncate(file,PP_ALIGNED_LENGTH)&&!fchown(file,1000,1000));
 auto *manager=load("/compose-manager.o","manager",-1,-1,0,error);CHECK(manager);
 int base=-1;bpf_object *initial=nullptr,*shared=nullptr;
 if(compiled){
  initial=load("/deny.o","base",-1,-1,0,error);shared=load("/shared-export.o","shared",-2,-1,0,error);CHECK(initial&&shared);
  base=publish({source(initial,memory,"special_mapping_split",0),source(shared,scheduler,"to_ratio",0)},0);
 }else{pp_view_create request={};request.source={-1,memory,0,0};CHECK(!ioctl(device,PP_VIEW_CREATE,&request));base=request.descriptor;}
 CHECK(base>=0);int channels[2][2],responses[2][2],pipes[2][2][2],peers[2];pid_t children[2];
 for(unsigned group=0;group<2;group++)CHECK(!pipe(channels[group])&&!pipe(responses[group])&&!pipe(pipes[group][0])&&!pipe(pipes[group][1]));
 for(unsigned group=0;group<2;group++){
  children[group]=fork();CHECK(children[group]>=0);
  if(!children[group]){
   for(unsigned other=0;other<2;other++)for(unsigned end=0;end<2;end++){
    if(other!=group||end!=1)close(channels[other][end]);
    if(other!=group||end!=0)close(responses[other][end]);
   }
   if(setpgid(0,0)||setgroups(0,nullptr)||setresgid(1000,1000,1000)||setresuid(1000,1000,1000)||
      rt_function_view_enter(base,PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(2);
   char command[256];snprintf(command,sizeof(command),"exec /resolve-worker %u %d %d %d %u %u %d %d",
    group,device,channels[group][1],responses[group][0],memory,scheduler,pipes[group][0][0],pipes[group][1][1]);
   execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);printf("resolve-spawn,%u,%d\n",group,children[group]);
 }
 for(unsigned group=0;group<2;group++){close(channels[group][1]);close(responses[group][0]);
  peers[group]=syscall(SYS_pidfd_open,children[group],0);CHECK(peers[group]>=0&&token(pipes[group][1][0],'r',false));}
 close(base);if(initial)bpf_object__close(initial);if(shared)bpf_object__close(shared);
 CHECK(!compiled||!lifetime(-1,false));printf("resolve-start,2,0\n");
 for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][0][1],'g',true));
 for(unsigned phase=0;phase<4;phase++){
  bool handled[2]={};
  for(unsigned request_number=0;request_number<2;request_number++){
   pollfd pending[2]={{channels[0][0],short(handled[0]?0:POLLIN),0},{channels[1][0],short(handled[1]?0:POLLIN),0}};
   CHECK(poll(pending,2,20000)>0);unsigned group=pending[0].revents&POLLIN?0:1;CHECK(!handled[group]);handled[group]=true;
   rt_function_view_resolution_request wire={};CHECK(!rt_function_view_transfer(channels[group][0],&wire,sizeof(wire),0));
   auto request=wire.request;int incoming=syscall(SYS_pidfd_getfd,peers[group],wire.base,0);CHECK(incoming>=0);
   printf("resolve-request,%u,%u,%u,%u,%llu\n",phase,group,request.native_function,request.version,(unsigned long long)request.generation);
   int result=-1;__s32 reply=0;
   if(request.native_function!=memory)reply=ENOENT;
   else{
    bpf_object *candidate=nullptr;int candidate_view=-1;
    if(request.version==3){
     candidate=load("/resolve-rejected.o","candidate",phase,group,request.version,error);CHECK(!candidate&&error<0);reply=-error;
    }else if(compiled){
     candidate=load(request.version==1?"/allow.o":"/aligned.o","candidate",phase,group,request.version,error);
     if(!candidate)reply=-error;else candidate_view=publish({source(candidate,memory,"special_mapping_split",request.version)},request.version);
    }else{pp_view_create native={};native.source={-1,memory,0,request.version};CHECK(!ioctl(device,PP_VIEW_CREATE,&native));candidate_view=native.descriptor;}
    if(!reply){
     CHECK(candidate_view>=0);rt_function_view_composition composition={};composition.base=incoming;composition.generation=request.generation;
     composition.imports[0]={unsigned(candidate_view),request.native_function};composition.import_bytes=sizeof(composition.imports[0]);
     CHECK(!rt_function_view_compose(manager,&composition));if(composition.result<0)reply=-composition.result;else result=composition.result;
    }
    if(candidate_view>=0)close(candidate_view);if(candidate)bpf_object__close(candidate);
   }
   close(incoming);rt_function_view_offer offer={0,-1,reply};int release=-1,carrier=-1;
   if(result>=0){carrier=courier(result,offer,release);CHECK(carrier>0);close(result);}
   CHECK(!rt_function_view_transfer(responses[group][1],&offer,sizeof(offer),1));
   char ack=0;CHECK(!rt_function_view_transfer(channels[group][0],&ack,1,0)&&ack=='a');
   if(carrier>0){
    CHECK(!rt_function_view_transfer(release,&ack,1,1));close(release);int status;
    CHECK(waitpid(carrier,&status,0)==carrier&&WIFEXITED(status)&&!WEXITSTATUS(status));
    printf("resolve-courier,%u,%u,%d,1000,3,1\n",phase,group,carrier);
   }
   printf("resolve-response,%u,%u,%d,%u\n",phase,group,reply,result>=0);
  }
  for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][1][0],'t',false));
  CHECK(!compiled||!lifetime(phase,false));printf("resolve-rendezvous,%u,2\n",phase);
  for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][0][1],'g',true));
 }
 for(unsigned group=0;group<2;group++){
  int status;CHECK(waitpid(children[group],&status,0)==children[group]&&WIFEXITED(status)&&!WEXITSTATUS(status));
  close(channels[group][0]);close(responses[group][1]);close(peers[group]);for(auto &direction:pipes[group])for(int endpoint:direction)close(endpoint);
 }
 CHECK(!compiled||!lifetime(4,true));bpf_object__close(manager);close(device);close(file);btf__free(types);alarm(0);
 printf("resolve-summary,%s,2,8,2,2,0\n",compiled?"compiled":"native");return 0;
}
