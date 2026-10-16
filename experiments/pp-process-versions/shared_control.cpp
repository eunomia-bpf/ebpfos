// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <fcntl.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include "abi.h"
#ifdef PP_VERIFIED_MANAGER
#include "manager_client.h"
#endif
#include "shared_transport.h"
static int id(const btf *types,const char *name)
{return btf__find_by_name_kind(types,name,BTF_KIND_FUNC);}
static bpf_object *load(const char *path,const char *tag)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(path,&options);int error=libbpf_get_error(object);
 if(!error){bpf_program *program;bpf_object__for_each_program(program,object)bpf_program__set_flags(program,bpf_program__flags(program)&~BPF_F_SLEEPABLE);error=bpf_object__load(object);}
 std::ofstream(std::string("/output/shared-")+tag+".verifier")<<log;
 if(error){fprintf(stderr,"load %s: %d\n",path,error);return nullptr;}return object;
}
static bool alive(unsigned program)
{int descriptor=bpf_prog_get_fd_by_id(program);if(descriptor<0)return false;close(descriptor);return true;}
static bool gone(unsigned program)
{
 for(unsigned i=0;i<2000;i++){
  errno=0;int descriptor=bpf_prog_get_fd_by_id(program);
  if(descriptor<0)return errno==ENOENT;
  close(descriptor);usleep(1000);
 }
 return false;
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");setvbuf(stdout,nullptr,_IOLBF,0);
 struct rlimit limit{RLIM_INFINITY,RLIM_INFINITY};setrlimit(RLIMIT_MEMLOCK,&limit);
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 3;
 int native=id(types,"special_mapping_split"),device=open("/dev/pp-versions",O_RDWR);
 if(native<=0||device<0)return 4;
 int views[2];unsigned programs[2]={};bpf_object *objects[2]={};
 for(unsigned version=0;version<2;version++){
  pp_view_create request{};request.descriptor=-1;request.source={-1,unsigned(native),0,version};
  if(compiled){
   objects[version]=load(version?"/allow.o":"/deny.o",version?"allow":"deny");if(!objects[version])return 5;
   request.source.program=bpf_program__fd(bpf_object__next_program(objects[version],nullptr));
   request.source.compiled_function=id(bpf_object__btf(objects[version]),"special_mapping_split");
   bpf_prog_info info{};unsigned size=sizeof(info);
   if(bpf_obj_get_info_by_fd(request.source.program,&info,&size))return 6;
   programs[version]=info.id;printf("shared-loaded,%u,%u,%u,%u\n",version,info.id,info.verified_insns,info.nr_func_info);
  }
#ifdef PP_VERIFIED_MANAGER
  if(compiled){views[version]=pp_manager_publish(&request.source,1);if(views[version]<0)return 7;}
  else
#endif
  {if(ioctl(device,PP_VIEW_CREATE,&request))return 7;views[version]=request.descriptor;}
 }
 int channels[2][2];pid_t children[2];
 for(unsigned group=0;group<2;group++)if(socketpair(AF_UNIX,SOCK_SEQPACKET,0,channels[group]))return 8;
 for(unsigned group=0;group<2;group++){
  children[group]=fork();if(children[group]<0)return 9;
  if(!children[group]){
   if(setpgid(0,0) || dup2(views[group],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(10);
   for(unsigned j=0;j<2;j++){close(channels[j][0]);if(j!=group)close(channels[j][1]);close(views[j]);if(objects[j])bpf_object__close(objects[j]);}
   char command[160];snprintf(command,sizeof(command),"exec /shared-worker %u %d %d",group,device,channels[group][1]);
   execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);
 }
 for(unsigned group=0;group<2;group++){close(channels[group][1]);close(views[group]);if(objects[group])bpf_object__close(objects[group]);}
 close(device);
 int descriptors[2];
 for(unsigned group=0;group<2;group++)if(shared_receive(channels[group][0],'c',&descriptors[group]))return 11;
 for(unsigned group=0;group<2;group++)if(shared_send(channels[group][0],'o',descriptors[1-group]))return 12;
 close(descriptors[0]);close(descriptors[1]);
 // No mutation until both groups have finished reading the initial pages.
 for(unsigned group=0;group<2;group++)if(shared_receive(channels[group][0],'b',nullptr))return 13;
 for(unsigned group=0;group<2;group++)if(shared_send(channels[group][0],'g',-1))return 14;
 for(unsigned group=0;group<2;group++)if(shared_receive(channels[group][0],'r',nullptr))return 15;
 for(unsigned group=0;group<2;group++)if(shared_send(channels[group][0],'g',-1))return 16;
 for(unsigned group=0;group<2;group++)if(shared_receive(channels[group][0],'m',nullptr))return 17;
 // Every program/view/object descriptor is closed; four untouched mappings
 // across the two views are the only code owners now.
 if(compiled)for(unsigned version=0;version<2;version++){
  if(!alive(programs[version]))return 18;
  printf("shared-lifetime,%u,%u,mappings,1\n",version,programs[version]);
 }
 for(unsigned group=0;group<2;group++)if(shared_send(channels[group][0],'f',-1))return 19;
 for(unsigned group=0;group<2;group++)if(shared_receive(channels[group][0],'k',nullptr))return 20;
 if(compiled)for(unsigned version=0;version<2;version++){
  if(!alive(programs[version]))return 21;
  printf("shared-lifetime,%u,%u,child-mappings,1\n",version,programs[version]);
 }
 for(unsigned group=0;group<2;group++)if(shared_send(channels[group][0],'g',-1))return 22;
 for(unsigned group=0;group<2;group++){
  close(channels[group][0]);int status;
  if(waitpid(children[group],&status,0)!=children[group]||!WIFEXITED(status)||WEXITSTATUS(status)){fprintf(stderr,"group %u status %d\n",group,status);return 23;}
 }
 if(compiled)for(unsigned version=0;version<2;version++){
  if(!gone(programs[version]))return 24;
  printf("shared-lifetime,%u,%u,retired,1\n",version,programs[version]);
 }
 printf("shared-summary,%s,2,2,256,4,49152,2,0\n",compiled?"compiled":"native");btf__free(types);return 0;
}
