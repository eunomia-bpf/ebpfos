// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <cstdio>
#include <fstream>
#include "manager_client.h"
static bpf_object *load(const char *name)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 bpf_object *object=bpf_object__open_file((std::string("/")+name+".o").c_str(),&options);
 int error=libbpf_get_error(object);if(!error)error=bpf_object__load(object);
 std::ofstream(std::string("/output/")+name+".verifier")<<log;
 if(error)return nullptr;
 bpf_prog_info info{};unsigned bytes=sizeof(info);
 if(bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(object,nullptr)),&info,&bytes))return nullptr;
 printf("argument-loaded,%s,%u,%u,%u\n",name,info.id,info.verified_insns,info.nr_func_info);return object;
}
static pp_select source(bpf_object *object,unsigned native)
{return {bpf_program__fd(bpf_object__next_program(object,nullptr)),native,
 unsigned(btf__find_by_name_kind(bpf_object__btf(object),"special_mapping_split",BTF_KIND_FUNC)),2};}
int main()
{
 setvbuf(stdout,nullptr,_IOLBF,0);
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 2;
 unsigned native=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);
 bpf_object *valid=load("field");if(!valid)return 3;
 pp_select good=source(valid,native);int view=pp_manager_publish(&good,1);
 if(view<0||dup2(view,PP_PROCESS_VIEW_FD)<0)return 4;
 int file=open("/file-store/argument-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 if(file<0||ftruncate(file,3*4096))return 5;
 void *pages=mmap(nullptr,3*4096,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);close(file);
 int device=open("/dev/pp-versions",O_RDWR);if(pages==MAP_FAILED||device<0)return 6;
 pp_file_bind bind{(unsigned long)pages,3*4096};if(ioctl(device,PP_FILE_BIND,&bind))return 7;
 pp_file_measure before{};before.address=(unsigned long)pages;
 int expected=((before.address+4096)&65535)?-22:0;
 if(ioctl(device,PP_FILE_MEASURE,&before)||before.result.calls!=1024||before.result.sum!=1024*expected)return 8;
 for(const char *name:{"maximum-zero","maximum-small","buffer-count"}){
  bpf_object *object=load(name);if(!object)return 9;
  pp_select bad=source(object,native);
  for(unsigned width:{1,2}){
   pp_select request[2]={width==2?good:bad,bad};errno=0;
   int refused=pp_manager_publish(request,width),error=errno;
   if(refused!=-1||error!=EPROTOTYPE)return 10;
   pp_file_measure after{};after.address=(unsigned long)pages;
   if(ioctl(device,PP_FILE_MEASURE,&after)||after.result.calls!=before.result.calls||after.result.sum!=before.result.sum)return 11;
   printf("argument-refused,%s,%u,%d,%d,%llu,%lld,1\n",name,width,refused,error,
          (unsigned long long)after.result.calls,(long long)after.result.sum);
  }
  bpf_object__close(object);
 }
 if(munmap(pages,3*4096))return 12;
 close(device);close(view);close(PP_PROCESS_VIEW_FD);bpf_object__close(valid);btf__free(types);
 printf("argument-summary,3,6,0\n");return 0;
}
