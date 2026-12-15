// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <cerrno>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "record_result.h"
static int module_btf()
{
 __u32 id=0;
 while(!bpf_btf_get_next_id(id,&id)) {
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  bpf_btf_info info{};char name[128]{};__u32 size=sizeof(info);
  info.name=reinterpret_cast<unsigned long>(name);info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!std::strcmp(name,"p_record_result"))return fd;
  close(fd);
 }
 return -1;
}
static bpf_object *open_program(const char *path,const char *name,bpf_program **selected)
{
 bpf_object *object=bpf_object__open_file(path,nullptr);
 if(libbpf_get_error(object))return nullptr;
 bpf_program *program;*selected=nullptr;
 bpf_object__for_each_program(program,object) {
  bool match=!std::strcmp(bpf_program__name(program),name);
  bpf_program__set_autoload(program,match);if(match)*selected=program;
 }
 if(!*selected){bpf_object__close(object);return nullptr;}
 return object;
}
static bool loaded_under(bpf_program *program,__u32 policy)
{
 bpf_prog_info info{};__u32 size=sizeof(info);
 return !bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&size)&&
        size>=offsetof(bpf_prog_info,safety_policy)+sizeof(info.safety_policy)&&
        info.safety_policy==policy;
}
int main(int argc,char **argv)
{
 bool paired=argc==4;
 if(argc!=3&&!paired)return 2;
 std::string mode=paired?argv[3]:"";
 bool safe=!paired||mode=="--safe"||mode=="--safe-component";
 bool component=mode=="--safe-component"||mode=="--livepatch-component";
 if(paired&&!safe&&mode!="--livepatch"&&!component)return 2;
 unsigned failures=0;
 std::puts(paired?"program,load_rc,comparisons,errors":
           "program,load_rc,link_rc,expected_admission,passed,comparisons,errors");
 const char *names[]={"ro_first","ro_second","ro_only","ro_both","ro_wide","ro_array","bad_bounds","bad_write","bad_forged","bad_borrowed","bad_program_storage","bad_program_bridge","bad_second_branch","bad_hidden_bounds","bad_hidden_write","bad_hidden_borrowed","bad_hidden_overwrite","bad_hidden_program"};
 for(unsigned n=0;n<sizeof(names)/sizeof(names[0]);n++) {
  bpf_program *selected;bpf_object *object=open_program(argv[1],names[n],&selected);
  if(!object)return 3;
  std::vector<char> log(4<<20);bpf_program__set_log_buf(selected,log.data(),log.size());bpf_program__set_log_level(selected,2);
  auto policy=safe?BPF_POLICY_SAFE:BPF_POLICY_LIVEPATCH;
  if(bpf_program__set_safety_policy(selected,policy))return 10;
  if(component&&bpf_program__set_flags(selected,bpf_program__flags(selected)|BPF_F_EBPFOS_COMPONENT))return 11;
  int loaded=bpf_object__load(object);
  if(!loaded&&!loaded_under(selected,policy))return 16;
  // Only the six native reference functions have executable controls.
  // A permissive load verdict never selects a negative for execution.
  bool positive=n<6;
  FILE *file=std::fopen((std::string(argv[2])+"/"+names[n]+".verifier").c_str(),"w");
  if(!file)return 4;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  unsigned comparisons=0,errors=0;
  if(!loaded&&positive)for(unsigned i=0;i<512;i++) {
   word x=i*0x9e3779b97f4a7c15UL^((i+1UL)<<47),context[38]{};context[0]=x;
   bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
   if(bpf_prog_test_run_opts(bpf_program__fd(selected),&run)||run.retval)return 5;
   errors+=context[22]!=record_result_expected(n,x);comparisons++;
  }
  bool valid=!errors&&!std::strstr(log.data(),"verifier bug");
  if(paired) {
   // The guest test compares the same object under all four policies and modes.
   std::printf("%s,%d,%u,%u\n",names[n],loaded,comparisons,errors);
  } else {
   // The checked buffer keeps its program map. This is load-only.
   bool admitted=positive||!std::strcmp(names[n],"bad_hidden_program");
   valid=valid&&((loaded==0)==admitted);
   std::printf("%s,%d,0,%u,%u,%u,%u\n",names[n],loaded,admitted,valid,comparisons,errors);
  }
  failures+=!valid;
  std::fflush(stdout);
  bpf_object__close(object);
 }
 if(paired)return failures?1:0;
 int device=open("/dev/p_record_result",O_RDWR),btffd=module_btf();
 if(device<0||btffd<0)return 6;
 btf *base=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
 if(libbpf_get_error(base))return 7;
 btf *native=btf__parse_split("/sys/kernel/btf/p_record_result",base);
 if(libbpf_get_error(native))return 8;
 const char *roots[]={"entry_first","entry_second","entry_only","entry_both","entry_wide","entry_array"};
 const char *targets[]={"compiled_ro_first","compiled_ro_second","compiled_ro_only","compiled_ro_both","compiled_ro_wide","compiled_ro_array"};
 for(auto policy : {BPF_POLICY_SAFE,BPF_POLICY_LIVEPATCH}) {
  for(unsigned n=0;n<6;n++) {
   std::string label=std::string(policy==BPF_POLICY_SAFE?"safe-":"livepatch-")+roots[n];
   bpf_program *selected;bpf_object *object=open_program(argv[1],roots[n],&selected);
   if(!object)return 9;
   bpf_program__set_type(selected,BPF_PROG_TYPE_TRACING);
   bpf_program__set_expected_attach_type(selected,BPF_TRACE_REPLACE);
   if(bpf_program__set_flags(selected,BPF_F_EBPFOS_COMPONENT))return 11;
   if(bpf_program__set_safety_policy(selected,policy))return 10;
   if(bpf_program__set_attach_target(selected,0,targets[n]))return 10;
   std::vector<char> log(4<<20);bpf_program__set_log_buf(selected,log.data(),log.size());bpf_program__set_log_level(selected,2);
   int loaded=bpf_object__load(object),linked=-1,link=-1;unsigned comparisons=0,errors=0;
   FILE *file=std::fopen((std::string(argv[2])+"/"+label+".verifier").c_str(),"w");
   if(!file)return 11;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
   if(!loaded) {
    if(!loaded_under(selected,policy))return 16;
    record_result_request before{n,0,17,0};
    if(ioctl(device,RECORD_RESULT_REQUEST,&before)||before.result)return 12;
    __u32 target=btf__find_by_name_kind(native,targets[n],BTF_KIND_FUNC);
    unsigned fd=bpf_program__fd(selected);
    union bpf_attr attr{};attr.link_create.attach_type=BPF_TRACE_ENTRY;
    attr.link_create.target_fd=btffd;attr.link_create.entry.count=1;
    attr.link_create.entry.target_btf_ids=reinterpret_cast<unsigned long>(&target);
    attr.link_create.entry.prog_fds=reinterpret_cast<unsigned long>(&fd);
    link=syscall(__NR_bpf,BPF_LINK_CREATE,&attr,sizeof(attr));linked=link<0?-errno:0;
    if(link>=0)for(unsigned i=0;i<512;i++) {
     word x=i*0x9e3779b97f4a7c15UL^((i+1UL)<<47);
     record_result_request request{n,0,x,0};
     if(ioctl(device,RECORD_RESULT_REQUEST,&request))return 13;
     word expected=record_result_expected(n,x);
     if(request.result!=expected&&!errors)
      std::fprintf(stderr,"%s input=%lu expected=%lu actual=%lu\n",label.c_str(),x,expected,request.result);
     errors+=request.result!=expected;comparisons++;
    }
    if(link>=0&&close(link))return 14;
    record_result_request after{n,0,17,0};
    if(ioctl(device,RECORD_RESULT_REQUEST,&after)||after.result)return 14;
   }
   bool passed=!loaded&&!linked&&comparisons==512&&!errors;failures+=!passed;
   std::printf("%s,%d,%d,1,%u,%u,%u\n",label.c_str(),loaded,linked,passed,comparisons,errors);std::fflush(stdout);
   bpf_object__close(object);
  }
 }
 btf__free(native);btf__free(base);close(btffd);close(device);return failures?15:0;
}
