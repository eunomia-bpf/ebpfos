// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <poll.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <vector>
#include "abi.h"
#include "channels.h"
#ifdef PP_FILE_MAPPINGS
#include "file_mapping.h"
int pp_file_controls(int device);
static bool file_program_alive(unsigned id)
{int descriptor=bpf_prog_get_fd_by_id(id);if(descriptor<0)return false;close(descriptor);return true;}
#endif
#ifdef PP_VERIFIED_MANAGER
#include "manager_client.h"
#endif
static int id(const btf *b,const char *name){return btf__find_by_name_kind(b,name,BTF_KIND_FUNC);}
static std::string output_name(const char *label,const char *suffix)
{
#ifdef PP_FILE_MAPPINGS
 return std::string("/output/file-")+label+suffix;
#else
 return std::string("/output/")+label+suffix;
#endif
}
static bpf_object *load(const char *path,const char *tag)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,o,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 bpf_object *object=bpf_object__open_file(path,&o);
 int rc=libbpf_get_error(object);if(!rc){bpf_program *program;bpf_object__for_each_program(program,object)bpf_program__set_flags(program,bpf_program__flags(program)&~BPF_F_SLEEPABLE);rc=bpf_object__load(object);}
 std::ofstream(output_name(tag,".verifier"))<<log;
 if(rc){fprintf(stderr,"load %s: %d\n",path,rc);return nullptr;}return object;
}
static void dump(bpf_object *o,const char *label)
{
 bpf_prog_info info{};unsigned size=sizeof(info);int fd=bpf_program__fd(bpf_object__next_program(o,nullptr));
 if(bpf_obj_get_info_by_fd(fd,&info,&size))exit(20);
 std::vector<char> jit(info.jited_prog_len);std::vector<bpf_func_info> functions(info.nr_func_info);
 bpf_prog_info details{};details.jited_prog_len=jit.size();details.jited_prog_insns=(__u64)jit.data();details.nr_func_info=functions.size();details.func_info=(__u64)functions.data();details.func_info_rec_size=sizeof(bpf_func_info);
 if(bpf_obj_get_info_by_fd(fd,&details,&size)){perror("dump JIT");exit(21);}
 std::ofstream(output_name(label,".jit"),std::ios::binary).write(jit.data(),jit.size());
 printf("loaded,%s,%u,%u,%u\n",label,info.id,info.verified_insns,info.nr_func_info);
}
static int create(int device,const pp_select &source)
{
#ifdef PP_VERIFIED_MANAGER
 if(source.program>=0&&source.version<=1)return pp_manager_publish(&source,1);
#endif
 pp_view_create request{};request.source=source;
 if(ioctl(device,PP_VIEW_CREATE,&request))return -1;
 return request.descriptor;
}
static bool byte(int fd,char expected)
{char value;return read(fd,&value,1)==1&&value==expected;}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");
 struct rlimit limit{RLIM_INFINITY,RLIM_INFINITY};setrlimit(RLIMIT_MEMLOCK,&limit);
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 3;
 int nativeId=id(native,"special_mapping_split"),device=open("/dev/pp-versions",O_RDWR);
 if(nativeId<=0||device<0)return 4;
 // Missing or unrelated process descriptors must refuse; never take a native
 // fallback when a process loses its view.
 errno=0;void *missing=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,device,0);
 if(missing!=MAP_FAILED||errno!=EBADF)return 5;
 if(dup2(device,PP_PROCESS_VIEW_FD)<0)return 6;
 errno=0;missing=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,device,0);
 if(missing!=MAP_FAILED||errno!=EINVAL)return 7;close(PP_PROCESS_VIEW_FD);
 bpf_object *objects[2]={};pp_select requests[2];int views[2];
#ifdef PP_FILE_MAPPINGS
 unsigned file_programs[2]={};
#endif
 for(unsigned v=0;v<2;v++){
  requests[v]={-1,unsigned(nativeId),0,v};
  if(compiled){objects[v]=load(v?"/allow.o":"/deny.o",v?"allow":"deny");if(!objects[v])return 8;
   dump(objects[v],v?"allow":"deny");requests[v].program=bpf_program__fd(bpf_object__next_program(objects[v],nullptr));requests[v].compiled_function=id(bpf_object__btf(objects[v]),"special_mapping_split");
#ifdef PP_FILE_MAPPINGS
   bpf_prog_info info{};unsigned bytes=sizeof(info);if(bpf_obj_get_info_by_fd(requests[v].program,&info,&bytes))return 30;file_programs[v]=info.id;
#endif
  }
  views[v]=create(device,requests[v]);if(views[v]<0){perror("create view");return 9;}
  if(fcntl(views[v],F_SETFD,0))return 10;
 }
 unsigned refusals=2;
 if(compiled){
  for(const char *label:{"helper","wrong-return"}){
   std::string path=std::string("/")+label+".o";auto *negative=load(path.c_str(),label);if(!negative)return 11;
   pp_select bad=requests[0];bad.program=bpf_program__fd(bpf_object__next_program(negative,nullptr));bad.compiled_function=id(bpf_object__btf(negative),"special_mapping_split");errno=0;
   int result=create(device,bad),saved=errno;bpf_object__close(negative);if(result!=-1||saved!=EPROTOTYPE)return 12;refusals++;
  }
  for(unsigned mode=0;mode<3;mode++){
   pp_select bad=requests[0];int expected=EPROTOTYPE;
   if(mode==0)bad.compiled_function=id(bpf_object__btf(objects[0]),"load_root");
   if(mode==1){bad.native_function=0;
#ifdef PP_VERIFIED_MANAGER
    expected=EINVAL;
#endif
   }
   if(mode==2){bad.program=0x3fffffff;expected=EBADF;}
   errno=0;if(create(device,bad)!=-1||errno!=expected)return 13;refusals++;
  }
 }
 pp_select bad=requests[0];bad.version=~0U;errno=0;if(create(device,bad)!=-1||errno!=EINVAL)return 14;refusals++;
