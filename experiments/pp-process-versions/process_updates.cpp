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
#include "../rt-live/function_views_client.h"
#include "../rt-live/function_view_process.h"
extern bpf_object *pp_rt_manager;
#ifndef PP_UPDATES_TAG
#define PP_UPDATES_TAG "update"
#endif
#ifndef PP_UPDATES_WORKER
#define PP_UPDATES_WORKER "/process-updates-worker"
#endif
#ifndef PP_UPDATES_MAIN
#define PP_UPDATES_MAIN pp_process_updates_main
#endif
static int token(int fd,char value,bool sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))!=1||actual!=value;}
int PP_UPDATES_MAIN(bool compiled)
{
 alarm(90);
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 1;
 int native=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);
 int device=open("/dev/pp-versions",O_RDWR),file=open("/file-store/update-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 if(native<=0||device<0||file<0||ftruncate(file,2*1024*1024)||fchown(file,1000,1000))return 2;
 int views[3];bpf_object *objects[3]={};unsigned ids[3]={};
 for(unsigned version=0;version<3;version++){
  pp_view_create request{};request.source={-1,(unsigned)native,0,version};
  if(compiled){
   static char log[1<<20];memset(log,0,sizeof(log));
   LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
   objects[version]=bpf_object__open_file(version==2?"/aligned.o":version?"/allow.o":"/deny.o",&options);
   int error=libbpf_get_error(objects[version]);if(!error)error=bpf_object__load(objects[version]);
   std::ofstream("/output/" PP_UPDATES_TAG "-"+std::to_string(version)+".verifier")<<log;
   if(error)return 3;
   request.source.program=bpf_program__fd(bpf_object__next_program(objects[version],nullptr));
   request.source.compiled_function=btf__find_by_name_kind(bpf_object__btf(objects[version]),"special_mapping_split",BTF_KIND_FUNC);
   bpf_prog_info info{};unsigned size=sizeof(info);
   if(bpf_obj_get_info_by_fd(request.source.program,&info,&size))return 4;
   ids[version]=info.id;
   rt_function_view_request publication{};publication.generation=version;
   publication.source_bytes=sizeof(publication.sources[0]);publication.program_type=BPF_PROG_TYPE_RAW_TRACEPOINT;
   publication.sources[0]={(unsigned)request.source.program,(unsigned)native,request.source.compiled_function};
   if(rt_function_view_publish(pp_rt_manager,&publication)||publication.result<0)return 5;
   views[version]=publication.result;
   printf(PP_UPDATES_TAG "-loaded,%u,%u,%u,%u\n",version,info.id,info.verified_insns,info.nr_func_info);
  }else{if(ioctl(device,PP_VIEW_CREATE,&request))return 6;views[version]=request.descriptor;}
 }
 pid_t children[2];int pipes[2][2][2];
 for(unsigned group=0;group<2;group++)if(pipe(pipes[group][0])||pipe(pipes[group][1]))return 7;
 for(unsigned group=0;group<2;group++){
  children[group]=fork();if(children[group]<0)return 8;
  if(!children[group]){
   if(setpgid(0,0)||setgroups(0,nullptr)||setresgid(1000,1000,1000)||setresuid(1000,1000,1000)||
      rt_function_view_enter(views[group],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(9);
   for(int view:views)if(fcntl(view,F_SETFD,0))_exit(9);
   char command[256];
   snprintf(command,sizeof(command),"exec " PP_UPDATES_WORKER " %u %d %d %d %d %d %d",
    group,device,views[0],views[1],views[2],pipes[group][0][0],pipes[group][1][1]);
   execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);printf(PP_UPDATES_TAG "-spawn,%u,%d\n",group,children[group]);
 }
 for(unsigned mode=0;mode<2;mode++)for(unsigned round=0;round<6;round++)for(char stage:std::string("ac")){
  for(unsigned group=0;group<2;group++)if(token(pipes[group][1][0],stage,false))return 10;
  for(unsigned group=0;group<2;group++)if(token(pipes[group][0][1],stage+1,true))return 11;
 }
 for(unsigned group=0;group<2;group++){
  int status;if(waitpid(children[group],&status,0)!=children[group]||!WIFEXITED(status)||WEXITSTATUS(status)){
   printf(PP_UPDATES_TAG "-exit,%u,%d\n",group,status);return 12;
  }
  for(unsigned direction=0;direction<2;direction++)for(unsigned end=0;end<2;end++)close(pipes[group][direction][end]);
 }
 for(unsigned version=0;version<3;version++){close(views[version]);if(objects[version])bpf_object__close(objects[version]);}
 if(compiled)for(unsigned id:ids){
  bool present=true;
  for(unsigned attempt=0;attempt<2000;attempt++){
   int fd=bpf_prog_get_fd_by_id(id);present=fd>=0;if(present)close(fd);else break;usleep(1000);
  }
  printf(PP_UPDATES_TAG "-retired,%u,%u\n",id,present);if(present)return 13;
 }
 close(file);close(device);btf__free(types);alarm(0);
 printf(PP_UPDATES_TAG "-summary,%s,2,48,0\n",compiled?"compiled":"native");return 0;
}
