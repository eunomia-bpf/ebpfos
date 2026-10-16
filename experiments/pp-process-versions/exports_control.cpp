// SPDX-License-Identifier: GPL-2.0-only
// Exercise cold export resolution through every diagnostic object consumer.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <utility>
#include "manager_client.h"
static bool alive(unsigned id)
{int fd=bpf_prog_get_fd_by_id(id);if(fd<0)return false;close(fd);return true;}
#include "export_views.h"
static bpf_object *load(const char *name)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file((std::string("/")+name+".o").c_str(),&options);
 int error=libbpf_get_error(object);if(!error)error=bpf_object__load(object);
 std::ofstream(std::string("/output/")+name+".verifier")<<log;
 return error?nullptr:object;
}
static int split(void *mapping,unsigned long offset)
{
 errno=0;int rc=mprotect((char*)mapping+offset,4096,PROT_READ),error=errno;
 return !rc?0:rc==-1&&error==EINVAL?-22:1;
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool legacy=!strcmp(argv[1],"legacy");setvbuf(stdout,nullptr,_IOLBF,0);
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 3;
 if(pp_export_initialize(native))return 4;
 bpf_object *deny=load("deny"),*allow=load("allow");if(!deny||!allow)return 5;
 unsigned id=btf__find_by_name_kind(native,"special_mapping_split",BTF_KIND_FUNC);
 auto source=[&](bpf_object *object){return pp_select{bpf_program__fd(bpf_object__next_program(object,nullptr)),id,
  unsigned(btf__find_by_name_kind(bpf_object__btf(object),"special_mapping_split",BTF_KIND_FUNC)),0};};
 pp_select old=source(deny),changed=source(allow);
 int stable=pp_manager_publish(&old,1);if(stable<0||dup2(stable,PP_PROCESS_VIEW_FD)<0)return 6;
 int device=open("/dev/pp-versions",O_RDWR),file=open("/file-store/export-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 const unsigned long length=2*1024*1024;
 if(device<0||file<0||ftruncate(file,length))return 7;
 void *pages=mmap(nullptr,length,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);
 pp_file_bind original{(unsigned long)pages,length};
 if(pages==MAP_FAILED||ioctl(device,PP_FILE_BIND,&original))return 8;
 for(unsigned test=0;test<4;test++){
  const char *names[]={"policy-first","policy-last","missing-policy","duplicate-policy"};
  pp_select requests[2]={changed,pp_export_source};unsigned count=2;
  if(test==1)std::swap(requests[0],requests[1]);
  if(test==2){requests[0]=pp_export_source;count=1;}
  if(test==3)requests[1]=old;
  int view=pp_manager_publish(requests,count);if(view<0)return 9;
  for(unsigned operation=0;operation<5;operation++){
   if(dup2(stable,PP_PROCESS_VIEW_FD)<0||ioctl(device,PP_FILE_REBIND,0)<0||dup2(view,PP_PROCESS_VIEW_FD)<0)return 10;
   const char *operations[]={"file-bind","mm-rebind","object-create","device-mmap","measure"};
   int expected=test==1&&legacy?EPROTOTYPE:test==2?(legacy?EPROTOTYPE:ENOENT):test==3&&!legacy?ENOTUNIQ:0;
   int error=0,actual=0;void *mapping=MAP_FAILED;bool decision=false;
   if(operation==0){
    mapping=mmap(nullptr,3*4096,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);if(mapping==MAP_FAILED)return 11;
    pp_file_bind request{(unsigned long)mapping,3*4096};errno=0;
    if(ioctl(device,PP_FILE_BIND,&request))error=errno;
   }else if(operation==1){
    errno=0;if(ioctl(device,PP_FILE_REBIND,0)<0)error=errno;
    if(!error){actual=split(pages,4096+test*131072UL);decision=true;}
   }else if(operation==2){
    pp_object_create request{};errno=0;
    if(ioctl(device,PP_OBJECT_CREATE,&request))error=errno;
    else{mapping=mmap(nullptr,3*4096,PROT_READ|PROT_WRITE,MAP_SHARED,request.descriptor,0);close(request.descriptor);if(mapping==MAP_FAILED)return 12;}
   }else if(operation==3){
    errno=0;mapping=mmap(nullptr,3*4096,PROT_READ|PROT_WRITE,MAP_SHARED,device,0);
    if(mapping==MAP_FAILED)error=errno;
   }else{
    pp_measure sample{};errno=0;
    if(ioctl(device,PP_MEASURE,&sample))error=errno;
    else if(sample.calls!=1024||sample.sum)return 13;
   }
   if(error!=expected)return 14;
   if(!error&&mapping!=MAP_FAILED){actual=split(mapping,4096);decision=true;}
   if(decision&&actual)return 15;
   if(mapping!=MAP_FAILED&&munmap(mapping,3*4096))return 16;
   pp_file_measure sample{};sample.address=(unsigned long)pages;
   long long wanted=operation==1&&!error?0:-22*1024;
   if(ioctl(device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||sample.result.sum!=wanted)return 17;
   printf("export-control,%s,%s,%d,%d,%u,%d,%llu,%lld,1\n",names[test],operations[operation],expected,error,decision,actual,
          (unsigned long long)sample.result.calls,(long long)sample.result.sum);
  }
  close(view);
 }
 close(PP_PROCESS_VIEW_FD);close(stable);close(file);close(device);
 if(munmap(pages,length))return 18;
 pp_export_close();bpf_object__close(deny);bpf_object__close(allow);btf__free(native);
 printf("export-control-summary,%s,20,0\n",legacy?"legacy":"resolved");return 0;
}
