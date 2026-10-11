// SPDX-License-Identifier: GPL-2.0-only
// Load-only original-symbol controls under the landed typed-store rule.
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
static unsigned strip(btf*b,unsigned id){int n=btf__resolve_type(b,id);return n>0?n:0;}
static int load(const char*name,std::vector<bpf_insn>code,btf*types,int fn,unsigned type,unsigned off,bool authority){
 static char log[4<<20];log[0]=0;
 code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
 bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
 bpf_func_info info={0,static_cast<unsigned>(fn)};
 a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);
 bpf_ebpfos_field_access field={type,off,4,0};
 if(authority){a.ebpfos_field_accesses=(unsigned long)&field;a.ebpfos_field_access_cnt=1;}
 a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
 a.log_buf=(unsigned long)log;a.log_size=sizeof(log);a.log_level=2;
 int fd=::syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;
 std::ofstream(std::string("/output/")+name+".verifier")<<log;
 printf("PX_GS_TYPE case=%s admitted=%d errno=%d insns=%zu authority=%d executed=0\n",name,fd>=0,error,code.size(),authority);
 if(fd>=0)close(fd);return fd>=0;
}
int main(int argc,char**argv){
 btf*b=btf__load_vmlinux_btf();if(!b||libbpf_get_error(b))return 2;
 int var=btf__find_by_name_kind(b,"rcu_data",BTF_KIND_VAR),slot=btf__find_by_name_kind(b,"this_cpu_off",BTF_KIND_VAR);
 if(var<1||slot<1)return 3;
 unsigned type=strip(b,btf__type_by_id(b,var)->type);const auto*record=btf__type_by_id(b,type);
 int off=-1;for(unsigned j=0;j<btf_vlen(record);++j)if(!strcmp(btf__name_by_offset(b,btf_members(record)[j].name_off),"cpu"))off=btf_member_bit_offset(record,j)/8;
 if(!btf_is_struct(record)||off<0)return 4;
 auto*types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),ptr=btf__add_ptr(types,0),proto=btf__add_func_proto(types,integer);
 btf__add_func_param(types,"ctx",ptr);int fn=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
 if(btf__load_into_kernel(types)<0)return 5;
 printf("PX_GS_BTF var=%d type=%u size=%u cpu_offset=%d slot=%d slot_size=%lld\n",var,type,record->size,off,slot,(long long)btf__resolve_size(b,btf__type_by_id(b,slot)->type));
 if(argc>1){
  std::vector<bpf_insn> outside={I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,var),I(0),I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr),I(BPF_ST|BPF_W|BPF_MEM,0,0,static_cast<short>(record->size),0)};
  load("outside_authority_row",outside,types,fn,type,record->size,true);
  printf("PX_GS_TYPING_DONE cases=1 executed=0\n");btf__free(types);btf__free(b);return 0;
 }
 auto templ=std::vector<bpf_insn>{I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,var),I(0)};
 auto selected=templ;selected.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));
 auto read=selected;read.push_back(I(BPF_LDX|BPF_W|BPF_MEM,2,0,off));load("selected_read",read,types,fn,type,off,false);
 auto write=selected;write.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,off,0));load("selected_write",write,types,fn,type,off,true);
 load("selected_write_no_authority",write,types,fn,type,off,false);
 auto direct=templ;direct.push_back(I(BPF_LDX|BPF_W|BPF_MEM,2,1,off));load("template_direct_read",direct,types,fn,type,off,false);
 // Exact Linux address arithmetic: read the delta, then add the template.
 auto delta=std::vector<bpf_insn>{I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,slot),I(0),I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr),I(BPF_LDX|BPF_DW|BPF_MEM,7,0)};
 auto composed=delta;composed.insert(composed.end(),templ.begin(),templ.end());composed.push_back(I(BPF_ALU64|BPF_ADD|BPF_X,1,7));composed.push_back(I(BPF_LDX|BPF_W|BPF_MEM,2,1,off));load("template_plus_delta",composed,types,fn,type,off,false);
 auto doubled=delta;doubled.insert(doubled.end(),selected.begin(),selected.end());doubled.push_back(I(BPF_ALU64|BPF_ADD|BPF_X,0,7));doubled.push_back(I(BPF_LDX|BPF_W|BPF_MEM,2,0,off));load("selected_plus_delta",doubled,types,fn,type,off,false);
 auto outside=selected;outside.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,static_cast<short>(record->size),0));load("selected_outside_record",outside,types,fn,type,off,true);
 printf("PX_GS_TYPING_DONE cases=7 executed=0\n");btf__free(types);btf__free(b);return 0;
}
