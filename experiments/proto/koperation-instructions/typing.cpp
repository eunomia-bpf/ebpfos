// SPDX-License-Identifier: GPL-2.0
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cstdio>
#include <cerrno>
#include <vector>
#include <fstream>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,short o=0,int v=0) {bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=o;i.imm=v;return i;}
static bpf_insn mov(unsigned d,unsigned s) {return I(BPF_ALU64|BPF_MOV|BPF_X,d,s);}
static bpf_insn imm(unsigned d,int v) {return I(BPF_ALU64|BPF_MOV|BPF_K,d,0,0,v);}
static bpf_insn call(int id) {return I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,id);}
static bpf_insn add(unsigned d,int v) {return I(BPF_ALU64|BPF_ADD|BPF_K,d,0,0,v);}
static int load(const char *name,std::vector<bpf_insn> code,bool expect) {
 code.push_back(imm(0,0));code.push_back(I(BPF_JMP|BPF_EXIT));
 static char log[1<<20];log[0]=0;bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE;
 a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
 a.log_buf=(unsigned long)log;a.log_size=sizeof(log);a.log_level=2;
 int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));int err=fd<0?errno:0;
 std::ofstream(std::string("/")+name+".log")<<log;
 printf("PX3_TYPE case=%s admitted=%d errno=%d expected=%d\n",name,fd>=0,err,expect);if(fd>=0)close(fd);
 return (fd>=0)!=expect;
}
int main() {
 btf *types=btf__load_vmlinux_btf();if(libbpf_get_error(types))return 2;
 int save=btf__find_by_name_kind(types,"bpf_local_irq_save",BTF_KIND_FUNC);
 int restore=btf__find_by_name_kind(types,"bpf_local_irq_restore",BTF_KIND_FUNC);
 int msr=btf__find_by_name_kind(types,"bpf_ebpfos_x86_rdmsr",BTF_KIND_FUNC);
 int delta=btf__find_by_name_kind(types,"this_cpu_off",BTF_KIND_VAR);
 printf("PX3_IDS save=%d restore=%d msr=%d this_cpu_off=%d\n",save,restore,msr,delta);
 if(save<1||restore<1||msr<1||delta<1)return 2;
 std::vector<bpf_insn> prefix={mov(1,10),add(1,-8),call(save)};
 auto pair=prefix;pair.push_back(mov(1,10));pair.push_back(add(1,-8));pair.push_back(call(restore));
 int errors=load("irq_pair",pair,true)+load("irq_unmatched",prefix,false);
 auto forged=std::vector<bpf_insn>{I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,0),mov(1,10),add(1,-8),call(restore)};
 errors+=load("irq_forged",forged,false);
 auto rd=std::vector<bpf_insn>{I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,0),imm(1,0xc0000101),mov(2,10),add(2,-8),call(msr)};
 errors+=load("msr_scalar",rd,true);rd.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,0,0));errors+=load("msr_dereference",rd,false);
 auto cpu=std::vector<bpf_insn>{I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,delta),I(0),I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr),I(BPF_LDX|BPF_DW|BPF_MEM,0,0)};
 errors+=load("percpu_delta_scalar",cpu,true);cpu.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,0,0));errors+=load("percpu_delta_dereference",cpu,false);
 printf("PX3_TYPING_DONE errors=%d executed=0\n",errors);return errors!=0;
}
