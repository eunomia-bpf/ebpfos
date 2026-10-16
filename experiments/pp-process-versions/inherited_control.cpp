// SPDX-License-Identifier: GPL-2.0-only
/* The same shared-object test on kernels without AF_UNIX: files cross fork. */
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include "manager_client.h"
#include "channels.h"
static bpf_object *load(unsigned version)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(version?"/allow.o":"/deny.o",&options);int error=libbpf_get_error(object);
 if(!error)error=bpf_object__load(object);
 std::ofstream("/output/inherited-"+std::to_string(version)+".verifier")<<log;
 return error?nullptr:object;
}
static bool alive(unsigned program)
{int descriptor=bpf_prog_get_fd_by_id(program);if(descriptor<0)return false;close(descriptor);return true;}
static bool gone(unsigned program)
{for(unsigned i=0;i<2000;i++){if(!alive(program))return errno==ENOENT;usleep(1000);}return false;}
static int receive(pp_channel channel,char expected)
{char value;return read(channel.read,&value,1)==1&&value==expected?0:-1;}
static int send(pp_channel channel,char value)
{return write(channel.write,&value,1)==1?0:-1;}
int pp_shared_control_main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");setvbuf(stdout,nullptr,_IOLBF,0);
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 3;
 unsigned native=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);
 int device=open("/dev/pp-versions",O_RDWR);if(!native||device<0)return 4;
 int views[2],files[2];unsigned programs[2]={};bpf_object *objects[2]={};
 for(unsigned version=0;version<2;version++){
  pp_view_create request{};request.descriptor=-1;request.source={-1,native,0,version};
  if(compiled){
   objects[version]=load(version);if(!objects[version])return 5;
   request.source.program=bpf_program__fd(bpf_object__next_program(objects[version],nullptr));
   request.source.compiled_function=btf__find_by_name_kind(bpf_object__btf(objects[version]),"special_mapping_split",BTF_KIND_FUNC);
   bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(request.source.program,&info,&size))return 6;
   programs[version]=info.id;printf("shared-loaded,%u,%u,%u,%u\n",version,info.id,info.verified_insns,info.nr_func_info);
   views[version]=pp_manager_publish(&request.source,1);if(views[version]<0)return 7;
  }else{if(ioctl(device,PP_VIEW_CREATE,&request))return 7;views[version]=request.descriptor;}
  if(dup2(views[version],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)return 8;
  pp_object_create object{};if(ioctl(device,PP_OBJECT_CREATE,&object))return 9;files[version]=object.descriptor;
  if(fcntl(files[version],F_SETFD,0))return 10;
 }
 close(PP_PROCESS_VIEW_FD);
 pp_channel channels[2][2];pid_t children[2];
 for(unsigned group=0;group<2;group++)if(pp_channel_pair(channels[group]))return 11;
 for(unsigned group=0;group<2;group++){
  children[group]=fork();if(children[group]<0)return 12;
  if(!children[group]){
   if(setpgid(0,0)||dup2(views[group],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(13);
   for(unsigned j=0;j<2;j++){pp_channel_close(channels[j][0]);if(j!=group)pp_channel_close(channels[j][1]);close(views[j]);if(objects[j])bpf_object__close(objects[j]);}
   char command[200];snprintf(command,sizeof(command),"exec /shared-worker %u %d %d %d %d %d",group,device,channels[group][1].read,channels[group][1].write,files[group],files[1-group]);
   execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);
 }
 for(unsigned group=0;group<2;group++){pp_channel_close(channels[group][1]);close(views[group]);close(files[group]);if(objects[group])bpf_object__close(objects[group]);}close(device);
 for(unsigned group=0;group<2;group++)if(receive(channels[group][0],'c'))return 14;
 for(unsigned group=0;group<2;group++)if(send(channels[group][0],'o'))return 15;
 for(char phase:std::string("brmk")){
  for(unsigned group=0;group<2;group++)if(receive(channels[group][0],phase))return 16;
  if(compiled&&(phase=='m'||phase=='k'))for(unsigned version=0;version<2;version++){
   if(!alive(programs[version]))return 17;
   printf("shared-lifetime,%u,%u,%s,1\n",version,programs[version],phase=='m'?"mappings":"child-mappings");
  }
  for(unsigned group=0;group<2;group++)if(send(channels[group][0],phase=='m'?'f':'g'))return 18;
 }
 for(unsigned group=0;group<2;group++){pp_channel_close(channels[group][0]);int status;if(waitpid(children[group],&status,0)!=children[group]||!WIFEXITED(status)||WEXITSTATUS(status))return 19;}
 if(compiled)for(unsigned version=0;version<2;version++){if(!gone(programs[version]))return 20;printf("shared-lifetime,%u,%u,retired,1\n",version,programs[version]);}
 printf("shared-summary,%s,2,2,256,4,49152,2,0\n",compiled?"compiled":"native");btf__free(types);return 0;
}