#ifdef PP_FILE_MAPPINGS
 if(dup2(views[0],PP_PROCESS_VIEW_FD)<0 || pp_file_controls(device))return 24;
 unsigned char *measured[2];
 for(unsigned v=0;v<2;v++){
  if(dup2(views[v],PP_PROCESS_VIEW_FD)<0)return 25;
  measured[v]=pp_file_mapping(device,0);if(measured[v]==MAP_FAILED)return 26;
 }
 std::ofstream costs("/output/file-costs.csv");
#else
 std::ofstream costs("/output/costs.csv");
#endif
 costs<<"version,window,calls,cycles,sum,tsc_khz\n";
 for(unsigned w=0;w<1024;w++)for(unsigned v=0;v<2;v++){
  if(dup2(views[v],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)return 15;
  pp_measure r{};
#ifdef PP_FILE_MAPPINGS
  pp_file_measure sample{};sample.address=(unsigned long)measured[v];
  if(ioctl(device,PP_FILE_MEASURE,&sample))return 16;r=sample.result;
#else
  if(ioctl(device,PP_MEASURE,&r))return 16;
#endif
  if(r.calls!=1024||r.sum!=(v?0:-22528))return 16;
  costs<<v<<','<<w<<','<<r.calls<<','<<r.cycles<<','<<r.sum<<','<<r.tsc_khz<<'\n';
 }
#ifdef PP_FILE_MAPPINGS
 for(auto *pages:measured)if(munmap(pages,12288))return 27;
#endif
 close(PP_PROCESS_VIEW_FD);
 pp_channel channels[2][2];pid_t children[2];
 for(unsigned group=0;group<2;group++){
  if(pp_channel_pair(channels[group]))return 17;
  children[group]=fork();if(children[group]<0)return 18;
  if(!children[group]){
   setpgid(0,0);pp_channel_close(channels[group][0]);if(group)pp_channel_close(channels[0][0]);
   if(dup2(views[group],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(19);
   char script[256];snprintf(script,sizeof(script),
#ifdef PP_FILE_MAPPINGS
    "/file-worker %u %d %d %d %d %d",
#else
    "/process-worker %u %d %d %d %d %d",
#endif
    group,device,views[0],views[1],channels[group][1].read,channels[group][1].write);
   execl("/bin/busybox","busybox","sh","-c",script,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);pp_channel_close(channels[group][1]);
 }
 close(device);close(views[0]);close(views[1]);
 for(auto *o:objects)if(o)bpf_object__close(o);
 for(unsigned phase=0;phase<5;phase++){
  // Both groups have selected their current table before either is released.
  for(unsigned g=0;g<2;g++)if(!byte(channels[g][0].read,'r'))return 20;
  for(unsigned g=0;g<2;g++)if(write(channels[g][0].write,"r",1)!=1)return 21;
#ifdef PP_FILE_MAPPINGS
  for(unsigned g=0;g<2;g++)if(!byte(channels[g][0].read,'b'))return 28;
  for(unsigned g=0;g<2;g++)if(write(channels[g][0].write,"b",1)!=1)return 29;
#endif
  for(unsigned g=0;g<2;g++)if(!byte(channels[g][0].read,'d'))return 22;
 }
#ifdef PP_FILE_MAPPINGS
 for(char phase:std::string("mk")){
  for(unsigned g=0;g<2;g++)if(!byte(channels[g][0].read,phase))return 31;
  if(compiled)for(unsigned v=0;v<2;v++){
   if(!file_program_alive(file_programs[v]))return 32;
   printf("file-lifetime,%u,%u,%s,1\n",v,file_programs[v],phase=='m'?"mappings":"child-mappings");
  }
  for(unsigned g=0;g<2;g++)if(write(channels[g][0].write,phase=='m'?"m":"g",1)!=1)return 33;
 }
#endif
 for(unsigned g=0;g<2;g++){pp_channel_close(channels[g][0]);int status;if(waitpid(children[g],&status,0)!=children[g]||!WIFEXITED(status)||WEXITSTATUS(status))return 23;}
#ifdef PP_FILE_MAPPINGS
 if(compiled)for(unsigned v=0;v<2;v++){
  unsigned attempt;for(attempt=0;attempt<2000;attempt++){if(!file_program_alive(file_programs[v]))break;usleep(1000);}
  if(attempt==2000||errno!=ENOENT)return 34;
  printf("file-lifetime,%u,%u,retired,1\n",v,file_programs[v]);
 }
#endif
 printf("process-summary,%s,2,5,20,20,360,10,%u,0\n",compiled?"compiled":"native",refusals);
 btf__free(native);return 0;
}
