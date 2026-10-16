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
#ifdef PP_VERIFIED_MANAGER
#include "manager_client.h"
#endif
static int id(const btf *b,const char *name){return btf__find_by_name_kind(b,name,BTF_KIND_FUNC);}
static bpf_object *load(const char *path,const char *tag)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,o,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 bpf_object *object=bpf_object__open_file(path,&o);
 int rc=libbpf_get_error(object);if(!rc){bpf_program *program;bpf_object__for_each_program(program,object)bpf_program__set_flags(program,bpf_program__flags(program)&~BPF_F_SLEEPABLE);rc=bpf_object__load(object);}
 std::ofstream(std::string("/output/")+tag+".verifier")<<log;
 if(rc){fprintf(stderr,"load %s: %d\n",path,rc);return nullptr;}return object;
}
static void dump(bpf_object *o,const char *label)
{
 bpf_prog_info info{};unsigned size=sizeof(info);int fd=bpf_program__fd(bpf_object__next_program(o,nullptr));
 if(bpf_obj_get_info_by_fd(fd,&info,&size))exit(20);
 std::vector<char> jit(info.jited_prog_len);std::vector<bpf_func_info> functions(info.nr_func_info);
 bpf_prog_info details{};details.jited_prog_len=jit.size();details.jited_prog_insns=(__u64)jit.data();details.nr_func_info=functions.size();details.func_info=(__u64)functions.data();details.func_info_rec_size=sizeof(bpf_func_info);
 if(bpf_obj_get_info_by_fd(fd,&details,&size)){perror("dump JIT");exit(21);}
 std::ofstream(std::string("/output/")+label+".jit",std::ios::binary).write(jit.data(),jit.size());
 printf("loaded,%s,%u,%u,%u\n",label,info.id,info.verified_insns,info.nr_func_info);
}
static int create(int device,const pp_select &source)
{
#ifdef PP_VERIFIED_MANAGER
 if(source.program>=0&&source.version<=1)return pp_manager_publish(&source,1);
#endif
 pp_view_create request{};request.source=source;request.descriptor=-1;
 if(ioctl(device,PP_VIEW_CREATE,&request))return -1;
 return request.descriptor;
}
static unsigned program_id(bpf_object *object)
{
 bpf_prog_info info{};unsigned size=sizeof(info);
 if(bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(object,nullptr)),&info,&size))return 0;
 return info.id;
}
static bool gone(unsigned id)
{
 for(unsigned i=0;i<2000;i++){
  errno=0;int fd=bpf_prog_get_fd_by_id(id);
  if(fd<0)return errno==ENOENT;
  close(fd);usleep(1000);
 }
 return false;
}
static bool token(int fd,char expected)
{char value;return read(fd,&value,1)==1&&value==expected;}
static int check(void *memory,unsigned version)
{
 auto *p=(unsigned char*)memory;
 errno=0;int result=mprotect(p+4096,4096,PROT_READ);
 if(version){if(result||mprotect(p+4096,4096,PROT_READ|PROT_WRITE))return 1;}
 else if(result!=-1||errno!=EINVAL)return 2;
 for(unsigned i=0;i<12288;i++)if(p[i]!=(unsigned char)(i*17+3))return 3;
 return 0;
}
int main()
{
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;
 int nid=id(native,"special_mapping_split"),device=open("/dev/pp-versions",O_RDWR);
 if(nid<=0||device<0)return 3;
 printf("case,version,program_id,result,alive_with_mapping,released_after_last_owner\n");
 // A later member fails after the first independent export was acquired.
 auto *partial=load("/deny.o","partial");if(!partial)return 4;
 pp_view_batch batch{};batch.descriptor=-1;
 unsigned partial_id=program_id(partial);
 batch.sources[0]={bpf_program__fd(bpf_object__next_program(partial,nullptr)),unsigned(nid),unsigned(id(bpf_object__btf(partial),"special_mapping_split")),0};
 batch.sources[1]=batch.sources[0];batch.sources[1].native_function=0;
 errno=0;int rc,saved;
#ifdef PP_VERIFIED_MANAGER
 int prepared=pp_manager_publish(batch.sources,2);saved=errno;rc=prepared<0?-1:0;if(prepared>=0)close(prepared);
#else
 rc=ioctl(device,PP_VIEW_BATCH_CREATE,&batch);saved=errno;
#endif
 bpf_object__close(partial);
 if(rc!=-1||saved!=EINVAL||batch.descriptor!=-1||!gone(partial_id))return 5;
 printf("partial-table,0,%u,%d,0,1\n",partial_id,-saved);
 // A readable but non-writable response must close the just-created view.
 auto *copy=load("/deny.o","copy-failure");if(!copy)return 6;
 unsigned copy_id=program_id(copy);
 auto *request=(pp_view_create*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(request==MAP_FAILED)return 7;
 request->source={bpf_program__fd(bpf_object__next_program(copy,nullptr)),unsigned(nid),unsigned(id(bpf_object__btf(copy),"special_mapping_split")),0};request->descriptor=-1;
 if(mprotect(request,4096,PROT_READ))return 8;
 errno=0;rc=ioctl(device,PP_VIEW_CREATE,request);saved=errno;
 if(munmap(request,4096))return 9;bpf_object__close(copy);
 if(rc!=-1||saved!=EFAULT||!gone(copy_id))return 10;
 printf("response-copy,0,%u,%d,0,1\n",copy_id,-saved);
 for(unsigned version=0;version<2;version++){
  std::string label="sole-owner-"+std::to_string(version);
  auto *object=load(version?"/allow.o":"/deny.o",label.c_str());if(!object)return 11;
  unsigned pid=program_id(object);
  pp_select source{bpf_program__fd(bpf_object__next_program(object,nullptr)),unsigned(nid),unsigned(id(bpf_object__btf(object),"special_mapping_split")),version};
  int view=create(device,source),channel[2];if(view<0||socketpair(AF_UNIX,SOCK_STREAM,0,channel))return 12;
  pid_t child=fork();if(child<0)return 13;
  if(!child){
   close(channel[0]);if(dup2(view,PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(14);
   void *p=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,device,0);if(p==MAP_FAILED)_exit(15);
   for(unsigned i=0;i<12288;i++)((unsigned char*)p)[i]=(unsigned char)(i*17+3);
   close(PP_PROCESS_VIEW_FD);close(view);bpf_object__close(object);
   if(write(channel[1],"r",1)!=1||!token(channel[1],'g'))_exit(16);
   int result=check(p,version);if(munmap(p,12288))result=1;close(device);close(channel[1]);_exit(result);
  }
  close(channel[1]);close(view);bpf_object__close(object);
  if(!token(channel[0],'r'))return 17;
  int alive=bpf_prog_get_fd_by_id(pid);if(alive<0)return 18;close(alive);
  if(write(channel[0],"g",1)!=1)return 19;close(channel[0]);
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status)||!gone(pid))return 20;
  printf("sole-mapping,%u,%u,0,1,1\n",version,pid);
 }
 close(device);btf__free(native);return 0;
}
