// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include "abi.h"
#ifdef PP_VERIFIED_MANAGER
#include "manager_client.h"
#endif
static bpf_object *load(unsigned version)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(version?"/allow.o":"/deny.o",&options);int error=libbpf_get_error(object);
 if(!error){bpf_program *program;bpf_object__for_each_program(program,object)bpf_program__set_flags(program,bpf_program__flags(program)&~BPF_F_SLEEPABLE);error=bpf_object__load(object);}
 std::ofstream("/output/boundary-"+std::to_string(version)+".verifier")<<log;
 return error?nullptr:object;
}
static int remove_module(const char *name)
{return syscall(SYS_delete_module,name,O_NONBLOCK)?-errno:0;}
static int insert(const char *path,const std::string &arguments)
{
 int descriptor=open(path,O_RDONLY);if(descriptor<0)return -errno;
 int error=syscall(SYS_finit_module,descriptor,arguments.c_str(),0)?-errno:0;close(descriptor);return error;
}
static bool gone(unsigned program)
{
 for(unsigned i=0;i<2000;i++){
  int descriptor=bpf_prog_get_fd_by_id(program);if(descriptor<0)return errno==ENOENT;
  close(descriptor);usleep(1000);
 }
 return false;
}
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 3;
 int native=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);if(native<=0)return 4;
 printf("version,case,program_id,result\n");
 for(unsigned version=0;version<2;version++){
  auto *object=load(version);if(!object)return 5;
  int program=bpf_program__fd(bpf_object__next_program(object,nullptr));
  bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(program,&info,&size))return 6;
  int device=open("/dev/pp-versions",O_RDWR);if(device<0)return 7;
  pp_view_create request{};request.descriptor=-1;
  request.source={program,unsigned(native),unsigned(btf__find_by_name_kind(bpf_object__btf(object),"special_mapping_split",BTF_KIND_FUNC)),version};
#ifdef PP_VERIFIED_MANAGER
  request.descriptor=pp_manager_publish(&request.source,1);if(request.descriptor<0)return 8;
#else
  if(ioctl(device,PP_VIEW_CREATE,&request))return 8;
#endif
  if(dup2(request.descriptor,PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)return 8;
  close(request.descriptor);close(device);bpf_object__close(object);
  auto record=[&](const char *label,int actual,int expected=0){printf("%u,%s,%u,%d\n",version,label,info.id,actual);return actual==expected;};
  if(!record("producer-unloaded",remove_module("probe")))return 9;
  if(!record("consumer-unloaded",remove_module("view_peer")))return 10;
  // The table file alone must retain its own implementation and JIT graph.
  if(!record("owner-held",remove_module("view_owner"),-EWOULDBLOCK))return 11;
  int alive=bpf_prog_get_fd_by_id(info.id);if(alive<0)return 12;close(alive);
  if(!record("consumer-reloaded",insert("/view_peer.ko","")))return 13;
  std::string arguments=std::string("btf_address=")+argv[1]+" name_address="+argv[2];
  if(!record("producer-reloaded",insert("/probe.ko",arguments)))return 14;
  device=open("/dev/pp-versions",O_RDWR);if(device<0)return 15;
  auto *p=(unsigned char*)mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,device,0);if(p==MAP_FAILED)return 16;
  for(unsigned i=0;i<12288;i++)p[i]=(unsigned char)(i*17+3);
  errno=0;int result=mprotect(p+4096,4096,PROT_READ),error=errno;
  if(version){if(result||mprotect(p+4096,4096,PROT_READ|PROT_WRITE))return 17;}
  else if(result!=-1||error!=EINVAL)return 18;
  for(unsigned i=0;i<12288;i++)if(p[i]!=(unsigned char)(i*17+3))return 19;
  if(munmap(p,12288))return 20;close(device);record("old-table-call",0);
  close(PP_PROCESS_VIEW_FD);if(!gone(info.id))return 21;record("program-retired",0);
 }
 btf__free(types);return 0;
}
