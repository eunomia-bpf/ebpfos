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
#include "function_layout.h"
extern "C" {
#include "kernel_rule.h"
}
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
static word native_result_upper(unsigned kind)
{ if(kind>=36)return 0;
 if(kind>=32)return kind==32||kind==34?0x123456789aUL:0x12345678UL;
 return kind<27?0:kind==29||kind==30?0x123456789abcUL:0x123456789abcdeUL; }
static word expected(unsigned kind,word x)
{
 if(kind>=61)return (x+21)*3+(x&((1UL<<37)-1))*5+(x>>37)*7+(x+(kind==61?2:7))*11+(kind==62?expected(0,x):0);
 if(kind==59)return expected(1,x);
 if(kind==60)return (x*3+(x+1)*5+(x+2)*7)*23+((x+3)*11+(x+4)*13)*29+((x+5)*17+(x+6)*19)*31;
 if(kind>=57)return (word)(unsigned char)x*3+(x+1)*5+(x+(kind==57?2:7))*7+13+(kind==58?expected(0,x):0);
 if(kind>=55)return kind==55||x&1?(word)(long)(int)x*3+24:(word)(long)(int)x*5+30;
 if(kind>=52)return kind==54?expected(0,x)+(x+7)*23:x*7+11;
 if(kind>=48) {word prefix=kind>=50?expected(0,x):0;
  if(kind==48||kind==50)return ((x+1)&7)*3+(((x>>3)^0x15)&31)*5+(((x>>8)+prefix+3)&511)*7+(((x>>17)^0x1234)&32767)*11;
  return ((x+3)&((1UL<<37)-1))*19+((x>>37)^0x55aa55)*23+(((x+1)+prefix+7)&((1UL<<41)-1))*29+(((x+1)>>41)^0x334455)*31;}
 if(kind>=44) {word first=(x+(kind>=46?expected(0,x):0))*3+7;
  return kind==44||kind==46?first:first*19+((x+1)*5+11)*23;}
 if(kind>=40)return x*8+7+(kind>=42?expected(0,x):0);
 if(kind>=36) {unsigned size=kind==36?3:kind==37?4:kind==38?11:12;word sum=0;
  for(unsigned i=0;i<size;i++)sum+=(word)(unsigned char)((i<8?x:x+1)>>((i%8)*8))*(i*2+3);
  return sum*2+(kind>=38?expected(0,x):0);}
 if(kind==27)return (word)(long)(signed char)x;
 if(kind==28)return (word)(long)(unsigned char)x;
 if(kind==29)return (word)(long)(short)x;
 if(kind==30)return (word)(long)(unsigned short)x;
 if(kind==31)return (word)(long)bool(x&1);
 if(kind>=32) {unsigned size=kind==32?3:kind==33?4:kind==34?11:12;word sum=0;
  for(unsigned i=0;i<size;i++)sum+=(word)(unsigned char)((i<8?x:x+1)>>((i%8)*8))*(i*2+3);return sum;}
 if(kind==26)return (word)(long)(int)(x^0x80000000UL);
 if(kind==25)return (word)(long)(signed char)(x+0x80)*3+(word)(unsigned char)(x+0x81)*5+(word)(long)(short)(x+0x8002)*7+(word)(unsigned short)(x+0x8003)*11+(word)bool(x&1)*13+(word)(unsigned char)(x+5)*17+(word)(long)(signed char)(x+0x86)*19+(word)(unsigned short)(x+0x8007)*23;
 if(kind==23)return (word)(long)(int)(x^0x80000000UL)*3+(word)(unsigned)(x+0x80000001UL)*5+(word)(long)(-(int)x-2)*7+(word)(unsigned)(x+3)*11+(word)(long)(int)(x+4)*13+(word)(unsigned)(x+5)*17+(word)(long)(-(int)x-6)*19+(word)(unsigned)(x+0x80000007UL)*23;
 if(kind==24)return (word)(long)(int)(x^0x80000000UL)*3+7;
 if(kind==21)return x*3+(word)(long)(int)(x^0x80000000UL)*5+(word)(unsigned)(x+0x80000001UL)*7+(x+3)*11+(word)(long)(-(int)x-4)*13+(word)(unsigned)(x+0x80000005UL)*17+(word)(long)(int)(x+6)*19;
 if(kind==22)return expected(0,x)+(x+7)*23+(word)(long)(int)(x^0x80000000UL)*29+(word)(unsigned)(x+0x80000009UL)*31+(x+10)*37;
 if(kind==0)return x*3+(x+1)*5+(x+2)*7+(x+3)*11+(x+4)*13+(x+5)*17+(x+6)*19;
 if(kind==1)return expected(0,x)+(x+7)*23+(x+8)*29+(x+9)*31;
 if(kind==2)return x*3+(x+1)*5+(x+2)*7+(x+3)*11;
 if(kind==3)return x*3+(x+1)*5+(x+2)*7+(x+3)*11+(x+4)*13+(x+5)*17+(x+6)*19+(x+7)*23;
 if(kind==5)return x*3+(x+1)*5+(x+2)*7;
 if(kind==7)return (x*3+7)*19+(x*5+11)*23;
 if(kind==20)return expected(3,x);
 if(kind>=17)return expected(0,x)+(x+7)*23+(x+8)*29;
 if(kind==16) {
  abi_u128 a=((abi_u128)(x+1)<<64)|x,b=((abi_u128)(x+3)<<64)|(x+2),v=a^(b<<7)^(b>>61);
  return (word)v*19+(word)(v>>64)*23;
 }
 if(kind==14||kind==15)return x*7+11;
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
static int atomic_load(bpf_program *,bpf_prog_load_opts *opts,long) {
 opts->prog_flags&=~BPF_F_SLEEPABLE;return 0;
}
static unsigned task_context_check(const char *path,const char *directory,btf *native,
 btf *callbacks,int callback_fd) {
 FILE *csv=std::fopen((std::string(directory)+"/sleepable.csv").c_str(),"w");if(!csv)return 1;
 std::fputs("check,passed\n",csv);unsigned errors=0;
 auto check=[&](const char *name,bool passed){std::fprintf(csv,"%s,%u\n",name,passed);errors+=!passed;};
 bpf_object *object=nullptr;bpf_program *entry=nullptr;int fd=-1;
 for(unsigned mode=0;mode<3;++mode) {
  object=bpf_object__open_file(path,nullptr);if(libbpf_get_error(object))return 1;
  bpf_program *program;
  bpf_object__for_each_program(program,object) {
   bool selected=!std::strcmp(bpf_program__name(program),"__x64_sys_getpgid");
   bpf_program__set_autoload(program,selected);if(selected)entry=program;
  }
  if(!entry)return 1;
  check("original_function_program",bpf_program__type(entry)==BPF_PROG_TYPE_TRACING&&
        bpf_program__expected_attach_type(entry)==BPF_TRACE_REPLACE&&
        !std::strcmp(bpf_program__section_name(entry),"component.s/__x64_sys_getpgid"));
  bpf_program__set_flags(entry,BPF_F_EBPFOS_COMPONENT);
  if(!mode)bpf_program__set_prepare_load_fn(entry,atomic_load,0);
  if(mode==2&&bpf_program__set_attach_target(entry,0,"__x64_sys_getpgid"))return 1;
  std::vector<char> log(4<<20);bpf_program__set_log_buf(entry,log.data(),log.size());bpf_program__set_log_level(entry,2);
  int rc=bpf_object__load(object);
  FILE *file=std::fopen((std::string(directory)+(mode==2?"/sleepable-bound.verifier":mode?"/sleepable.verifier":"/atomic-sleep.verifier")).c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  check(mode==2?"named_source_entry_verified":mode?"sleepable_entry_verified":"atomic_sleep_rejected",mode?!rc:rc&&std::strstr(log.data(),"sleepable"));
  if(mode&&rc){std::fclose(csv);bpf_object__close(object);return errors;}
  if(mode<2){bpf_object__close(object);object=nullptr;}
 }
 fd=bpf_program__fd(entry);__u32 target=btf__find_by_name_kind(native,"__x64_sys_getpgid",BTF_KIND_FUNC);
 if(!target)return 1;
 union bpf_attr attr{};attr.link_create.attach_type=BPF_TRACE_ENTRY;
 attr.link_create.entry.count=1;attr.link_create.entry.target_btf_ids=reinterpret_cast<unsigned long>(&target);
 attr.link_create.entry.prog_fds=reinterpret_cast<unsigned long>(&fd);
 int ordinary=syscall(__NR_bpf,BPF_LINK_CREATE,&attr,sizeof(attr));
 check("general_context_binding_rejected",ordinary<0&&errno==EOPNOTSUPP);if(ordinary>=0)close(ordinary);
 bpf_link_create_opts direct{};direct.sz=sizeof(direct);direct.target_btf_id=target;
 int trampoline=bpf_link_create(fd,0,BPF_TRACE_REPLACE,&direct);
 check("general_trampoline_binding_rejected",trampoline<0);if(trampoline>=0)close(trampoline);
 bpf_insn rule_code[]={stack_insn(0xb7,0,0,0,1),stack_insn(0x95)};
 std::vector<char> log(65536);int rule=rt_kernel_rule_load(rule_code,2,log.data(),log.size(),"sleep_task");
 check("task_rule_verified",rule>=0);
 if(rule>=0) {
  bpf_kernel_rule_function members[2]{};
  members[0].btf_id=target;members[0].prog_fd=fd;
  members[1].btf_obj_fd=callback_fd;members[1].prog_fd=fd;
  members[1].btf_id=btf__find_by_name_kind(callbacks,"native_sleep_context_callback",BTF_KIND_FUNC);
  if(!members[1].btf_id)return 1;
  bpf_kernel_rule_version escaped{};escaped.function_flags=BPF_KERNEL_RULE_SCOPED_FUNCTIONS;
  escaped.function_count=2;escaped.function_btf_ids=reinterpret_cast<unsigned long>(members);
  int unsafe=rt_kernel_rule_link(rule,&escaped,1,0);
  check("private_member_gets_no_task_context",unsafe<0&&errno==EOPNOTSUPP);if(unsafe>=0)close(unsafe);
  bpf_kernel_rule_version version{};version.function_count=1;
  version.function_btf_ids=reinterpret_cast<unsigned long>(&target);
  version.function_prog_fds=reinterpret_cast<unsigned long>(&fd);
  long before=syscall(SYS_getpgid,0);
  int link=rt_kernel_rule_link(rule,&version,1,0);check("task_context_bound",link>=0);
  if(link>=0) {
   check("native_syscall_calls_sleepable_body",syscall(SYS_getpgid,0)==100001);
   check("task_binding_removed",!bpf_link_detach(link));close(link);
   check("native_syscall_restored",syscall(SYS_getpgid,0)==before);
  }
  close(rule);
 }
 bpf_object__close(object);std::fclose(csv);return errors;
}
static unsigned unused_tail_binding_check(const char *path,const char *directory,
 btf *native,int native_fd) {
 FILE *csv=std::fopen((std::string(directory)+"/unused-tail.csv").c_str(),"w");
 if(!csv)return 1;
 std::fputs("control,load_rc,link_rc,passed\n",csv);unsigned errors=0;
 for(unsigned mode=0;mode<4;++mode)for(unsigned trusted=0;trusted<2;++trusted) {
  const char *target_name=mode?"compiled_va_gp":"compiled_va_unused";
  bpf_object *object=bpf_object__open_file(path,nullptr);bpf_program *program,*entry=nullptr;
  if(libbpf_get_error(object)){std::fclose(csv);return 1;}
  loading_object=object;
  bpf_object__for_each_program(program,object) {
   bool match=!std::strcmp(bpf_program__name(program),target_name);
   bpf_program__set_autoload(program,match);if(match)entry=program;
  }
  btf *types=bpf_object__btf(object);
  int function=btf__find_by_name_kind(types,target_name,BTF_KIND_FUNC),tag_id=0;
  std::string original;
  for(unsigned id=1;id<btf__type_cnt(types);++id) {
   auto *tag=btf__type_by_id(types,id);
   const char *name=btf__name_by_offset(types,tag->name_off);
   if(btf_is_decl_tag(tag)&&tag->type==unsigned(function)&&
      (mode?cell_variadic_scalar_tail_tag(name)>0:
       !std::strcmp(name,"native:variadic_tail_unused"))) {tag_id=id;original=name;}
  }
  std::string changed=mode?original:"native:unproved_variadic_tail";
  if(mode==2)changed+=",u64";
  if(mode==3)changed="native:variadic_scalar_tail:s32,u64,u64,u64,u64,u64";
  int spelling=btf__add_str(types,changed.c_str());
  if(!entry||!tag_id||spelling<0){bpf_object__close(object);std::fclose(csv);return 1;}
  const_cast<btf_type *>(btf__type_by_id(types,tag_id))->name_off=spelling;
  if(mode) {
   // Keep a stronger synthetic prefix's declared incoming area consistent,
   // so the cold contract comparison, not a frame mismatch, rejects it.
   if(mode==2)for(unsigned id=1;id<btf__type_cnt(types);++id) {
    auto *tag=btf__type_by_id(types,id);
    if(!btf_is_decl_tag(tag)||tag->type!=unsigned(function))continue;
    unsigned incoming,outgoing,local,alignment;
    if(std::sscanf(btf__name_by_offset(types,tag->name_off),"bpf:stack-args:%u:%u:%u:%u",&incoming,&outgoing,&local,&alignment)!=4)continue;
    std::string frame="bpf:stack-args:"+std::to_string(incoming+8)+":"+std::to_string(outgoing)+":"+std::to_string(local)+":"+std::to_string(alignment);
    int name=btf__add_str(types,frame.c_str());if(name<0)return 1;
    const_cast<btf_type *>(btf__type_by_id(types,id))->name_off=name;
   }
   // An isolated constant body makes the cold type check reachable in both
   // tiers without granting or executing an anonymous-input read.
   // Preserve the instruction extent so existing BTF line offsets remain
   // valid. No original source body or anonymous load executes here.
   std::vector<bpf_insn> code(bpf_program__insn_cnt(entry),stack_insn(0xbf,0,0));
   if(code.size()<2){bpf_object__close(object);std::fclose(csv);return 1;}
   code.front()=stack_insn(0xb7,0,0,0,0);code.back()=stack_insn(0x95);
   if(bpf_program__set_insns(entry,code.data(),code.size())){bpf_object__close(object);std::fclose(csv);return 1;}
  }
  bpf_program__set_flags(entry,BPF_F_EBPFOS_COMPONENT|(trusted?BPF_F_TRUSTED_KERNEL:0));
  // Load the source-typed function independently. An explicit named attach
  // would already run the cold target check during load, before publication.
  std::vector<char> log(1<<20);bpf_program__set_log_buf(entry,log.data(),log.size());bpf_program__set_log_level(entry,2);
  int loaded=bpf_object__load(object),link=-1;
  if(!loaded) {
   __u32 fd=bpf_program__fd(entry),target=btf__find_by_name_kind(native,target_name,BTF_KIND_FUNC);
   union bpf_attr attr{};attr.link_create.attach_type=BPF_TRACE_ENTRY;
   attr.link_create.target_fd=native_fd;attr.link_create.entry.count=1;
   attr.link_create.entry.target_btf_ids=reinterpret_cast<unsigned long>(&target);
   attr.link_create.entry.prog_fds=reinterpret_cast<unsigned long>(&fd);
   link=syscall(__NR_bpf,BPF_LINK_CREATE,&attr,sizeof(attr));
  }
  int linked=loaded?-ECANCELED:link<0?-errno:0;
  // A recorded source target can bind during load. Either cold binding point
  // must reject this one changed guarantee; unrelated load errors still fail.
  bool passed=mode==1?(!loaded&&!linked):loaded==-EPROTOTYPE||(!loaded&&linked==-EPROTOTYPE);
  std::string link_result=loaded?"not_attempted":std::to_string(linked);
  std::fprintf(csv,"tail_contract_%u_%s,%d,%s,%u\n",mode,trusted?"trusted":"verified",loaded,link_result.c_str(),passed);
  errors+=!passed;if(link>=0)close(link);
  FILE *logfile=std::fopen((std::string(directory)+("/tail-contract-"+std::to_string(mode)+(trusted?".trusted":".verifier"))).c_str(),"w");
  if(logfile){std::fwrite(log.data(),1,strnlen(log.data(),log.size()),logfile);std::fclose(logfile);}
  bpf_object__close(object);
 }
 std::fclose(csv);return errors;
}
static unsigned scalar_tail_source_check(const char *path,const char *directory,btf *native)
{
 bpf_object *object=bpf_object__open_file(path,nullptr);
 if(libbpf_get_error(object))return 1;
 auto *types=bpf_object__btf(object);
 const char *names[]={"compiled_va_gp","compiled_va_stack","compiled_va_unused","compiled_va_narrow","compiled_va_narrow_stack"};
 unsigned expected[]={6,3,0,6,3},errors=0;
 const char *expected_types[]={"native:variadic_scalar_tail:u64,u64,u64,u64,u64,u64",
  "native:variadic_scalar_tail:u64,u64,u64",nullptr,
  "native:variadic_scalar_tail:s32,u32,u64,s32,u32,s32",
  "native:variadic_scalar_tail:s32,u32,u64"};
 FILE *csv=std::fopen((std::string(directory)+"/scalar-tail-source.csv").c_str(),"w");
 if(!csv){bpf_object__close(object);return 1;}
 std::fputs("function,source_requirement_matches,passed\n",csv);
 for(unsigned i=0;i<sizeof(names)/sizeof(names[0]);++i) {
  int id=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);
  int native_id=btf__find_by_name_kind(native,names[i],BTF_KIND_FUNC);
  const char *source_types=nullptr,*native_types=nullptr;
  bool passed=id>0&&native_id>0&&
   cell_variadic_scalar_tail_info(types,btf__type_by_id(types,id),&source_types)==expected[i]&&
   cell_variadic_scalar_tail_info(native,btf__type_by_id(native,native_id),&native_types)==expected[i];
  passed=passed&&(expected_types[i]?(source_types&&native_types&&
   !std::strcmp(source_types,expected_types[i])&&!std::strcmp(native_types,expected_types[i])):
   !source_types&&!native_types);
  std::fprintf(csv,"%s,%d,%d\n",names[i],passed,passed);errors+=!passed;
 }
 std::fclose(csv);bpf_object__close(object);return errors;
}

static unsigned callx_context_check(const char *path,const char *directory,btf *native,int btffd) {
 FILE *csv=std::fopen((std::string(directory)+"/callx-context.csv").c_str(),"w");if(!csv)return 1;
 std::fputs("control,load_rc,link_rc,passed\n",csv);unsigned errors=0;
 for(const char *name:{"compiled_field_call","compiled_mixed_callx"}) {
  bpf_object *object=bpf_object__open_file(path,nullptr);bpf_program *program,*entry=nullptr;
  if(libbpf_get_error(object))return 1;loading_object=object;
  bpf_object__for_each_program(program,object){bool match=!std::strcmp(bpf_program__name(program),name);bpf_program__set_autoload(program,match);if(match)entry=program;}
  if(!entry)return 1;bpf_program__set_flags(entry,BPF_F_EBPFOS_COMPONENT);
  std::vector<char> log(4<<20);bpf_program__set_log_buf(entry,log.data(),log.size());bpf_program__set_log_level(entry,2);
  int rc=bpf_object__load(object),link=-1,error=0;
  if(!rc){unsigned fd=bpf_program__fd(entry),target=btf__find_by_name_kind(native,name,BTF_KIND_FUNC);
   union bpf_attr attr{};attr.link_create.attach_type=BPF_TRACE_ENTRY;attr.link_create.target_fd=btffd;attr.link_create.entry.count=1;
   attr.link_create.entry.target_btf_ids=reinterpret_cast<unsigned long>(&target);attr.link_create.entry.prog_fds=reinterpret_cast<unsigned long>(&fd);
   link=syscall(__NR_bpf,BPF_LINK_CREATE,&attr,sizeof(attr));error=link<0?errno:0;}
  FILE *file=std::fopen((std::string(directory)+"/"+name+".verifier").c_str(),"w");if(!file)return 1;
  std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  bool passed=!rc&&link<0&&error==EOPNOTSUPP;std::fprintf(csv,"%s,%d,%d,%d\n",name,rc,-error,passed);errors+=!passed;
  if(link>=0)close(link);bpf_object__close(object);
 }
 std::fclose(csv);return errors;
}
static unsigned symbol_callx_check(const char *path,const char *directory,bool compiled=false)
{
 const char *names[]={"variadic_unused_symbol","variadic_live_symbol","variadic_mixed_symbol","ptr_fields_scalar","ptr_fields_null"};
 FILE *csv=std::fopen((std::string(directory)+(compiled?"/symbol-callx-compiled.csv":"/symbol-callx.csv")).c_str(),"w");
 if(!csv)return 1;
 std::fputs("control,load_rc,expected_admission,passed\n",csv);
 unsigned errors=0;
 for(const char *name:names) {
  if(compiled&&std::strcmp(name,names[0]))continue;
  bpf_object *object=bpf_object__open_file(path,nullptr);bpf_program *program,*entry=nullptr;
  if(libbpf_get_error(object)){std::fclose(csv);return 1;}
  loading_object=object;
  bpf_object__for_each_program(program,object) {
   bool match=!std::strcmp(bpf_program__name(program),name);
   bpf_program__set_autoload(program,match);if(match)entry=program;
  }
  if(!entry){bpf_object__close(object);std::fclose(csv);return 1;}
  bpf_program__set_flags(entry,BPF_F_EBPFOS_COMPONENT);
  std::vector<char> log(4<<20);bpf_program__set_log_buf(entry,log.data(),log.size());
  bpf_program__set_log_level(entry,2);
  int rc=bpf_object__load(object);bool expected=!std::strcmp(name,names[0]);
  FILE *file=std::fopen((std::string(directory)+"/"+name+(compiled?".compiled.verifier":".verifier")).c_str(),"w");
  if(!file){bpf_object__close(object);std::fclose(csv);return 1;}
  std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  bool passed=(!rc)==expected;
  if(!rc&&expected) {
   /* Native baseline and linked compiled body must remain distinguishable. */
   word context[38]{};context[0]=31;
   bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
   passed=!bpf_prog_test_run_opts(bpf_program__fd(entry),&run)&&!run.retval&&context[22]==(compiled?48UL:0UL);
  }
  std::fprintf(csv,"%s,%d,%d,%d\n",name,rc,expected,passed);errors+=!passed;
  bpf_object__close(object);
 }
 std::fclose(csv);return errors;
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
 const char *roots[]={"scalar7","scalar10","byval24","byval_rollback","result24","pairarg16","result9","result16","result_void","alignment","result_pointer","variadic_unused","variadic_gp","variadic_stack","empty_argument","empty_result","int128_result","pair_stack","int128_stack","aligned_stack","int128_rollback","variadic_narrow","variadic_narrow_stack","named32","named32_forward","subword","int_result","s8_result","u8_result","s16_result","u16_result","bool_result","record3","record4","record11","record12","record_arg3","record_arg4","record_arg11","record_arg12","noclass_gap","noclass_tail","noclass_gap_stack","noclass_tail_stack","union8","union16","union8_stack","union16_stack","fields32","fields128","fields32_stack","fields128_stack","empty_union_argument","empty_union_result","empty_union_stack","symbol_call","symbol_choice","packed_input","packed_input_stack","variadic_byval","variadic_result","ptr_fields","ptr_fields_stack"};
 const char *targets[]={"compiled7","compiled10","compiled_byval","compiled_rollback","compiled_sret","compiled_pairarg","compiled_packed","compiled_pair","compiled_void","compiled_alignment","compiled_pointer","compiled_va_unused","compiled_va_gp","compiled_va_stack","compiled_empty_argument","compiled_empty_result","compiled_int128","compiled_pair_stack","compiled_int128_stack","compiled_aligned_stack","compiled_int128_rollback","compiled_va_narrow","compiled_va_narrow_stack","compiled_named32","compiled_named32_forward","compiled_subword","compiled_int_result","compiled_s8_result","compiled_u8_result","compiled_s16_result","compiled_u16_result","compiled_bool_result","compiled_record3","compiled_record4","compiled_record11","compiled_record12","compiled_record_arg3","compiled_record_arg4","compiled_record_arg11","compiled_record_arg12","compiled_gap","compiled_tail","compiled_gap_stack","compiled_tail_stack","compiled_union8","compiled_union16","compiled_union8_stack","compiled_union16_stack","compiled_fields","compiled_wide_fields","compiled_fields_stack","compiled_wide_fields_stack","compiled_empty_union_argument","compiled_empty_union_result","compiled_empty_union_stack","compiled_symbol_call","compiled_symbol_choice","compiled_packed_input","compiled_packed_input_stack","compiled_va_byval","compiled_va_result","compiled_ptr_fields","compiled_ptr_fields_stack"};
 static_assert(sizeof(roots)/sizeof(roots[0])==sizeof(targets)/sizeof(targets[0]));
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
   if(ioctl(device,STACK_REQUEST_BASE+0x100U+n,&before)||before.result||before.result2||before.result3!=native_result_upper(n))return 10;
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
    if(direct&&n==11)failures+=symbol_callx_check(argv[5],argv[2],true);
    for(unsigned i=0;i<512;i++) {
     word x=i*0x9e3779b97f4a7c15UL^((i+1UL)<<47);
     stack_request request{fd,0,x,0,0,0};
     if(ioctl(device,STACK_REQUEST_BASE+0x100U+n,&request))return 11;
     word result=n==4?request.result*19+request.result2*23+request.result3*29:(n==6||n==7||n==16||n==45||n==47)?request.result*19+request.result2*23:request.result;
     failures+=result!=expected(n,x)||request.tier!=trusted;
     if(n==26)failures+=request.result2!=0x12345678;
     if(n>=27)failures+=request.result3!=native_result_upper(n);
     calls++;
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
    if(ioctl(device,STACK_REQUEST_BASE+0x100U+n,&after)||after.result||after.result2||after.result3!=native_result_upper(n))return 12;
   }
  }
  bool passed=!loaded&&!linked&&!failures;errors+=!passed;
  std::printf("%s,%d,%d,%d,%s,%s,%s,%u,%u,%u\n",roots[n],normal,loaded,linked,
   trusted?"trusted":"verified",caller_trusted[0]?"trusted":"verified",
   caller_trusted[1]?"trusted":"verified",calls,failures,passed);
  std::fflush(stdout);bpf_object__close(object);
 }
 if(direct)errors+=callx_context_check(argv[1],argv[2],native,btffd);
 if(direct)errors+=scalar_tail_source_check(argv[1],argv[2],native);
 if(direct)errors+=symbol_callx_check(argv[5],argv[2]);
 if(direct)errors+=task_context_check(argv[1],argv[2],base,native,btffd);
 if(direct)errors+=unused_tail_binding_check(argv[1],argv[2],native,btffd);
 btf__free(native);btf__free(base);close(btffd);close(device);if(direct)errors+=stack_controls(argv[2],true);return errors?13:0;
}
