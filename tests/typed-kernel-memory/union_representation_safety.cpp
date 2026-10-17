// SPDX-License-Identifier: GPL-2.0-only
// Load-only real-field controls. No stores in this file are executed.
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
 bpf_insn x={};x.code=c;x.dst_reg=d;x.src_reg=s;x.off=off;x.imm=imm;return x;
}
static int member(const btf *b,unsigned id,const char *name) {
 auto *t=btf__type_by_id(b,id);
 for(unsigned i=0;t&&i<btf_vlen(t);++i)
  if(!strcmp(btf__name_by_offset(b,btf_members(t)[i].name_off),name))return btf_member_bit_offset(t,i)/8;
 return -1;
}
int main() {
 auto *native=btf__load_vmlinux_btf();if(libbpf_get_error(native))return 2;
 int cred=btf__find_by_name_kind(native,"cred",BTF_KIND_STRUCT);
 int task=btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT);
 int variable=btf__find_by_name_kind(native,"init_cred",BTF_KIND_VAR);
 int area=btf__find_by_name_kind(native,"__percpu_area",BTF_KIND_VAR);
 if(cred<1||task<1||variable<1||area<1)return 3;
 // Locate the actual anonymous union, never a fixed layout or copied object.
 int overlay=-1;auto *t=btf__type_by_id(native,cred);
 for(unsigned i=0;i<btf_vlen(t);++i) {
  int id=btf__resolve_type(native,btf_members(t)[i].type);auto *u=btf__type_by_id(native,id);
  if(u&&btf_is_union(u)&&member(native,id,"non_rcu")==0&&member(native,id,"rcu")==0)
   overlay=btf_member_bit_offset(t,i)/8;
 }
 int wakee=member(native,task,"last_wakee"),credential=member(native,task,"cred");
 if(overlay<0||wakee<0||credential<0)return 4;
 unsigned failures=0;
 for(auto name:{"scalar-union","missing-authority","union-read-is-not-pointer",
                "pointer-scalar","pointer-partial","wrong-pointee","wrong-space"}) {
  bool unionCase=!strcmp(name,"scalar-union")||!strcmp(name,"missing-authority")||!strcmp(name,"union-read-is-not-pointer");
  auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),ptr=btf__add_ptr(types,0);
  int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",ptr);
  int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);if(btf__load_into_kernel(types)<0)return 5;
  std::vector<bpf_insn> code;
  unsigned root=unionCase?cred:task,offset=unionCase?overlay:!strcmp(name,"wrong-pointee")?credential:wakee;
  unsigned width=unionCase||!strcmp(name,"pointer-partial")?4:8;
  if(unionCase)code={I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,variable),I(0)};
  else code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),I(BPF_ALU64|BPF_MOV|BPF_X,1,0)};
  if(!strcmp(name,"wrong-pointee"))code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,1,1,offset));
  else if(!strcmp(name,"wrong-space")) {
   code.push_back(I(BPF_LD|BPF_DW|BPF_IMM,2,BPF_PSEUDO_BTF_ID,0,area));code.push_back(I(0));
   code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,1,2,offset));
  } else code.push_back(I(BPF_ST|(width==4?BPF_W:BPF_DW)|BPF_MEM,1,0,offset,unionCase?0:7));
  if(!strcmp(name,"union-read-is-not-pointer")) {
   code.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,2,1,overlay));
   code.push_back(I(BPF_LDX|BPF_W|BPF_MEM,0,2));
  }
  code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
  bpf_func_info info={0,(unsigned)entry};bpf_ebpfos_field_access field={root,offset,width,0};
  std::vector<char> log(4<<20);bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;
  a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
  a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);
  if(strcmp(name,"missing-authority")){a.ebpfos_field_accesses=(unsigned long)&field;a.ebpfos_field_access_cnt=1;}
  a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
  int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;
  bool expected=!strcmp(name,"scalar-union");failures+=(fd>=0)!=expected;
  std::ofstream(std::string(name)+".verifier")<<log.data();
  printf("UNION case=%s admitted=%d expected=%d errno=%d executed=0\n",name,fd>=0,expected,error);
  if(fd>=0)close(fd);btf__free(types);
 }
 btf__free(native);return failures?1:0;
}
