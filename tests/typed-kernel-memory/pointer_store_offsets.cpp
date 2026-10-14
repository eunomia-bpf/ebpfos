// SPDX-License-Identifier: GPL-2.0-only
// Load-only pointer-store displacement controls. Never execute these stores.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,int off=0,int imm=0) {
 bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=off;i.imm=imm;return i;
}
int main() {
 btf *native=btf__load_vmlinux_btf();if(!native || libbpf_get_error(native))return 2;
 int task=btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT),destination=-1;
 auto *record=btf__type_by_id(native,task);if(!record)return 3;
 for(unsigned i=0;i<btf_vlen(record);++i)
  if(!strcmp(btf__name_by_offset(native,btf_members(record)[i].name_off),"last_wakee"))destination=btf_member_bit_offset(record,i)/8;
 if(destination<0)return 4;
 for(int offset:{0,4}) {
  auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),pointer=btf__add_ptr(types,0);
  int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",pointer);
  int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);if(btf__load_into_kernel(types)<0)return 5;
  std::vector<bpf_insn> code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),
   I(BPF_ALU64|BPF_MOV|BPF_X,1,0),I(BPF_ALU64|BPF_MOV|BPF_X,2,0),
   I(BPF_ALU64|BPF_ADD|BPF_K,2,0,0,offset),I(BPF_STX|BPF_DW|BPF_MEM,1,2,destination),
   I(BPF_ALU64|BPF_MOV|BPF_K,0),I(BPF_JMP|BPF_EXIT)};
  bpf_func_info info={0,(unsigned)entry};bpf_ebpfos_field_access field={(unsigned)task,(unsigned)destination,8,0};
  std::vector<char> log(4<<20);bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
  a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
  a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);
  a.ebpfos_field_accesses=(unsigned long)&field;a.ebpfos_field_access_cnt=1;
  a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
  int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));int error=fd<0?errno:0;
  std::ofstream(std::string("offset-")+std::to_string(offset)+".verifier")<<log.data();
  printf("OFFSET offset=%d admitted=%d errno=%d executed=0\n",offset,fd>=0,error);
  if(fd>=0)close(fd);btf__free(types);
 }
 btf__free(native);return 0;
}
