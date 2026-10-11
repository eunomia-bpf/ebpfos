// SPDX-License-Identifier: GPL-2.0-only
// Load-only RCU/reference publication and read-only borrowing controls. No program in this file is executed.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cstdio>
#include <cerrno>
#include <cstring>
#include <fstream>
#include <vector>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,int off=0,int imm=0) {
  bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=off;i.imm=imm;return i;
}
int main() {
  auto *native=btf__load_vmlinux_btf();if(libbpf_get_error(native))return 2;
  int task=btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT),offset=-1,destination=-1,priority=-1;
  int lock=btf__find_by_name_kind(native,"bpf_rcu_read_lock",BTF_KIND_FUNC);
  int unlock=btf__find_by_name_kind(native,"bpf_rcu_read_unlock",BTF_KIND_FUNC);
  int acquire=btf__find_by_name_kind(native,"bpf_task_acquire",BTF_KIND_FUNC);
  int release=btf__find_by_name_kind(native,"bpf_task_release",BTF_KIND_FUNC);
  auto *record=btf__type_by_id(native,task);if(!record||lock<1||unlock<1)return 3;
  for(unsigned n=0;n<btf_vlen(record);++n) {
    const char *name=btf__name_by_offset(native,btf_members(record)[n].name_off);
    if(!strcmp(name,"group_leader"))offset=btf_member_bit_offset(record,n)/8;
    if(!strcmp(name,"last_wakee"))destination=btf_member_bit_offset(record,n)/8;
    if(!strcmp(name,"prio"))priority=btf_member_bit_offset(record,n)/8;
  }
  if(offset<0||destination<0||priority<0)return 3;
  for(bool reference:{false,true})for(unsigned mode:{0u,1u,2u}) {
    bool global=mode!=0,readonly=mode==2;
    if(reference&&(acquire<1||release<1))return 5;
    auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
    int object=btf__add_struct(types,"task_struct",record->size),pointer=btf__add_ptr(types,object),voidptr=btf__add_ptr(types,0);
    int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",voidptr);
    int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
    proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"dst",pointer);btf__add_func_param(types,"value",pointer);
    int writer=btf__add_func(types,"writer",BTF_FUNC_GLOBAL,proto);
    btf__add_decl_tag(types,"arg:trusted",writer,0);btf__add_decl_tag(types,readonly?"arg:untrusted":"arg:trusted",writer,1);
    if(btf__load_into_kernel(types)<0)return 4;
    std::vector<bpf_insn> code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),I(BPF_ALU64|BPF_MOV|BPF_X,6,0),
      I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,lock)};
    if(reference){code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,1,6));code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,acquire));code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,7,0));code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,2,7));}
    else code.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,2,6,offset));
    unsigned condition=code.size();code.push_back(I(BPF_JMP|BPF_JEQ|BPF_K,2));
    unsigned call=0;
    if(global){code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,1,6));call=code.size();code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));}
    else code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,6,2,destination));
    if(reference){code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,1,7));code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,release));}
    unsigned end=code.size();code[condition].off=end-condition-1;
    code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,unlock));code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
    unsigned start=code.size();
    if(global){code[call].imm=start-call-1;if(readonly)code.push_back(I(BPF_LDX|BPF_W|BPF_MEM,0,2,priority));
      else {code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,1,2,destination));code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));}code.push_back(I(BPF_JMP|BPF_EXIT));}
    bpf_func_info info[]={{0,(unsigned)entry},{start,(unsigned)writer}};
    bpf_ebpfos_field_access field={(unsigned)task,(unsigned)destination,8,global?1u:0u};
    std::vector<char> log(4<<20);bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
    a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
    a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)info;a.func_info_cnt=global?2:1;a.func_info_rec_size=sizeof(info[0]);
    a.ebpfos_field_accesses=readonly?0:(unsigned long)&field;a.ebpfos_field_access_cnt=readonly?0:1;
    a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
    int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));int error=fd<0?errno:0;
    const char *name=reference?(readonly?"reference-untrusted-read":global?"reference-global-publication":"reference-direct-publication"):(readonly?"rcu-untrusted-read":global?"rcu-global-publication":"rcu-direct-publication");
    std::ofstream(std::string(name)+".verifier")<<log.data();printf("ARGUMENT case=%s admitted=%d errno=%d executed=0\n",name,fd>=0,error);
    if(fd>=0)close(fd);btf__free(types);
  }
  btf__free(native);return 0;
}
