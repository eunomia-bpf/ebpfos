// SPDX-License-Identifier: GPL-2.0
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,short o=0,int v=0){bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=o;i.imm=v;return i;}
static int load(const char *name,std::vector<bpf_insn> ins,btf *types,int fn,int target,int pte,int authority,int inv){
 bool syscall=target==0;ins.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));ins.push_back(I(BPF_JMP|BPF_EXIT));
 static char log[1<<20];log[0]=0;bpf_attr a={};a.prog_type=syscall?BPF_PROG_TYPE_SYSCALL:BPF_PROG_TYPE_TRACING;
 a.prog_flags=syscall?BPF_F_SLEEPABLE:BPF_F_EBPFOS_COMPONENT;
 if(!syscall){a.expected_attach_type=BPF_TRACE_FENTRY;a.attach_btf_id=target;}
 bpf_func_info info={0,static_cast<__u32>(fn)};a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);
 bpf_ebpfos_field_access f={static_cast<__u32>(pte),authority==2?8u:0u,8,0};
 if(authority){a.ebpfos_field_accesses=(unsigned long)&f;a.ebpfos_field_access_cnt=1;}
 a.insns=(unsigned long)ins.data();a.insn_cnt=ins.size();a.license=(unsigned long)"GPL";a.log_buf=(unsigned long)log;a.log_size=sizeof(log);a.log_level=2;
 int fd=::syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;std::ofstream(std::string("/")+name+".log")<<log;
 printf("PX3_PTE_TYPE case=%s admitted=%d errno=%d insns=%zu authority=%d invlpg_id=%d executed=0\n",name,fd>=0,error,ins.size(),authority,inv);if(fd>=0)close(fd);return fd>=0;
}
int main(){
 btf*b=btf__load_vmlinux_btf();if(!b||libbpf_get_error(b))return 2;
 int target=btf__find_by_name_kind(b,"ptep_clear_flush",BTF_KIND_FUNC);if(target<1)return 2;
 auto*func=btf__type_by_id(b,target);auto*proto=btf__type_by_id(b,func->type);auto*args=btf_params(proto);
 int pointer=btf__resolve_type(b,args[2].type);auto*pt=btf__type_by_id(b,pointer);int pte=btf__resolve_type(b,pt->type);
 auto*structure=btf__type_by_id(b,pte);if(!btf_is_struct(structure)||structure->size!=8)return 2;
 int inv=btf__find_by_name_kind(b,"bpf_ebpfos_x86_invlpg",BTF_KIND_FUNC);
 auto*types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),ctx=btf__add_ptr(types,0),fp=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",ctx);int fn=btf__add_func(types,"control",BTF_FUNC_GLOBAL,fp);if(btf__load_into_kernel(types)<0)return 2;
 printf("PX3_PTE_BTF target_id=%d pte_id=%d pte_size=%u field_offset=0 scalar_field=1 invlpg_id=%d\n",target,pte,structure->size,inv);
 auto root=std::vector<bpf_insn>{I(BPF_ALU64|BPF_MOV|BPF_X,6,1),I(BPF_LDX|BPF_DW|BPF_MEM,2,1,16)};
 auto preserve=root;preserve.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,3,2));preserve.push_back(I(BPF_STX|BPF_DW|BPF_MEM,2,3));
 int admits=load("preserve_pte",preserve,types,fn,target,pte,1,inv);
 auto clear=root;clear.push_back(I(BPF_ST|BPF_DW|BPF_MEM,2));admits+=load("clear_pte",clear,types,fn,target,pte,1,inv);
 auto forged=root;forged.push_back(I(BPF_ST|BPF_DW|BPF_MEM,2,0,0,7));admits+=load("unproved_pfn_zero",forged,types,fn,target,pte,1,inv);
 admits+=load("missing_authority",preserve,types,fn,target,pte,0,inv);
 auto outside=root;outside.push_back(I(BPF_ST|BPF_DW|BPF_MEM,2,0,8,0));admits+=load("outside_pte",outside,types,fn,target,pte,2,inv);
 if(inv>0){auto flush=preserve;flush.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,1,6,8));flush.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,inv));admits+=load("fentry_flush",flush,types,fn,target,pte,1,inv);
  admits+=load("syscall_scalar_flush",{I(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,0x140000),I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,inv)},types,fn,0,pte,0,inv);}
 printf("PX3_PTE_TYPING_DONE cases=%d admitted=%d executed=0\n",inv>0?7:5,admits);btf__free(types);btf__free(b);return 0;
}
