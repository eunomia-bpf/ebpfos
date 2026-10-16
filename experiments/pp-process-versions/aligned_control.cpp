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
#include "manager_client.h"
#include "channels.h"
#include "aligned.h"
static bpf_object *load(unsigned version)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(version==2?"/aligned.o":version?"/allow.o":"/deny.o",&options);
 int error=libbpf_get_error(object);if(!error)error=bpf_object__load(object);
 std::ofstream("/output/aligned-"+std::to_string(version)+".verifier")<<log;
 if(error)return nullptr;
 bpf_prog_info info{};unsigned bytes=sizeof(info);int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));
 if(bpf_obj_get_info_by_fd(fd,&info,&bytes))return nullptr;
 printf("aligned-loaded,%u,%u,%u,%u\n",version,info.id,info.verified_insns,info.nr_func_info);
 std::vector<char> jit(info.jited_prog_len);info={};info.jited_prog_len=jit.size();info.jited_prog_insns=(__u64)jit.data();
 if(bpf_obj_get_info_by_fd(fd,&info,&bytes))return nullptr;
 std::ofstream("/output/aligned-"+std::to_string(version)+".jit",std::ios::binary).write(jit.data(),jit.size());return object;
}
static bool alive(unsigned id)
{int fd=bpf_prog_get_fd_by_id(id);if(fd<0)return false;close(fd);return true;}
static int receive(pp_channel channel,char expected)
{char actual;return read(channel.read,&actual,1)==1&&actual==expected?0:-1;}
static int send(pp_channel channel,char value)
{return write(channel.write,&value,1)==1?0:-1;}
int pp_aligned_control_main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");setvbuf(stdout,nullptr,_IOLBF,0);
 std::vector<unsigned char> bytes(PP_ALIGNED_LENGTH);
 int backing=open("/file-store/aligned-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 if(backing<0||write(backing,bytes.data(),bytes.size())!=(ssize_t)bytes.size()||close(backing))return 3;
 int device=open("/dev/pp-versions",O_RDWR);auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
 if(device<0||libbpf_get_error(types))return 4;
 unsigned native=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);if(!native)return 5;
 int views[3];unsigned ids[3]={};bpf_object *objects[3]={};
 for(unsigned version=0;version<3;version++){
  pp_view_create request{};request.source={-1,native,0,version};
  if(compiled){
   objects[version]=load(version);if(!objects[version])return 6;
   request.source.program=bpf_program__fd(bpf_object__next_program(objects[version],nullptr));
   request.source.compiled_function=btf__find_by_name_kind(bpf_object__btf(objects[version]),"special_mapping_split",BTF_KIND_FUNC);
   bpf_prog_info info{};unsigned length=sizeof(info);if(bpf_obj_get_info_by_fd(request.source.program,&info,&length))return 7;
   ids[version]=info.id;views[version]=pp_manager_publish(&request.source,1);if(views[version]<0)return 8;
  }else{if(ioctl(device,PP_VIEW_CREATE,&request))return 8;views[version]=request.descriptor;}
  if(fcntl(views[version],F_SETFD,0))return 9;
 }
 pp_channel channels[2][2];pid_t children[2];
 for(unsigned group=0;group<2;group++)if(pp_channel_pair(channels[group]))return 10;
 for(unsigned group=0;group<2;group++){
  children[group]=fork();if(children[group]<0)return 11;
  if(!children[group]){
   if(setpgid(0,0)||dup2(views[pp_aligned_versions[group][0]],PP_PROCESS_VIEW_FD)<0)_exit(12);
   for(unsigned j=0;j<2;j++){pp_channel_close(channels[j][0]);if(j!=group)pp_channel_close(channels[j][1]);}
   for(auto *object:objects)if(object)bpf_object__close(object);
   char command[220];snprintf(command,sizeof(command),"exec /aligned-worker %u %d %d %d %d %d %d",group,device,views[0],views[1],views[2],channels[group][1].read,channels[group][1].write);
   execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);
 }
 for(unsigned group=0;group<2;group++)pp_channel_close(channels[group][1]);
 for(unsigned version=0;version<3;version++){close(views[version]);if(objects[version])bpf_object__close(objects[version]);}close(device);
 for(unsigned phase=0;phase<PP_ALIGNED_PHASES;phase++)for(char stage:std::string("rsd")){
  for(unsigned group=0;group<2;group++)if(receive(channels[group][0],stage))return 13;
  if(stage!='d')for(unsigned group=0;group<2;group++)if(send(channels[group][0],stage))return 14;
 }
 for(char stage:std::string("mk")){
  for(unsigned group=0;group<2;group++)if(receive(channels[group][0],stage))return 15;
  if(compiled)for(unsigned version=0;version<3;version++){
   bool expected=stage=='m'&&version!=0;unsigned attempt=0;
   while(alive(ids[version])!=expected&&attempt++<2000)usleep(1000);
   if(attempt>2000||(!expected&&errno!=ENOENT))return 16;
   printf("aligned-lifetime,%u,%u,%c,%u,1\n",version,ids[version],stage,expected);
  }
  for(unsigned group=0;group<2;group++)if(send(channels[group][0],stage))return 17;
 }
 for(unsigned group=0;group<2;group++){
  pp_channel_close(channels[group][0]);int status;if(waitpid(children[group],&status,0)!=children[group]||!WIFEXITED(status)||WEXITSTATUS(status))return 18;
 }
 backing=open("/file-store/aligned-policy",O_RDONLY);
 if(backing<0||read(backing,bytes.data(),bytes.size())!=(ssize_t)bytes.size()||close(backing))return 19;
 for(unsigned i=0;i<bytes.size();i++)if(bytes[i]!=((i==4096||i==4104)?0xa4:0))return 20;
 printf("aligned-summary,%s,2,3,5,24,%lu,0\n",compiled?"compiled":"native",10*PP_ALIGNED_LENGTH);
 btf__free(types);return 0;
}
