// SPDX-License-Identifier: GPL-2.0-only
// Load-only qualified global pointer stores. Never changes current_task.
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
int main() {
  auto *native=btf__load_vmlinux_btf();if(libbpf_get_error(native))return 2;
  int layout=btf__find_by_name_kind(native,"__percpu_layout",BTF_KIND_STRUCT);
  int area=btf__find_by_name_kind(native,"__percpu_area",BTF_KIND_VAR);
  int task=btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT);
  if(layout<1||area<1||task<1)return 3;
  auto *record=btf__type_by_id(native,layout);unsigned offset=~0u;
  for(unsigned n=0;n<btf_vlen(record);++n)
    if(!strcmp(btf__name_by_offset(native,btf_members(record)[n].name_off),"current_task"))
      offset=btf_member_bit_offset(record,n)/8;
  if(offset==~0u)return 3;
  unsigned failures=0;
  for(auto *name:{"valid_value","scalar_7","null_value","wrong_pointee","missing_field","other_global_field"}) {
    bool scalar=!strcmp(name,"scalar_7")||!strcmp(name,"null_value");
    bool wrong=!strcmp(name,"wrong_pointee"),other=!strcmp(name,"other_global_field");
    auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
    int local=btf__add_struct(types,"__percpu_layout",record->size),ordinary=btf__add_ptr(types,local);
    int templateptr=btf__add_ptr(types,btf__add_type_tag(types,"percpu",local));
    int value=integer;
    if(!scalar)value=wrong?ordinary:btf__add_ptr(types,btf__add_struct(types,"task_struct",btf__type_by_id(native,task)->size));
    int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",btf__add_ptr(types,0));
    int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
    proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"template",templateptr);btf__add_func_param(types,"value",value);
    int writer=btf__add_func(types,"writer",BTF_FUNC_GLOBAL,proto);
    btf__add_decl_tag(types,"arg:trusted",writer,0);if(!scalar)btf__add_decl_tag(types,"arg:trusted",writer,1);
    int otherfn=0;
    if(other){proto=btf__add_func_proto(types,integer);otherfn=btf__add_func(types,"other",BTF_FUNC_GLOBAL,proto);}
    if(btf__load_into_kernel(types)<0)return 4;
    std::vector<bpf_insn> code;
    if(scalar)code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,6,0,0,!strcmp(name,"scalar_7")?7:0));
    else if(wrong){code.push_back(I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,area));code.push_back(I(0));code.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,6,0));}
    else {code.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf));code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,6,0));}
    code.push_back(I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,area));code.push_back(I(0));
    code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,2,6));unsigned call=code.size();code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));
    unsigned othercall=0;if(other){othercall=code.size();code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));}
    code.push_back(I(BPF_JMP|BPF_EXIT));unsigned start=code.size();code[call].imm=start-call-1;
    // Preserve the literal in the independently verified body: an ANYTHING
    // formal otherwise becomes an unknown scalar and never tests NULL policy.
    code.push_back(scalar?I(BPF_ALU64|BPF_MOV|BPF_K,6,0,0,!strcmp(name,"scalar_7")?7:0):I(BPF_ALU64|BPF_MOV|BPF_X,6,2));
    code.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));
    code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,offset));code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,0,6));
    code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
    unsigned otherstart=code.size();
    if(other){code[othercall].imm=otherstart-othercall-1;code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));}
    bpf_func_info info[]={{0,(unsigned)entry},{start,(unsigned)writer},{otherstart,(unsigned)otherfn}};
    bpf_ebpfos_field_access field={(unsigned)layout,offset,8,other?2u:1u};bool missing=!strcmp(name,"missing_field");
    std::vector<char> log(4<<20);bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
    a.insns=(uintptr_t)code.data();a.insn_cnt=code.size();a.license=(uintptr_t)"GPL";
    a.prog_btf_fd=btf__fd(types);a.func_info=(uintptr_t)info;a.func_info_cnt=other?3:2;a.func_info_rec_size=sizeof(info[0]);
    a.ebpfos_field_accesses=missing?0:(uintptr_t)&field;a.ebpfos_field_access_cnt=missing?0:1;
    a.log_buf=(uintptr_t)log.data();a.log_size=log.size();a.log_level=2;
    int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));int error=fd<0?errno:0;
    std::ofstream(std::string(name)+".verifier")<<log.data();printf("ARGUMENT case=%s admitted=%d errno=%d executed=0\n",name,fd>=0,error);
    failures+=(fd>=0)!=!strcmp(name,"valid_value");if(fd>=0)close(fd);btf__free(types);
  }
  btf__free(native);return failures?1:0;
}
