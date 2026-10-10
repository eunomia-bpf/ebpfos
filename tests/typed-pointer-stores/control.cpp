// SPDX-License-Identifier: GPL-2.0-only
// Load diagnostics; execute valid private-object reads/insertion only after negatives.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cerrno>
#include <cstring>
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>
#include "../../tools/componentizer/idioms/field_authority.h"
struct NamedFields {
  const btf *types=nullptr;
  std::vector<std::string> names;
  std::vector<ebpfos_named_field_access> writes;
  std::vector<bpf_ebpfos_field_access> bound;
};
static int bind_fields(bpf_program *, bpf_prog_load_opts *opts, long cookie) {
  auto &fields=*reinterpret_cast<NamedFields *>(cookie);
  fields.bound.resize(fields.writes.size());__u32 count=0;
  int rc=ebpfos_bind_field_authority(fields.types,opts->func_info,opts->func_info_cnt,
    opts->func_info_rec_size,fields.writes.data(),fields.writes.size(),
    fields.bound.data(),fields.bound.size(),&count);
  if(rc)return rc;
  opts->ebpfos_field_accesses=count?fields.bound.data():nullptr;opts->ebpfos_field_access_cnt=count;
  printf("AUTHORITY bound=%u functions=%u\n",count,opts->func_info_cnt);
  return 0;
}
static std::vector<char> logbuf(8<<20);
static bpf_insn op(unsigned char code,unsigned d,unsigned s,short off,int imm) {
  bpf_insn i={};i.code=code;i.dst_reg=d;i.src_reg=s;i.off=off;i.imm=imm;return i;
}
static int syscall_bpf(int cmd,bpf_attr &a) {return syscall(__NR_bpf,cmd,&a,sizeof(a));}
static int member_offset(const btf *types,int id,const char *name);
static void log(const std::string &name) {
  std::ofstream file(name+".verifier");file<<logbuf.data();
}
static int object(const char *path,const char *fieldpath,bool run,bool effects=false) {
  NamedFields fields;
  std::ifstream input(fieldpath);std::string name;ebpfos_named_field_access field={};
  while(input>>name>>field.btf_id>>field.offset>>field.size) {
    fields.names.push_back(name);fields.writes.push_back(field);
  }
  for(unsigned i=0;i<fields.writes.size();i++)fields.writes[i].function=fields.names[i].c_str();
  LIBBPF_OPTS(libbpf_prog_handler_opts,handler_opts,
    .cookie=reinterpret_cast<long>(&fields),.prog_prepare_load_fn=bind_fields);
  int handler=libbpf_register_prog_handler("memory_control",
    static_cast<bpf_prog_type>(BPF_PROG_TYPE_NETFILTER+1),static_cast<bpf_attach_type>(0),&handler_opts);
  if(handler<0)return handler;
  LIBBPF_OPTS(bpf_object_open_opts, options,
    .kernel_log_buf=logbuf.data(),.kernel_log_size=logbuf.size(),.kernel_log_level=2);
  auto *obj=bpf_object__open_file(path,&options);
  int rc=libbpf_get_error(obj);
  bpf_program *program=nullptr;
  if(!rc) {
    const btf *types=bpf_object__btf(obj);
    fields.types=types;
    for(unsigned id=1;types && id<btf__type_cnt(types);id++) {
      auto *t=btf__type_by_id(types,id);
      if(btf_kind(t)==BTF_KIND_FUNC)
        printf("FUNCTION file=%s name=%s linkage=%u\n",path,btf__name_by_offset(types,t->name_off),btf_vlen(t));
    }
    program=bpf_object__next_program(obj,nullptr);
    bpf_program__set_type(program,static_cast<bpf_prog_type>(BPF_PROG_TYPE_NETFILTER+1));
    bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT);
    rc=bpf_object__load(obj);
    // A libbpf fallback without function BTF does not test this model.
    if(!rc && bpf_object__btf_fd(obj)<0)rc=-ENODATA;
  }
  printf("CASE file=%s rc=%d errno=%d fields=%zu btf_fd=%d\n",path,rc,rc?errno:0,fields.bound.size(),!libbpf_get_error(obj)?bpf_object__btf_fd(obj):-1);log(path);
  if(!rc) {
    bpf_prog_info info={};unsigned size=sizeof(info);
    if(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size) && info.jited_prog_len) {
      std::vector<char> machine(info.jited_prog_len);
      info={};info.jited_prog_len=machine.size();info.jited_prog_insns=(__u64)machine.data();
      if(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size)) {
        std::ofstream file(std::string(path)+".jit",std::ios::binary);
        file.write(machine.data(),machine.size());
      }
    }
  }
  if(!rc && run)for(unsigned n=0;n<64;n++) {
    __u64 value=n;
    __u64 state[24]={};
    LIBBPF_OPTS(bpf_test_run_opts,opts,.ctx_in=&value,.ctx_out=effects?state:nullptr,
      .ctx_size_in=sizeof(value),.ctx_size_out=effects?static_cast<__u32>(sizeof(state)):0);
    int err=bpf_prog_test_run_opts(bpf_program__fd(program),&opts);
    if(effects) {
      printf("BPF_EFFECT case=lru input=%u state=",n);
      for(unsigned i=0;i<24;i++)printf("%s%llu",i?",":"",(unsigned long long)state[i]);
      printf(" rc=%d\n",err);
    }else printf("BPF input=%u result=%u rc=%d\n",n,opts.retval,err);
    if(err)rc=err;
  }
  if(!libbpf_get_error(obj))bpf_object__close(obj);
  libbpf_unregister_prog_handler(handler);
  return rc;
}
static void calibrate(const btf *kernel) {
  int list=btf__find_by_name_kind(kernel,"list_head",BTF_KIND_STRUCT);
  if(list<=0){printf("CALIBRATION missing_list_type\n");return;}
  auto *types=btf__new_empty();
  int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int pointer=btf__add_ptr(types,0);
  int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",pointer);
  int function=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
  int btf_fd=btf__load_into_kernel(types);
  if(btf_fd<0){printf("CALIBRATION btf_error=%d\n",btf_fd);btf__free(types);return;}
  bpf_func_info info={0,static_cast<__u32>(function)};
  for(unsigned mode=0;mode<4;mode++) {
    // Context list is a valid private kernel fixture. The loaded next is
    // typed by actual vmlinux BTF, not a map or locally allocated BPF object.
    std::vector<bpf_insn> code={
      op(BPF_LDX|BPF_DW|BPF_MEM,2,1,16,0),
      op(BPF_LDX|BPF_DW|BPF_MEM,3,2,0,0)};
    if(mode==3)code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,7));
    code.push_back(op(BPF_STX|BPF_DW|BPF_MEM,3,2,8,0));
    code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0));
    code.push_back(op(BPF_JMP|BPF_EXIT,0,0,0,0));
    bpf_ebpfos_field_access f={static_cast<__u32>(list),8,8,0};
    if(mode==2)f.offset=0;
    bpf_attr a={};a.prog_type=BPF_PROG_TYPE_NETFILTER+1;a.prog_flags=BPF_F_EBPFOS_COMPONENT;
    a.insns=(__u64)code.data();a.insn_cnt=code.size();a.license=(__u64)"GPL";
    a.prog_btf_fd=btf__fd(types);a.func_info=(__u64)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);
    if(mode!=1){a.ebpfos_field_accesses=(__u64)&f;a.ebpfos_field_access_cnt=1;}
    a.log_buf=(__u64)logbuf.data();a.log_size=logbuf.size();a.log_level=2;
    memset(logbuf.data(),0,logbuf.size());int fd=syscall_bpf(BPF_PROG_LOAD,a);int error=errno;
    printf("CALIBRATION mode=%u admitted=%d errno=%d executed=0\n",mode,fd>=0,fd<0?error:0);
    log("calibration-"+std::to_string(mode));if(fd>=0)close(fd);
  }
  int taskvar=btf__find_by_name_kind(kernel,"current_task",BTF_KIND_VAR);
  if(taskvar>0) {
    std::vector<bpf_insn> code={
      op(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,taskvar),op(0,0,0,0,0),
      op(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr),
      op(BPF_LDX|BPF_DW|BPF_MEM,1,0,0,0),
      op(BPF_LDX|BPF_W|BPF_MEM,0,1,0,0),op(BPF_JMP|BPF_EXIT,0,0,0,0)};
    bpf_attr a={};a.prog_type=BPF_PROG_TYPE_NETFILTER+1;a.prog_flags=BPF_F_EBPFOS_COMPONENT;
    a.insns=(__u64)code.data();a.insn_cnt=code.size();a.license=(__u64)"GPL";
    a.log_buf=(__u64)logbuf.data();a.log_size=logbuf.size();a.log_level=2;
    memset(logbuf.data(),0,logbuf.size());int fd=syscall_bpf(BPF_PROG_LOAD,a);int error=errno;
    printf("CALIBRATION current_task_slot admitted=%d errno=%d executed=0\n",fd>=0,fd<0?error:0);
    log("current-task-slot");if(fd>=0)close(fd);
  }
  for(auto *name:{"cpu_number","this_cpu_off"}) {
    int variable=btf__find_by_name_kind(kernel,name,BTF_KIND_VAR);
    if(variable<=0){printf("CALIBRATION scalar_slot=%s missing_BTF_VAR\n",name);continue;}
    int width=btf__resolve_size(kernel,btf__type_by_id(kernel,variable)->type);
    if(width!=4 && width!=8)continue;
    for(unsigned write=0;write<2;write++) {
      std::vector<bpf_insn> code={
        op(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,variable),op(0,0,0,0,0),
        op(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr)};
      if(write)code.push_back(op(BPF_ST|BPF_MEM|(width==4?BPF_W:BPF_DW),0,0,0,0));
      code.push_back(op(BPF_LDX|BPF_MEM|(width==4?BPF_W:BPF_DW),0,0,0,0));
      code.push_back(op(BPF_JMP|BPF_EXIT,0,0,0,0));
      bpf_attr a={};a.prog_type=BPF_PROG_TYPE_NETFILTER+1;a.prog_flags=BPF_F_EBPFOS_COMPONENT;
      a.insns=(__u64)code.data();a.insn_cnt=code.size();a.license=(__u64)"GPL";
      a.log_buf=(__u64)logbuf.data();a.log_size=logbuf.size();a.log_level=2;
      memset(logbuf.data(),0,logbuf.size());int fd=syscall_bpf(BPF_PROG_LOAD,a);int error=errno;
      printf("CALIBRATION scalar_slot=%s write=%u admitted=%d errno=%d executed=0\n",name,write,fd>=0,fd<0?error:0);
      log(std::string(name)+(write?"-write":"-read"));if(fd>=0)close(fd);
    }
  }
  int variable=btf__find_by_name_kind(kernel,"rcu_data",BTF_KIND_VAR);
  int type=btf__find_by_name_kind(kernel,"rcu_data",BTF_KIND_STRUCT);
  int offset=type>0 ? member_offset(kernel,type,"cpu") : -1;
  if(variable>0 && offset>=0)for(unsigned write=0;write<2;write++) {
    std::vector<bpf_insn> code={
      op(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,variable),op(0,0,0,0,0),
      op(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr)};
    if(write)code.push_back(op(BPF_ST|BPF_W|BPF_MEM,0,0,offset,0));
    code.push_back(op(BPF_LDX|BPF_W|BPF_MEM,0,0,offset,0));
    code.push_back(op(BPF_JMP|BPF_EXIT,0,0,0,0));
    bpf_ebpfos_field_access f={static_cast<__u32>(type),static_cast<__u32>(offset),4,0};
    bpf_attr a={};a.prog_type=BPF_PROG_TYPE_NETFILTER+1;a.prog_flags=BPF_F_EBPFOS_COMPONENT;
    a.insns=(__u64)code.data();a.insn_cnt=code.size();a.license=(__u64)"GPL";
    a.prog_btf_fd=btf__fd(types);a.func_info=(__u64)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);
    if(write){a.ebpfos_field_accesses=(__u64)&f;a.ebpfos_field_access_cnt=1;}
    a.log_buf=(__u64)logbuf.data();a.log_size=logbuf.size();a.log_level=2;
    memset(logbuf.data(),0,logbuf.size());int fd=syscall_bpf(BPF_PROG_LOAD,a);int error=errno;
    printf("CALIBRATION scalar_slot=percpu_struct write=%u admitted=%d errno=%d executed=0\n",write,fd>=0,fd<0?error:0);
    log(std::string("percpu_struct")+(write?"-write":"-read"));if(fd>=0)close(fd);
  }
  btf__free(types);
}
static void matrix(const btf *kernel) {
  int list=btf__find_by_name_kind(kernel,"list_head",BTF_KIND_STRUCT);
  auto *types=btf__new_empty();
  int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int pointer=btf__add_ptr(types,0);
  int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",pointer);
  int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
  int writer=btf__add_func(types,"writer",BTF_FUNC_GLOBAL,proto);
  btf__add_decl_tag(types,"arg:ctx",writer,0);
  if(btf__load_into_kernel(types)<0){printf("MATRIX BTF_LOAD_FAILED\n");return;}
  bpf_func_info info[]={{0,static_cast<__u32>(entry)},{2,static_cast<__u32>(writer)}};
  for(auto *name:{"list-live","list-live-checked","null","scalar7","immediate7","atomic-add7","incompatible","missing","other-global","invalid-global-arg","partial-pointer","percpu-address","nullable-null-chain","nullable-null-chain-checked"}) {
    std::string mode=name;
    std::vector<bpf_insn> code;
    if(mode=="invalid-global-arg") {
      code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,7));
      code.push_back(op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1));
      code.push_back(op(BPF_JMP|BPF_EXIT,0,0,0,0));info[1].insn_off=3;
    }else {
      code={op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),op(BPF_JMP|BPF_EXIT,0,0,0,0)};
      info[1].insn_off=2;
    }
    code.push_back(op(BPF_LDX|BPF_DW|BPF_MEM,2,1,16,0));
    if(mode=="list-live" || mode=="list-live-checked")code.push_back(op(BPF_LDX|BPF_DW|BPF_MEM,3,2,0,0));
    else code.push_back(op(BPF_ALU64|BPF_MOV|BPF_X,3,2,0,0));
    if(mode=="scalar7" || mode=="null")code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,mode=="null"?0:7));
    if(mode=="incompatible")code.push_back(op(BPF_LDX|BPF_DW|BPF_MEM,2,1,0,0));
    if(mode=="percpu-address") {
      int variable=btf__find_by_name_kind(kernel,"rcu_data",BTF_KIND_VAR);
      if(variable<=0){printf("MATRIX case=%s prerequisite_missing=1\n",name);continue;}
      code.push_back(op(BPF_LD|BPF_DW|BPF_IMM,2,BPF_PSEUDO_BTF_ID,0,variable));code.push_back(op(0,0,0,0,0));
    }
    if(mode=="nullable-null-chain" || mode=="nullable-null-chain-checked") {
      code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,4,0,0,0));
      code.push_back(op(BPF_STX|BPF_DW|BPF_MEM,2,4,8,0));
      code.push_back(op(BPF_LDX|BPF_DW|BPF_MEM,3,2,8,0));
    }
    // This is an explicit source condition in the positive control. The
    // original canonical bodies below receive no inserted condition.
    if(mode=="list-live-checked" || mode=="nullable-null-chain-checked")
      code.push_back(op(BPF_JMP|BPF_JEQ|BPF_K,3,0,1,0));
    if(mode=="immediate7")code.push_back(op(BPF_ST|BPF_DW|BPF_MEM,3,0,8,7));
    else if(mode=="atomic-add7") {
      code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,7));
      code.push_back(op(BPF_STX|BPF_DW|BPF_ATOMIC,3,2,8,BPF_ADD));
    }else code.push_back(op(BPF_STX|(mode=="partial-pointer"?BPF_W:BPF_DW)|BPF_MEM,3,2,8,0));
    code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0));
    code.push_back(op(BPF_JMP|BPF_EXIT,0,0,0,0));
    bpf_ebpfos_field_access f={static_cast<__u32>(list),8,mode=="partial-pointer"?4u:8u,mode=="other-global"?0u:1u};
    bpf_attr a={};a.prog_type=BPF_PROG_TYPE_NETFILTER+1;a.prog_flags=BPF_F_EBPFOS_COMPONENT;
    a.insns=(__u64)code.data();a.insn_cnt=code.size();a.license=(__u64)"GPL";
    a.prog_btf_fd=btf__fd(types);a.func_info=(__u64)info;a.func_info_cnt=2;a.func_info_rec_size=sizeof(info[0]);
    if(mode!="missing"){a.ebpfos_field_accesses=(__u64)&f;a.ebpfos_field_access_cnt=1;}
    a.log_buf=(__u64)logbuf.data();a.log_size=logbuf.size();a.log_level=2;
    memset(logbuf.data(),0,logbuf.size());int fd=syscall_bpf(BPF_PROG_LOAD,a);int error=errno;
    printf("MATRIX case=%s admitted=%d errno=%d btf_fd=%d executed=0\n",name,fd>=0,fd<0?error:0,btf__fd(types));
    log("matrix-"+mode);if(fd>=0)close(fd);
    if(fd>=0 && mode!="null" && mode!="list-live" &&
       mode!="list-live-checked" && mode!="nullable-null-chain-checked")std::exit(3);
  }
  btf__free(types);
}
static int insertion(const btf *kernel, bool checked=false) {
  int list=btf__find_by_name_kind(kernel,"list_head",BTF_KIND_STRUCT);
  auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int pointer=btf__add_ptr(types,0),proto=btf__add_func_proto(types,integer);
  btf__add_func_param(types,"ctx",pointer);
  int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
  int writer=btf__add_func(types,"writer",BTF_FUNC_GLOBAL,proto);
  btf__add_decl_tag(types,"arg:ctx",writer,0);
  if(list<=0 || btf__load_into_kernel(types)<0)return 2;
  bpf_func_info info[]={{0,static_cast<__u32>(entry)},{2,static_cast<__u32>(writer)}};
  std::vector<bpf_insn> code={op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),op(BPF_JMP|BPF_EXIT,0,0,0,0),
    op(BPF_LDX|BPF_DW|BPF_MEM,2,1,16,0),op(BPF_LDX|BPF_DW|BPF_MEM,3,2,0,0),
    op(BPF_LDX|BPF_DW|BPF_MEM,4,1,56,0),op(BPF_STX|BPF_DW|BPF_MEM,3,4,8,0),
    op(BPF_STX|BPF_DW|BPF_MEM,4,3,0,0),op(BPF_STX|BPF_DW|BPF_MEM,4,2,8,0),
    op(BPF_STX|BPF_DW|BPF_MEM,2,4,0,0),op(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),
    op(BPF_JMP|BPF_EXIT,0,0,0,0)};
  // Separate positive source control: an explicit condition around the
  // insertion expression, never a guard inserted into canonical Linux IR.
  if(checked)code.insert(code.begin()+4,op(BPF_JMP|BPF_JEQ|BPF_K,3,0,5,0));
  bpf_ebpfos_field_access fields[]={{static_cast<__u32>(list),0,8,1},{static_cast<__u32>(list),8,8,1}};
  bpf_prog_load_opts options={};options.sz=sizeof(options);options.log_level=2;
  options.log_size=logbuf.size();options.log_buf=logbuf.data();options.prog_btf_fd=btf__fd(types);
  options.func_info=info;options.func_info_cnt=2;options.func_info_rec_size=sizeof(info[0]);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.ebpfos_field_accesses=fields;options.ebpfos_field_access_cnt=2;
  memset(logbuf.data(),0,logbuf.size());
  int fd=bpf_prog_load(static_cast<bpf_prog_type>(BPF_PROG_TYPE_NETFILTER+1),"insertion","GPL",code.data(),code.size(),&options);
  printf("MATRIX case=%s admitted=%d errno=%d btf_fd=%d executed=%u\n",checked?"insertion-checked":"insertion",fd>=0,fd<0?errno:0,btf__fd(types),fd>=0?64:0);
  log(checked?"matrix-insertion-checked":"matrix-insertion");
  if(fd>=0)for(unsigned n=0;n<64;n++) {
    __u64 value=n,state[24]={};
    LIBBPF_OPTS(bpf_test_run_opts,opts,.ctx_in=&value,.ctx_out=state,
      .ctx_size_in=sizeof(value),.ctx_size_out=sizeof(state));
    int err=bpf_prog_test_run_opts(fd,&opts);
    printf("BPF_EFFECT case=insertion input=%u state=",n);
    for(unsigned i=0;i<24;i++)printf("%s%llu",i?",":"",(unsigned long long)state[i]);
    printf(" rc=%d\n",err);if(err)return 2;
  }
  if(fd>=0)close(fd);btf__free(types);return fd>=0?0:2;
}
static int subobject_views(const btf *kernel) {
  int list=btf__find_by_name_kind(kernel,"list_head",BTF_KIND_STRUCT);
  auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int voidptr=btf__add_ptr(types,0);
  int listptr=btf__add_ptr(types,btf__type_cnt(types)+1);
  int record=btf__add_struct(types,"list_head",16);
  btf__add_field(types,"next",listptr,0,0);btf__add_field(types,"prev",listptr,64,0);
  int entryproto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",voidptr);
  int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,entryproto);
  int viewproto=btf__add_func_proto(types,integer);btf__add_func_param(types,"node",listptr);
  int view=btf__add_func(types,"list_view",BTF_FUNC_GLOBAL,viewproto);
  btf__add_decl_tag(types,"arg:trusted",view,0);
  if(list<=0 || record!=static_cast<int>(btf__type_by_id(types,listptr)->type) || btf__load_into_kernel(types)<0)return 2;
  bpf_func_info info[]={{0,static_cast<__u32>(entry)},{3,static_cast<__u32>(view)}};
  for(auto *name:{"node-list-subobject","invalid-task-subobject","invalid-scalar-subobject"}) {
    bool scalar=std::string(name)=="invalid-scalar-subobject";
    bool task=std::string(name)=="invalid-task-subobject";
    std::vector<bpf_insn> code={scalar ? op(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,7) : op(BPF_LDX|BPF_DW|BPF_MEM,1,1,task?8:40,0),
      op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),op(BPF_JMP|BPF_EXIT,0,0,0,0),
      op(BPF_LDX|BPF_DW|BPF_MEM,2,1,0,0),op(BPF_STX|BPF_DW|BPF_MEM,2,1,8,0),
      op(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),op(BPF_JMP|BPF_EXIT,0,0,0,0)};
    bpf_ebpfos_field_access field={static_cast<__u32>(list),8,8,1};
    bpf_prog_load_opts options={};options.sz=sizeof(options);options.log_level=2;
    options.log_size=logbuf.size();options.log_buf=logbuf.data();options.prog_btf_fd=btf__fd(types);
    options.func_info=info;options.func_info_cnt=2;options.func_info_rec_size=sizeof(info[0]);
    options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.ebpfos_field_accesses=&field;options.ebpfos_field_access_cnt=1;
    memset(logbuf.data(),0,logbuf.size());
    int fd=bpf_prog_load(static_cast<bpf_prog_type>(BPF_PROG_TYPE_NETFILTER+1),"subobject","GPL",code.data(),code.size(),&options);
    printf("MATRIX case=%s admitted=%d errno=%d btf_fd=%d executed=0\n",name,fd>=0,fd<0?errno:0,btf__fd(types));
    log("matrix-"+std::string(name));if(fd>=0)close(fd);
    if(fd>=0 && (scalar || task))return 3;
  }
  btf__free(types);return 0;
}
static int member_offset(const btf *types,int id,const char *name) {
  auto *t=btf__type_by_id(types,id);
  for(unsigned i=0;i<btf_vlen(t);i++)
    if(!strcmp(btf__name_by_offset(types,btf_members(t)[i].name_off),name))
      return btf_member_bit_offset(t,i)/8;
  return -1;
}
static void lifetime_matrix(const btf *kernel,bool nullability_only=false) {
  int task=btf__find_by_name_kind(kernel,"task_struct",BTF_KIND_STRUCT);
  int parent=member_offset(kernel,task,"real_parent"),leader=member_offset(kernel,task,"group_leader");
  auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int pointer=btf__add_ptr(types,0),proto=btf__add_func_proto(types,integer);
  btf__add_func_param(types,"ctx",pointer);
  int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
  int writer=btf__add_func(types,"writer",BTF_FUNC_GLOBAL,proto);
  btf__add_decl_tag(types,"arg:ctx",writer,0);
  if(btf__load_into_kernel(types)<0)return;
  bpf_func_info info[]={{0,static_cast<__u32>(entry)},{2,static_cast<__u32>(writer)}};
  for(auto *name:{"live-rcu-publication","live-rcu-unscoped-field","walked-rcu-unscoped-field","expired-rcu","live-reference-publication","expired-reference",
                 "null-nonnullable-group-leader","null-nonnullable-real-parent",
                 "null-nonnullable-cgroups","null-nonnullable-cpus-ptr",
                 "immediate-null-nonnullable-group-leader"}) {
    bool null_case=std::string(name).find("null-nonnullable-")!=std::string::npos;
    if(nullability_only && !null_case)continue;
    std::string mode=name;bool reference=mode.find("reference")!=std::string::npos;
    int acquire=btf__find_by_name_kind(kernel,reference?"bpf_task_acquire":"bpf_rcu_read_lock",BTF_KIND_FUNC);
    int release=btf__find_by_name_kind(kernel,reference?"bpf_task_release":"bpf_rcu_read_unlock",BTF_KIND_FUNC);
    if(acquire<=0 || release<=0 || parent<0 || leader<0){printf("MATRIX case=%s prerequisite_missing=1\n",name);continue;}
    std::vector<bpf_insn> code={op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),op(BPF_JMP|BPF_EXIT,0,0,0,0),
      op(BPF_LDX|BPF_DW|BPF_MEM,6,1,8,0)};
    if(reference)code.push_back(op(BPF_ALU64|BPF_MOV|BPF_X,1,6,0,0));
    code.push_back(op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,acquire));
    unsigned branch=0;
    if(reference) {
      branch=code.size();code.push_back(op(BPF_JMP|BPF_JEQ|BPF_K,0,0,0,0));
      code.push_back(op(BPF_ALU64|BPF_MOV|BPF_X,7,0,0,0));
    }else code.push_back(op(BPF_LDX|BPF_DW|BPF_MEM,7,6,parent,0));
    if(mode.find("expired")!=std::string::npos) {
      if(reference)code.push_back(op(BPF_ALU64|BPF_MOV|BPF_X,1,7,0,0));
      code.push_back(op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,release));
    }
    code.push_back(op(BPF_STX|BPF_DW|BPF_MEM,6,7,leader,0));
    if(mode.find("expired")==std::string::npos) {
      if(reference)code.push_back(op(BPF_ALU64|BPF_MOV|BPF_X,1,7,0,0));
      code.push_back(op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,release));
    }
    if(reference)code[branch].off=code.size()-branch-1;
    int target=leader;
    if(mode=="null-nonnullable-real-parent")target=parent;
    if(mode=="null-nonnullable-cgroups")target=member_offset(kernel,task,"cgroups");
    if(mode=="null-nonnullable-cpus-ptr")target=member_offset(kernel,task,"cpus_ptr");
    if(target<0){printf("MATRIX case=%s prerequisite_missing=1\n",name);continue;}
    if(null_case)code={op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),op(BPF_JMP|BPF_EXIT,0,0,0,0),
      op(BPF_LDX|BPF_DW|BPF_MEM,6,1,8,0),op(BPF_ALU64|BPF_MOV|BPF_K,7,0,0,0),
      mode.find("immediate-")==0 ? op(BPF_ST|BPF_DW|BPF_MEM,6,0,target,0)
                                : op(BPF_STX|BPF_DW|BPF_MEM,6,7,target,0)};
    if(mode=="live-rcu-unscoped-field" || mode=="walked-rcu-unscoped-field") {
      target=member_offset(kernel,task,"last_wakee");
      if(target<0){printf("MATRIX case=%s prerequisite_missing=1\n",name);continue;}
      // Load-only negative: an explicit NULL test cannot extend an RCU
      // pointer's lifetime by putting it in an ordinary task pointer field.
      code={op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),op(BPF_JMP|BPF_EXIT,0,0,0,0),
        op(BPF_LDX|BPF_DW|BPF_MEM,6,1,8,0),
        op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,acquire),
        op(BPF_LDX|BPF_DW|BPF_MEM,7,6,parent,0),
        op(BPF_JMP|BPF_JEQ|BPF_K,7,0,1,0),
        op(BPF_STX|BPF_DW|BPF_MEM,6,7,target,0),
        op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,release)};
      if(mode=="walked-rcu-unscoped-field") {
        // The first walk yields an ordinary typed pointer. The next walk
        // must preserve the real_parent field's RCU contract even though
        // its parent no longer carries PTR_TRUSTED.
        code={op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),op(BPF_JMP|BPF_EXIT,0,0,0,0),
          op(BPF_LDX|BPF_DW|BPF_MEM,6,1,8,0),
          op(BPF_LDX|BPF_DW|BPF_MEM,8,6,target,0),
          op(BPF_JMP|BPF_JEQ|BPF_K,8,0,5,0),
          op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,acquire),
          op(BPF_LDX|BPF_DW|BPF_MEM,7,8,parent,0),
          op(BPF_JMP|BPF_JEQ|BPF_K,7,0,1,0),
          op(BPF_STX|BPF_DW|BPF_MEM,6,7,target,0),
          op(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,release)};
      }
    }
    code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0));code.push_back(op(BPF_JMP|BPF_EXIT,0,0,0,0));
    bpf_ebpfos_field_access f={static_cast<__u32>(task),static_cast<__u32>(target),8,1};
    bpf_prog_load_opts opts={};opts.sz=sizeof(opts);
    opts.log_level=2;opts.log_size=logbuf.size();opts.log_buf=logbuf.data();
    opts.prog_btf_fd=btf__fd(types);opts.func_info=info;opts.func_info_cnt=2;opts.func_info_rec_size=sizeof(info[0]);
    opts.prog_flags=BPF_F_EBPFOS_COMPONENT;opts.ebpfos_field_accesses=&f;opts.ebpfos_field_access_cnt=1;
    memset(logbuf.data(),0,logbuf.size());
    int fd=bpf_prog_load(static_cast<bpf_prog_type>(BPF_PROG_TYPE_NETFILTER+1),"lifetime","GPL",code.data(),code.size(),&opts);
    printf("MATRIX case=%s admitted=%d errno=%d btf_fd=%d executed=0\n",name,fd>=0,fd<0?errno:0,btf__fd(types));
    log("matrix-"+mode);if(fd>=0)close(fd);
    if(fd>=0 && (null_case || mode.find("expired")!=std::string::npos ||
                 mode=="live-reference-publication" || mode=="live-rcu-unscoped-field" ||
                 mode=="walked-rcu-unscoped-field"))std::exit(3);
  }
  btf__free(types);
}
int main(int argc,char **argv) {
  if(argc==2 && std::string(argv[1])=="nullability") {
    auto *kernel=btf__load_vmlinux_btf();if(libbpf_get_error(kernel))return 2;
    lifetime_matrix(kernel,true);btf__free(kernel);return 0;
  }
  if(argc==2 && std::string(argv[1])=="matrix") {
    auto *kernel=btf__load_vmlinux_btf();if(libbpf_get_error(kernel))return 2;
    matrix(kernel);lifetime_matrix(kernel);btf__free(kernel);return 0;
  }
  if(argc==2 && std::string(argv[1])=="views") {
    auto *kernel=btf__load_vmlinux_btf();if(libbpf_get_error(kernel))return 2;
    int rc=subobject_views(kernel);btf__free(kernel);return rc;
  }
  if(argc==2 && std::string(argv[1])=="insertion") {
    auto *kernel=btf__load_vmlinux_btf();if(libbpf_get_error(kernel))return 2;
    int rc=insertion(kernel);btf__free(kernel);return rc;
  }
  if(argc==2 && std::string(argv[1])=="insertion-checked") {
    auto *kernel=btf__load_vmlinux_btf();if(libbpf_get_error(kernel))return 2;
    int rc=insertion(kernel,true);btf__free(kernel);return rc;
  }
  if(argc==2 && std::string(argv[1])=="calibrate") {
    auto *kernel=btf__load_vmlinux_btf();if(libbpf_get_error(kernel))return 2;
    calibrate(kernel);btf__free(kernel);return 0;
  }
  if(argc!=4)return 2;
  return object(argv[1],argv[2],std::string(argv[3])=="run" || std::string(argv[3])=="effects",std::string(argv[3])=="effects");
}
