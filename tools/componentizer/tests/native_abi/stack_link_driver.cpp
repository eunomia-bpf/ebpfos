// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <algorithm>
#include <fstream>
#include <map>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "stack_types.h"
#include "stack_controls.h"
static std::map<std::string,__u32> frames;
static std::vector<__u32> trusted_sizes;
static bpf_object *loading_object;
static int prepare_native_frames(bpf_program *program,bpf_prog_load_opts *opts,long) {
 if(bpf_program__type(program)==BPF_PROG_TYPE_SYSCALL)opts->prog_flags|=BPF_F_SLEEPABLE;
 if(!(opts->prog_flags&BPF_F_TRUSTED_KERNEL))return 0;
 trusted_sizes.clear();auto *btf=bpf_object__btf(loading_object);
 for(unsigned i=0;i<opts->func_info_cnt;++i) {
  auto *info=reinterpret_cast<const bpf_func_info *>(static_cast<const char *>(opts->func_info)+i*opts->func_info_rec_size);
  auto *type=btf__type_by_id(btf,info->type_id);
  if(!type||btf_kind(type)!=BTF_KIND_FUNC)return -EINVAL;
  auto *name=btf__name_by_offset(btf,type->name_off);auto found=frames.find(name?name:"");
  if(found==frames.end())return -EINVAL;trusted_sizes.push_back(found->second);
 }
 opts->trusted_stack_sizes=trusted_sizes.data();opts->trusted_stack_size_cnt=trusted_sizes.size();return 0;
}
static word expected(unsigned kind,word x)
{
 if(kind==0)return x*3+(x+1)*5+(x+2)*7+(x+3)*11+(x+4)*13+(x+5)*17+(x+6)*19;
 if(kind==1)return expected(0,x)+(x+7)*23+(x+8)*29+(x+9)*31;
 if(kind==2)return x*3+(x+1)*5+(x+2)*7+(x+3)*11;
 if(kind==3)return x*3+(x+1)*5+(x+2)*7+(x+3)*11+(x+4)*13+(x+5)*17+(x+6)*19+(x+7)*23;
 if(kind==5)return x*3+(x+1)*5+(x+2)*7;
 if(kind==7)return (x*3+7)*19+(x*5+11)*23;
 if(kind==8)return x*7+11;
 if(kind==9)return x;
 if(kind==10)return '4';
 if(kind==11)return x+17;
 if(kind==12)return expected(0,x);
 if(kind==13)return expected(1,x)+(x+10)*37;
 if(kind==6)return (unsigned char)x*19+(x*7+11)*23;
 return (x*3+7)*19+(x*5+11)*23+(x*13+17)*29;
}
static int module_btf()
{
 __u32 id=0;
 while(!bpf_btf_get_next_id(id,&id)) {
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  bpf_btf_info info{};char name[128]{};__u32 size=sizeof(info);
  info.name=reinterpret_cast<unsigned long>(name);info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size) && !std::strcmp(name,"p_native_stack"))return fd;
  close(fd);
 }
 return -1;
}
int main(int argc,char **argv)
{
 bool direct=argc>=4&&!std::strcmp(argv[3],"--direct-entry");
 if(argc!=3&&!(direct&&argc==7))return 2;
 if(direct) {
  std::ifstream input(argv[6]);std::string name;__u32 bytes;
  while(input>>name>>bytes)frames[name]=bytes;
  libbpf_prog_handler_opts handler{};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare_native_frames;
  if(libbpf_register_prog_handler("component/",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,&handler)<0||
     libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 19;
 }
 int device=open("/dev/p_native_stack",O_RDWR),btffd=module_btf();
 if(device<0||btffd<0)return 3;
 btf *base=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
 if(libbpf_get_error(base))return 4;
 btf *native=btf__parse_split("/sys/kernel/btf/p_native_stack",base);
 if(libbpf_get_error(native))return 5;
 const char *roots[]={"scalar7","scalar10","byval24","byval_rollback","result24","pairarg16","result9","result16","result_void","alignment","result_pointer","variadic_unused","variadic_gp","variadic_stack"};
 const char *targets[]={"compiled7","compiled10","compiled_byval","compiled_rollback","compiled_sret","compiled_pairarg","compiled_packed","compiled_pair","compiled_void","compiled_alignment","compiled_pointer","compiled_va_unused","compiled_va_gp","compiled_va_stack"};
 unsigned errors=0;
 std::puts("program,normal_load_rc,load_rc,link_rc,entry_tier,caller_tier,callx_tier,native_linked_calls,errors,passed");
 for(unsigned n=0;n<(direct?sizeof(roots)/sizeof(roots[0]):11);n++) {
  bool trusted=false;
  bpf_object *object=nullptr;bpf_program *program,*selected=nullptr;
  std::vector<char> log(4<<20);FILE *file;int loaded=-1,normal=-1,linked=-1,link=-1;
  bool caller_trusted[2]={};
  for(unsigned attempt=0;attempt<(n>=12?2U:1U);++attempt) {
   object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 6;
   loading_object=object;
   bpf_object__for_each_program(program,object) {
    bool match=!std::strcmp(bpf_program__name(program),direct?targets[n]:roots[n]);
    bpf_program__set_autoload(program,match);if(match)selected=program;
   }
   if(!selected)return 7;
   bpf_program__set_type(selected,BPF_PROG_TYPE_TRACING);
   bpf_program__set_expected_attach_type(selected,BPF_TRACE_REPLACE);
   bpf_program__set_flags(selected,BPF_F_EBPFOS_COMPONENT|(attempt?BPF_F_TRUSTED_KERNEL:0));
   if(bpf_program__set_attach_target(selected,0,targets[n]))return 8;
   std::fill(log.begin(),log.end(),0);bpf_program__set_log_buf(selected,log.data(),log.size());
   bpf_program__set_log_level(selected,2);
   loaded=bpf_object__load(object);
   if(!attempt)normal=loaded;
   file=std::fopen((std::string(argv[2])+"/"+roots[n]+(attempt?".trusted":".verifier")).c_str(),"w");
   if(!file)return 9;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
   if(!loaded){trusted=attempt;break;}
   if(attempt==0&&n>=12){bpf_object__close(object);object=nullptr;}
  }
  unsigned calls=0,failures=0;
  if(!loaded) {
   unsigned fd=bpf_program__fd(selected);
   stack_request before{fd,0,17,0,0,0};
   if(ioctl(device,STACK_REQUEST_BASE+0x100U+n,&before)||before.result||before.result2||before.result3)return 10;
   __u32 target=btf__find_by_name_kind(native,targets[n],BTF_KIND_FUNC);
   union bpf_attr attr{};attr.link_create.attach_type=BPF_TRACE_ENTRY;
   attr.link_create.target_fd=btffd;attr.link_create.entry.count=1;
   attr.link_create.entry.target_btf_ids=reinterpret_cast<unsigned long>(&target);
   attr.link_create.entry.prog_fds=reinterpret_cast<unsigned long>(&fd);
   link=syscall(__NR_bpf,BPF_LINK_CREATE,&attr,sizeof(attr));linked=link<0?-errno:0;
   if(link>=0) {
    std::vector<bpf_object *> callers;std::vector<bpf_program *> call_entries;
    if(direct)for(int mode=0;mode<2;mode++) {
     bpf_object *caller=bpf_object__open_file(argv[4+mode],nullptr);bpf_program *call_entry=nullptr;
     if(libbpf_get_error(caller))return 14;
     bpf_object__for_each_program(program,caller) {
      bool match=!std::strcmp(bpf_program__name(program),roots[n]);
      bpf_program__set_autoload(program,match);if(match)call_entry=program;
     }
     if(!call_entry)return 15;
     bpf_program__set_flags(call_entry,BPF_F_EBPFOS_COMPONENT);
     std::fill(log.begin(),log.end(),0);
     bpf_program__set_log_buf(call_entry,log.data(),log.size());bpf_program__set_log_level(call_entry,2);
     loading_object=caller;
     int rc=bpf_object__load(caller);
     file=std::fopen((std::string(argv[2])+(mode?"/callx-":"/caller-")+roots[n]+".verifier").c_str(),"w");
     if(!file)return 16;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
     if(rc&&n>=11) {
      caller_trusted[mode]=true;
      bpf_object__close(caller);caller=bpf_object__open_file(argv[4+mode],nullptr);
      if(libbpf_get_error(caller))return 14;loading_object=caller;
      bpf_object__for_each_program(program,caller) {
       bool match=!std::strcmp(bpf_program__name(program),roots[n]);
       bpf_program__set_autoload(program,match);if(match)call_entry=program;
      }
      bpf_program__set_flags(call_entry,BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL);
      std::fill(log.begin(),log.end(),0);bpf_program__set_log_buf(call_entry,log.data(),log.size());bpf_program__set_log_level(call_entry,2);
      rc=bpf_object__load(caller);
      file=std::fopen((std::string(argv[2])+(mode?"/callx-":"/caller-")+roots[n]+".trusted").c_str(),"w");
      if(!file)return 16;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
     }
     if(rc)return 17;
     callers.push_back(caller);call_entries.push_back(call_entry);
    }
    for(unsigned i=0;i<512;i++) {
     word x=i*0x9e3779b97f4a7c15UL^((i+1UL)<<47);
     stack_request request{fd,0,x,0,0,0};
     if(ioctl(device,STACK_REQUEST_BASE+0x100U+n,&request))return 11;
     word result=n==4?request.result*19+request.result2*23+request.result3*29:(n==6||n==7)?request.result*19+request.result2*23:request.result;
     failures+=result!=expected(n,x)||request.tier!=trusted;calls++;
     for(auto *call_entry:call_entries) {
      word context[38]{};context[0]=x;
      bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
      if(bpf_prog_test_run_opts(bpf_program__fd(call_entry),&run)||run.retval)return 18;
      failures+=context[22]!=expected(n,x);
     }
    }
    for(auto *caller:callers)bpf_object__close(caller);
    close(link);
    stack_request after{fd,0,17,0,0,0};
    if(ioctl(device,STACK_REQUEST_BASE+0x100U+n,&after)||after.result||after.result2||after.result3)return 12;
   }
  }
  bool passed=!loaded&&!linked&&!failures;errors+=!passed;
  std::printf("%s,%d,%d,%d,%s,%s,%s,%u,%u,%u\n",roots[n],normal,loaded,linked,
   trusted?"trusted":"verified",caller_trusted[0]?"trusted":"verified",
   caller_trusted[1]?"trusted":"verified",calls,failures,passed);
  std::fflush(stdout);bpf_object__close(object);
 }
 btf__free(native);btf__free(base);close(btffd);close(device);if(direct)errors+=stack_controls(argv[2],true);return errors?13:0;
}
