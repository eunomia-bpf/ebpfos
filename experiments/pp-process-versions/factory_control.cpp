// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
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
#include "../rt-live/function_view_resolver.h"
extern bpf_object *pp_rt_manager;
#ifdef PP_MEMORY_COMPONENT
static constexpr unsigned policy_programs=2;
#else
static constexpr unsigned policy_programs=3;
#endif
#define CHECK(x) do{if(!(x)){printf("factory-control-error,%d,%d\n",__LINE__,errno);return 100;}}while(0)
static int token(int fd,char value,bool sending)
{char actual=value;return !rt_function_view_transfer(fd,&actual,1,sending)&&actual==value;}
static bpf_object *load(const char *name,unsigned version,unsigned &id)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(name,&options);int error=libbpf_get_error(object);if(!error)error=bpf_object__load(object);
 std::ofstream("/output/factory-"+std::to_string(version)+".verifier")<<log;
 if(error)return nullptr;bpf_prog_info info={};unsigned size=sizeof(info);
 if(bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(object,nullptr)),&info,&size))return nullptr;
 id=info.id;printf("factory-loaded,%u,%u,%u,%u\n",version,id,info.verified_insns,info.nr_func_info);return object;
}
static int lifetime(unsigned phase,unsigned *ids,bool expected)
{
 for(unsigned i=0;i<policy_programs;i++){
  bool present;unsigned attempt=0;
  do{int fd=bpf_prog_get_fd_by_id(ids[i]);present=fd>=0;if(present)close(fd);if(present==expected)break;usleep(1000);}while(++attempt<2000);
  printf("factory-lifetime,%u,%u,%u,%u,%u\n",phase,ids[i],present,expected,present==expected);
  if(present!=expected)return 1;
 }
 return 0;
}
int pp_factory_main(bool compiled)
{
 alarm(120);auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);CHECK(!libbpf_get_error(types));
 unsigned memory=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);
#ifdef PP_MEMORY_COMPONENT
 unsigned remap=btf__find_by_name_kind(types,"special_mapping_mremap",BTF_KIND_FUNC);CHECK(memory&&remap);
 printf("factory-component,2\n");
 printf("factory-component-updates,2\n");
#else
 unsigned scheduler=compiled?btf__find_by_name_kind(types,"to_ratio",BTF_KIND_FUNC):0;CHECK(memory&&(!compiled||scheduler));
