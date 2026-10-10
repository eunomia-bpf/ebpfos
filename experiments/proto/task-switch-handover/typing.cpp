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
static bpf_insn mov(unsigned d,unsigned s){return I(BPF_ALU64|BPF_MOV|BPF_X,d,s);}
static int member(btf *b,const char *name,const char *field){
 int id=btf__find_by_name_kind(b,name,BTF_KIND_STRUCT);if(id<1)return -1;
 const btf_type *t=btf__type_by_id(b,id);const btf_member *m=btf_members(t);
 for(unsigned k=0;k<btf_vlen(t);k++)if(!strcmp(btf__name_by_offset(b,m[k].name_off),field))return btf_member_bit_offset(t,k)/8;
 return -1;
}
static int load(const char *name,std::vector<bpf_insn> ins,bool expected){
 ins.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0));ins.push_back(I(BPF_JMP|BPF_EXIT));
 static char log[1<<20];log[0]=0;bpf_attr a={};a.prog_type=BPF_PROG_TYPE_RAW_TRACEPOINT;
 a.insns=(unsigned long)ins.data();a.insn_cnt=ins.size();a.license=(unsigned long)"GPL";
 a.log_buf=(unsigned long)log;a.log_size=sizeof(log);a.log_level=2;
 int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;
 std::ofstream(std::string("/")+name+".log")<<log;
 unsigned jited=0;
 if(fd>=0){bpf_prog_info info={};bpf_attr q={};q.info.bpf_fd=fd;q.info.info_len=sizeof(info);q.info.info=(unsigned long)&info;
  if(syscall(__NR_bpf,BPF_OBJ_GET_INFO_BY_FD,&q,sizeof(q)))return 1;jited=info.jited_prog_len;close(fd);}
 printf("PX3_SWITCH_TYPE case=%s admitted=%d errno=%d expected=%d insns=%zu jited_bytes=%u\n",name,fd>=0,error,expected,ins.size(),jited);
 return (fd>=0)!=expected;
}
int main(){
 btf *b=btf__load_vmlinux_btf();if(!b||libbpf_get_error(b))return 2;
 int a=member(b,"task_struct","thread"),c=member(b,"thread_struct","sp");
 printf("PX3_SWITCH_BTF task_thread=%d thread_sp=%d total_offset=%d\n",a,c,a+c);
 if(a<0||c<0||a+c>32767)return 2;
 auto local=std::vector<bpf_insn>{mov(6,10),I(BPF_ALU64|BPF_ADD|BPF_K,6,0,0,-8),I(BPF_ST|BPF_DW|BPF_MEM,6,0,0,42),I(BPF_LDX|BPF_DW|BPF_MEM,0,6)};
 int e=load("local_frame",local,true);
 e+=load("assign_frame_pointer",{mov(1,10),mov(10,1)},false);
 auto saved=std::vector<bpf_insn>{I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),I(BPF_LDX|BPF_DW|BPF_MEM,0,0,a+c)};
 e+=load("saved_sp_scalar",saved,true);saved.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,0,0));e+=load("saved_sp_dereference",saved,false);
 printf("PX3_SWITCH_TYPING_DONE cases=4 failures=%d executed=0\n",e);btf__free(b);return e!=0;
}
