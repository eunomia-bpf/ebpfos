// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"
#include "aligned.h"
#include "../rt-live/function_views_client.h"
#include "../rt-live/function_view_process.h"
extern bpf_object *pp_rt_manager;
#define CHECK(value) do{if(!(value)){printf("evolve-control-error,%d,%d\n",__LINE__,errno);return 100;}}while(0)
static int token(int fd,char value,bool sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))==1&&actual==value;}
static bpf_object *load(const char *path,unsigned role,pp_select &source)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(path,&options);int error=libbpf_get_error(object);
 if(!error)error=bpf_object__load(object);
 std::ofstream("/output/evolve-"+std::to_string(role)+".verifier")<<log;if(error)return nullptr;
 source.program=bpf_program__fd(bpf_object__next_program(object,nullptr));
 source.compiled_function=btf__find_by_name_kind(bpf_object__btf(object),role<3?"special_mapping_split":"to_ratio",BTF_KIND_FUNC);
 bpf_prog_info info={};unsigned size=sizeof(info);
 if(!source.compiled_function||bpf_obj_get_info_by_fd(source.program,&info,&size))return nullptr;
 printf("evolve-loaded,%u,%u,%u,%u\n",role,info.id,info.verified_insns,info.nr_func_info);return object;
}
static int publish(const std::vector<pp_select> &sources,unsigned generation)
{
 rt_function_view_request request={};request.generation=generation;request.program_type=BPF_PROG_TYPE_RAW_TRACEPOINT;
 request.source_bytes=sources.size()*sizeof(request.sources[0]);
 for(unsigned i=0;i<sources.size();i++)request.sources[i]={(unsigned)sources[i].program,sources[i].native_function,sources[i].compiled_function};
 if(rt_function_view_publish(pp_rt_manager,&request))return -1;return request.result;
}
int pp_evolve_main(bool compiled)
{
 alarm(90);auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);CHECK(!libbpf_get_error(types));
 unsigned memory=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);
 unsigned scheduler=compiled?btf__find_by_name_kind(types,"to_ratio",BTF_KIND_FUNC):0;CHECK(memory&&(!compiled||scheduler));
 int device=open("/dev/pp-versions",O_RDWR),file=open("/file-store/evolve-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 CHECK(device>=0&&file>=0&&!ftruncate(file,PP_ALIGNED_LENGTH));
 int views[4]={-1,-1,-1,-1};bpf_object *objects[5]={};pp_select sources[5]={};
 for(unsigned version=0;version<3;version++){
  sources[version]={-1,memory,0,version};
  if(compiled){objects[version]=load(version==2?"/aligned.o":version?"/allow.o":"/deny.o",version,sources[version]);CHECK(objects[version]);}
  else{pp_view_create request={};request.source=sources[version];CHECK(!ioctl(device,PP_VIEW_CREATE,&request));views[version]=request.descriptor;}
 }
 if(compiled){
  for(unsigned role=3;role<5;role++){sources[role]={-1,scheduler,0,0};objects[role]=load("/shared-export.o",role,sources[role]);CHECK(objects[role]);}
  views[0]=publish({sources[0],sources[3]},0);
  views[1]=publish({sources[1]},1);views[2]=publish({sources[2]},2);views[3]=publish({sources[4]},4);
  for(int view:views)CHECK(view>=0);
 }
 int pipes[2][2][2];pid_t children[2];
 for(auto &pair:pipes)for(auto &direction:pair)CHECK(!pipe(direction));
 for(unsigned group=0;group<2;group++){
  children[group]=fork();CHECK(children[group]>=0);
  if(!children[group]){
   if(setpgid(0,0)||rt_function_view_enter(views[0],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(2);
   for(int view:views)if(view>=0&&fcntl(view,F_SETFD,0))_exit(3);
   char command[320];snprintf(command,sizeof(command),"exec /evolve-worker %u %d %d %d %d %d %u %u %d %d",
    group,device,views[0],views[1],views[2],views[3],memory,scheduler,pipes[group][0][0],pipes[group][1][1]);
   execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);printf("evolve-spawn,%u,%d\n",group,children[group]);
 }
 /* The worker controllers need the existing privileged composition service.
  * Previous unprivileged launch/ordinary-call workloads still run separately. */
 for(unsigned mode=0;mode<2;mode++)for(unsigned round=0;round<4;round++)for(char stage:std::string("ac")){
  for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][1][0],stage,false));
  for(unsigned group=0;group<2;group++)CHECK(token(pipes[group][0][1],stage+1,true));
 }
 for(unsigned group=0;group<2;group++){
  int status;CHECK(waitpid(children[group],&status,0)==children[group]&&WIFEXITED(status)&&!WEXITSTATUS(status));
  for(auto &direction:pipes[group])for(int endpoint:direction)close(endpoint);
 }
 for(int view:views)if(view>=0)close(view);
 std::vector<unsigned> ids;
 for(auto *object:objects)if(object){
  bpf_prog_info info={};unsigned size=sizeof(info);CHECK(!bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(object,nullptr)),&info,&size));
  ids.push_back(info.id);bpf_object__close(object);
 }
 for(unsigned id:ids){
  bool present=true;for(unsigned attempt=0;attempt<2000;attempt++){
   int fd=bpf_prog_get_fd_by_id(id);present=fd>=0;if(present)close(fd);else break;usleep(1000);
  }
  printf("evolve-retired,%u,%u\n",id,present);CHECK(!present);
 }
 close(device);close(file);btf__free(types);alarm(0);
 printf("evolve-summary,%s,2,16,8,0\n",compiled?"compiled":"native");return 0;
}
