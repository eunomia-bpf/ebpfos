// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <cerrno>
#include <sys/syscall.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/ioctl.h>
#include "stack_types.h"
#include "record_pointer.h"
static bool check_record_entry(const char *path, const char *output, bool contract)
{
 bpf_object *object=bpf_object__open_file(path,nullptr);
 if(libbpf_get_error(object))return false;
 bpf_program *program,*selected=nullptr;
 bpf_object__for_each_program(program,object) {
  bool match=!std::strcmp(bpf_program__name(program),contract?"record_entry_typed":"record_entry");
  bpf_program__set_autoload(program,match);if(match)selected=program;
 }
 if(!selected)return false;
 bpf_program__set_type(selected,BPF_PROG_TYPE_TRACING);
 bpf_program__set_expected_attach_type(selected,BPF_TRACE_REPLACE);
 bpf_program__set_flags(selected,BPF_F_EBPFOS_COMPONENT);
 const char *target_name=contract?"compiled_record_entry_pair":"compiled_record_pair";
 if(bpf_program__set_attach_target(selected,0,target_name))return false;
 int loaded=bpf_object__load(object),linked=0;unsigned calls=0,errors=0;
 if(!loaded) {
  btf *base=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
  if(libbpf_get_error(base))return false;
  btf *native=btf__parse_split("/sys/kernel/btf/p_record_pointer",base);
  if(libbpf_get_error(native))return false;
  __u32 target=btf__find_by_name_kind(native,target_name,BTF_KIND_FUNC);
  __u32 id=0;int btffd=-1;
  while(!bpf_btf_get_next_id(id,&id)) {
   int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
   bpf_btf_info info{};char name[128]{};__u32 size=sizeof(info);
   info.name=reinterpret_cast<unsigned long>(name);info.name_len=sizeof(name);
   if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!std::strcmp(name,"p_record_pointer")){btffd=fd;break;}
   close(fd);
  }
  if(btffd<0)return false;
  unsigned fd=bpf_program__fd(selected);
  union bpf_attr attr{};attr.link_create.attach_type=BPF_TRACE_ENTRY;
  attr.link_create.target_fd=btffd;attr.link_create.entry.count=1;
  attr.link_create.entry.target_btf_ids=reinterpret_cast<unsigned long>(&target);
  attr.link_create.entry.prog_fds=reinterpret_cast<unsigned long>(&fd);
  int device=-1;
  if(contract) {
   device=open("/dev/p_record_pointer",O_RDWR);
   record_entry_request before{17,0};
   if(device<0||ioctl(device,RECORD_ENTRY_REQUEST,&before)||before.result)return false;
  }
  int link=syscall(__NR_bpf,BPF_LINK_CREATE,&attr,sizeof(attr));linked=link<0?-errno:0;
  if(link>=0&&contract)for(unsigned i=0;i<512;i++) {
   word x=i*0x9e3779b97f4a7c15UL^((i+1UL)<<47),data=x+21;
   record_entry_request request{x,0};
   if(ioctl(device,RECORD_ENTRY_REQUEST,&request))return false;
   errors+=request.result!=record_pair_value({&data,x+1},x+2);calls++;
  }
  if(link>=0)close(link);
  if(contract) {
   record_entry_request after{17,0};
   if(ioctl(device,RECORD_ENTRY_REQUEST,&after)||after.result)return false;
   close(device);
  }
  close(btffd);btf__free(native);btf__free(base);
 }
 bool passed=!loaded&&(contract?!linked&&calls==512&&!errors:linked==-EPROTOTYPE);
 FILE *file=std::fopen((std::string(output)+(contract?"/entry-value.csv":"/entry-contract.csv")).c_str(),"w");
 if(!file)return false;
 std::fprintf(file,"load_rc,link_rc,native_calls,errors,passed\n%d,%d,%u,%u,%u\n",loaded,linked,calls,errors,passed);
 std::fclose(file);bpf_object__close(object);
 return passed;
}
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 const char *names[]={"global_pair","native_pair","indirect_pair","global_wide","native_wide","indirect_wide","global_rollback","native_rollback","indirect_rollback","bad_global_pair","bad_native_wide","bad_indirect_pair","null_global_pair","null_native_wide","null_indirect_pair","bad_write_pair"};
 unsigned errors=0;std::puts("program,load_rc,expected_admission,passed,comparisons,errors");
 for(unsigned n=0;n<sizeof(names)/sizeof(names[0]);n++) {
  bpf_object *object=bpf_object__open_file(argv[1],nullptr);
  if(libbpf_get_error(object))return 3;
  bpf_program *program,*selected=nullptr;
  bpf_object__for_each_program(program,object) {
   bool match=!std::strcmp(bpf_program__name(program),names[n]);
   bpf_program__set_autoload(program,match);if(match)selected=program;
  }
  if(!selected)return 4;
  std::vector<char> log(4<<20);bpf_program__set_log_buf(selected,log.data(),log.size());
  bpf_program__set_log_level(selected,2);
  int rc=bpf_object__load(object);unsigned failures=0,comparisons=0;bool expected=n<9;
  FILE *file=std::fopen((std::string(argv[2])+"/"+names[n]+".verifier").c_str(),"w");
  if(!file)return 5;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  if(!rc&&expected)for(unsigned i=0;i<512;i++) {
   word x=i*0x9e3779b97f4a7c15UL^((i+1UL)<<47),context[38]{};context[0]=x;
   bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
   if(bpf_prog_test_run_opts(bpf_program__fd(selected),&run)||run.retval)return 6;
   word data=x+21;unsigned kind=n/3;
   word value=kind==0?record_pair_value({&data,x+1},x+2):kind==1?record_wide_value({x+1,&data,x+2},x+2):
       record_rollback_value(x,x+1,x+2,x+3,x+4,{&data,x+1},x+2);
   if(n%3==2&&(x&1))value^=RECORD_POINTER_BIAS;
   failures+=context[22]!=value;comparisons++;
  }
  bool passed=(rc==0)==expected&&!failures&&!std::strstr(log.data(),"verifier bug");errors+=!passed;
  std::printf("%s,%d,%u,%u,%u,%u\n",names[n],rc,expected,passed,comparisons,failures);
  std::fflush(stdout);bpf_object__close(object);
 }
 return errors||!check_record_entry(argv[1],argv[2],false)||!check_record_entry(argv[1],argv[2],true)?7:0;
}
