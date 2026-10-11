// SPDX-License-Identifier: GPL-2.0-only
// Load-only global-contract controls; no rejected or counterexample program runs.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <cerrno>
#include <fstream>
#include <string>
#include <vector>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,int off=0,int imm=0) {
  bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=off;i.imm=imm;return i;
}
int main(int argc,char **argv) {
  bool strict=argc>1&&!strcmp(argv[1],"fixed");
  auto *native=btf__load_vmlinux_btf();if(libbpf_get_error(native))return 2;
  int task=btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT);
  auto *record=btf__type_by_id(native,task);if(!record)return 3;
  int priority=-1;
  for(unsigned n=0;n<btf_vlen(record);++n)
    if(!strcmp(btf__name_by_offset(native,btf_members(record)[n].name_off),"prio"))
      priority=btf_member_bit_offset(record,n)/8;
  if(priority<0)return 3;
  unsigned failures=0;
  for(auto *shape:{"struct","int","void"})
    for(auto *trust:{"trusted","untrusted"}) {
      if(strcmp(shape,"struct")&&!strcmp(trust,"trusted"))continue;
      for(auto *space:{"ordinary","user","percpu","rcu"})
        for(auto *operation:{"unused","read"}) {
          auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
          int object=!strcmp(shape,"struct")?btf__add_struct(types,"task_struct",record->size):!strcmp(shape,"int")?integer:0;
          if(strcmp(space,"ordinary"))object=btf__add_type_tag(types,space,object);
          int pointer=btf__add_ptr(types,object),voidptr=btf__add_ptr(types,0);
          int entryProto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",voidptr);
          int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,entryProto);
          int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"object",pointer);
          int target=btf__add_func(types,"target",BTF_FUNC_GLOBAL,proto);
          btf__add_decl_tag(types,(std::string("arg:")+trust).c_str(),target,0);
          if(btf__load_into_kernel(types)<0)return 4;
          std::vector<bpf_insn> code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),
            I(BPF_ALU64|BPF_MOV|BPF_X,1,0),I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),I(BPF_JMP|BPF_EXIT)};
          code.push_back(!strcmp(operation,"read")?I(BPF_LDX|BPF_W|BPF_MEM,0,1,!strcmp(shape,"struct")?priority:0):I(BPF_ALU64|BPF_MOV|BPF_K,0));
          code.push_back(I(BPF_JMP|BPF_EXIT));
          bpf_func_info info[]={{0,(unsigned)entry},{4,(unsigned)target}};
          std::vector<char> log(4<<20);bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;
          a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
          a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
          a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)info;a.func_info_cnt=2;a.func_info_rec_size=sizeof(info[0]);
          a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
          int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));int error=fd<0?errno:0;
          std::string name=std::string(shape)+"-"+trust+"-"+space+"-"+operation;
          std::ofstream(name+".verifier")<<log.data();
          printf("ARGUMENT case=%s admitted=%d errno=%d executed=0\n",name.c_str(),fd>=0,error);
          if(strict)failures+=(fd>=0)!=!strcmp(space,"ordinary");
          if(fd>=0)close(fd);btf__free(types);
        }
    }
  // An actual template pointer has MEM_PERCPU. Passing it to a qualified
  // untrusted global is valid; using it directly as ordinary memory is not.
  int area=btf__find_by_name_kind(native,"__percpu_area",BTF_KIND_VAR);
  int layout=btf__find_by_name_kind(native,"__percpu_layout",BTF_KIND_STRUCT);
  if(area<1||layout<1)return 5;
  for(auto *operation:{"unused","read"}) {
    auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
    int local=btf__add_struct(types,"__percpu_layout",btf__type_by_id(native,layout)->size);
    int pointer=btf__add_ptr(types,btf__add_type_tag(types,"percpu",local));
    int voidptr=btf__add_ptr(types,0),entryProto=btf__add_func_proto(types,integer);
    btf__add_func_param(types,"ctx",voidptr);int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,entryProto);
    int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"object",pointer);
    int target=btf__add_func(types,"target",BTF_FUNC_GLOBAL,proto);
    btf__add_decl_tag(types,"arg:untrusted",target,0);if(btf__load_into_kernel(types)<0)return 4;
    std::vector<bpf_insn> code={I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,area),I(0),
      I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),I(BPF_JMP|BPF_EXIT)};
    code.push_back(!strcmp(operation,"read")?I(BPF_LDX|BPF_W|BPF_MEM,0,1):I(BPF_ALU64|BPF_MOV|BPF_K,0));
    code.push_back(I(BPF_JMP|BPF_EXIT));
    bpf_func_info info[]={{0,(unsigned)entry},{4,(unsigned)target}};
    std::vector<char> log(4<<20);bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;
    a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
    a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
    a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)info;a.func_info_cnt=2;a.func_info_rec_size=sizeof(info[0]);
    a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
    int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));int error=fd<0?errno:0;
    std::string name=std::string("matching-percpu-")+operation;std::ofstream(name+".verifier")<<log.data();
    printf("ARGUMENT case=%s admitted=%d errno=%d executed=0\n",name.c_str(),fd>=0,error);
    if(strict)failures+=(fd>=0)!=!strcmp(operation,"unused");
    if(fd>=0)close(fd);btf__free(types);
  }
  btf__free(native);return failures?1:0;
}