#endif
 int device=open("/dev/pp-versions",O_RDWR),file=open("/file-store/factory-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 CHECK(device>=0&&file>=0&&!ftruncate(file,PP_ALIGNED_LENGTH)&&!fchown(file,1000,1000));
 char bytes[4096];memset(bytes,'Z',sizeof(bytes));CHECK(pwrite(file,bytes,sizeof(bytes),0)==sizeof(bytes));
 int views[3]={-1,-1,-1};unsigned ids[3]={};bpf_object *objects[3]={};
#ifndef PP_MEMORY_COMPONENT
 if(compiled){
  objects[2]=load("/shared-export.o",3,ids[2]);CHECK(objects[2]);
  // A real view without the requested memory export exercises cleanup after
  // the generated owner helper has acquired its file reference.
  rt_function_view_request request={};request.generation=3;request.program_type=BPF_PROG_TYPE_RAW_TRACEPOINT;
  request.source_bytes=sizeof(request.sources[0]);
  request.sources[0]={unsigned(bpf_program__fd(bpf_object__next_program(objects[2],nullptr))),scheduler,
   unsigned(btf__find_by_name_kind(bpf_object__btf(objects[2]),"to_ratio",BTF_KIND_FUNC))};
  CHECK(!rt_function_view_publish(pp_rt_manager,&request)&&request.result>=0);views[0]=request.result;
 }
#endif
 for(unsigned version=1;version<3;version++){
  if(compiled){
   objects[version-1]=load(
#ifdef PP_MEMORY_COMPONENT
    version==1?"/component-allow.o":"/component-restrict.o",
#else
    version==1?"/allow.o":"/aligned.o",
#endif
    version,ids[version-1]);CHECK(objects[version-1]);
   rt_function_view_request request={};request.generation=version;request.program_type=BPF_PROG_TYPE_RAW_TRACEPOINT;request.source_bytes=sizeof(request.sources);
   for(unsigned i=0;i<2;i++){
    auto *object=objects[
#ifdef PP_MEMORY_COMPONENT
     version-1
#else
     i?2:version-1
#endif
    ];
#ifdef PP_MEMORY_COMPONENT
    request.sources[i]={unsigned(bpf_program__fd(bpf_object__next_program(object,nullptr))),i?remap:memory,
     unsigned(btf__find_by_name_kind(bpf_object__btf(object),i?"special_mapping_mremap":"special_mapping_split",BTF_KIND_FUNC))};
#else
    request.sources[i]={unsigned(bpf_program__fd(bpf_object__next_program(object,nullptr))),i?scheduler:memory,
     unsigned(btf__find_by_name_kind(bpf_object__btf(object),i?"to_ratio":"special_mapping_split",BTF_KIND_FUNC))};
#endif
   }
   CHECK(!rt_function_view_publish(pp_rt_manager,&request)&&request.result>=0);views[version]=request.result;
  }else{pp_view_create request={};request.source={-1,memory,0,version};CHECK(!ioctl(device,
#ifdef PP_MEMORY_COMPONENT
   PP_COMPONENT_VIEW_CREATE,
#else
   PP_VIEW_CREATE,
#endif
   &request));views[version]=request.descriptor;}
 }
#ifdef PP_MEMORY_COMPONENT
 if(compiled){
  rt_function_view_request request={};request.generation=1;request.program_type=BPF_PROG_TYPE_RAW_TRACEPOINT;
  request.source_bytes=sizeof(request.sources[0]);
  request.sources[0]={unsigned(bpf_program__fd(bpf_object__next_program(objects[0],nullptr))),memory,
   unsigned(btf__find_by_name_kind(bpf_object__btf(objects[0]),"special_mapping_split",BTF_KIND_FUNC))};
  CHECK(!rt_function_view_publish(pp_rt_manager,&request)&&request.result>=0);views[0]=request.result;
 }else{
  pp_view_create request={};request.source={-1,memory,0,1};
  CHECK(!ioctl(device,PP_VIEW_CREATE,&request));views[0]=request.descriptor;
 }
#endif
 int pipes[2][2][2];pid_t children[2];rt_function_view_offer offers[2]={};
 for(unsigned group=0;group<2;group++)CHECK(!pipe(pipes[group][0])&&!pipe(pipes[group][1]));
 for(unsigned group=0;group<2;group++){
  children[group]=fork();CHECK(children[group]>=0);
  if(!children[group]){
   for(unsigned other=0;other<2;other++)for(unsigned direction=0;direction<2;direction++)for(unsigned end=0;end<2;end++)
    if(other!=group||end!=direction)close(pipes[other][direction][end]);
   // Preserve incoming views before selection can replace descriptor127.
   int next=fcntl(views[2-group],F_DUPFD,PP_PROCESS_VIEW_FD+1);if(next<0)_exit(3);
   int missing=views[0]>=0?fcntl(views[0],F_DUPFD,PP_PROCESS_VIEW_FD+1):-1;if(views[0]>=0&&missing<0)_exit(3);
   if(setpgid(0,0)||setgroups(0,nullptr)||setresgid(1000,1000,1000)||setresuid(1000,1000,1000)||
      rt_function_view_enter(views[group+1],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(2);
   char command[256];snprintf(command,sizeof(command),"exec /factory-worker %u %d %d %u %d %d %d",group,device,next,memory,pipes[group][0][0],pipes[group][1][1],missing);
   execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);printf("factory-spawn,%u,%d\n",group,children[group]);
 }
 for(unsigned group=0;group<2;group++){
  close(pipes[group][0][0]);close(pipes[group][1][1]);CHECK(token(pipes[group][1][0],'r',false));
 }
 for(unsigned version=1;version<3;version++)close(views[version]);
 if(views[0]>=0)close(views[0]);
 for(auto *object:objects)if(object)bpf_object__close(object);
 CHECK(!compiled||!lifetime(0,ids,true));printf("factory-rendezvous,0,2\n");
 for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][0][1],'g',true));
 for(unsigned group=0;group<2;group++)CHECK(!rt_function_view_transfer(pipes[group][1][0],&offers[group],sizeof(offers[group]),0)&&offers[group].owner==children[group]);
 printf("factory-rendezvous,1,2\n");
 for(unsigned group=0;group<2;group++)CHECK(!rt_function_view_transfer(pipes[group][0][1],&offers[1-group],sizeof(offers[0]),1));
 for(unsigned phase=2;phase<5;phase++){
  for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][1][0],'r',false));
  CHECK(!compiled||!lifetime(phase,ids,true));printf("factory-rendezvous,%u,2\n",phase);
  for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][0][1],'g',true));
 }
 for(unsigned group=0;group<2;group++){
  int status;CHECK(waitpid(children[group],&status,0)==children[group]&&WIFEXITED(status)&&!WEXITSTATUS(status));
  close(pipes[group][0][1]);close(pipes[group][1][0]);
 }
 CHECK(!compiled||!lifetime(5,ids,false));close(file);close(device);btf__free(types);alarm(0);
 printf("factory-summary,%s,2,8,96,48,48,%u,0\n",compiled?"compiled":"native",
#ifdef PP_FUNCTIONAL_ONLY
  0U
#else
  1572864U
#endif
 );return 0;
}
