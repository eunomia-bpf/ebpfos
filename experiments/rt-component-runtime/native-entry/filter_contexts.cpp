// SPDX-License-Identifier: GPL-2.0-only
// Load-only controls: ID scoping must preserve the existing store contexts.
#include <bpf/bpf.h>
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
static bpf_insn insn(unsigned code,unsigned dst=0,unsigned src=0,int value=0){bpf_insn i={};i.code=code;i.dst_reg=dst;i.src_reg=src;i.imm=value;return i;}
int main(){
 auto *image=btf__load_vmlinux_btf();if(libbpf_get_error(image))return 2;
 bool area=btf__find_by_name_kind(image,"__percpu_area",BTF_KIND_VAR)>0;
 auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),pointer=btf__add_ptr(types,0),proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",pointer);int fn=btf__add_func(types,"filter_context",BTF_FUNC_GLOBAL,proto);if(fn<0||btf__load_into_kernel(types))return 2;
 printf("family,context,descriptor,result,errno,registration_refused,executed\n");unsigned failures=0;
 for(const char *family:{"store8","regstore8","add8"}){
  std::string symbol=std::string("bpf_ebpfos_kop_")+(area?"percpu_area_":"percpu_")+family;int id=btf__find_by_name_kind(image,symbol.c_str(),BTF_KIND_FUNC);if(id<1)return 3;
  for(unsigned mode=0;mode<4;++mode){
   const char *label=mode==0?"syscall":mode==1?"marked_raw":mode==2?"unmarked_raw":"ordinary_observer";
   std::vector<bpf_insn> code={insn(BPF_ALU64|BPF_MOV|BPF_K,2,0,1),insn(BPF_ALU64|BPF_MOV|BPF_K,0,3),insn(BPF_JMP|BPF_CALL,0,4,id),insn(BPF_ALU64|BPF_MOV|BPF_K),insn(BPF_JMP|BPF_EXIT)};
   std::vector<char> log(4<<20);bpf_func_info info={0,(unsigned)fn};bpf_attr a={};a.prog_type=mode==0?BPF_PROG_TYPE_SYSCALL:mode==3?BPF_PROG_TYPE_TRACING:BPF_PROG_TYPE_RAW_TRACEPOINT;a.prog_flags=mode==2?0:BPF_F_EBPFOS_COMPONENT;if(!mode)a.prog_flags|=BPF_F_SLEEPABLE;
   if(mode==3){a.expected_attach_type=BPF_TRACE_FENTRY;a.attach_btf_id=btf__find_by_name_kind(image,"randomize_page",BTF_KIND_FUNC);}
   a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
   int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;bool refused=strstr(log.data(),"is not registered as a KOperation");std::ofstream(std::string(family)+"-"+label+".log")<<log.data();printf("%s,%s,%d,%d,%d,%d,0\n",family,label,id,fd,error,refused);if(fd>=0)close(fd);
   // A ctx pointer is deliberately not per-CPU storage. Allowed contexts
   // must reach that ordinary template/authority check, never execution.
   failures += fd>=0 || refused!=(mode>=2);
  }
 }
 btf__free(types);btf__free(image);return failures?1:0;
}
