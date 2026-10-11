// SPDX-License-Identifier: GPL-2.0-only
// One original-storage CPU producer control. Negative/writer cases load only.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <cerrno>
#include <fstream>
#include <vector>
#include <string>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,short o=0,int v=0){bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=o;i.imm=v;return i;}
static unsigned member(const btf*b,unsigned id,const char*name){const auto*t=btf__type_by_id(b,id);for(unsigned i=0;i<btf_vlen(t);++i)if(!strcmp(btf__name_by_offset(b,btf_members(t)[i].name_off),name))return btf_member_bit_offset(t,i)/8;return ~0u;}
static unsigned strip(const btf*b,unsigned id){return btf__resolve_type(b,id);}
static std::vector<bpf_insn> symbol(int id){return {I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,id),I(0)};}
static void kop(std::vector<bpf_insn>&code,unsigned function,unsigned offset){unsigned long long p=((unsigned long long)function<<16)|offset;code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,p&15,3,(p>>4)&0xffff,p>>20));code.push_back(I(BPF_JMP|BPF_CALL,0,4,0,function));}
static bool load(const char*name,std::vector<bpf_insn> code,btf*types,int fn,std::vector<bpf_ebpfos_field_access>fields={}){
 std::vector<char>log(4<<20);code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));bpf_func_info info={0,(unsigned)fn};bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);a.ebpfos_field_accesses=(unsigned long)fields.data();a.ebpfos_field_access_cnt=fields.size();a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;std::ofstream(std::string(name)+".verifier")<<log.data();printf("CPU_CASE name=%s admitted=%d errno=%d instructions=%zu executed=0\n",name,fd>=0,error,code.size());
 if(fd>=0){bpf_prog_info pi={};unsigned size=sizeof(pi);if(!bpf_obj_get_info_by_fd(fd,&pi,&size)&&pi.jited_prog_len){std::vector<char>machine(pi.jited_prog_len);pi={};pi.jited_prog_len=machine.size();pi.jited_prog_insns=(unsigned long)machine.data();if(!bpf_obj_get_info_by_fd(fd,&pi,&size)){std::ofstream f(std::string(name)+".jit",std::ios::binary);f.write(machine.data(),machine.size());}}close(fd);}return fd>=0;
}
int main(){
 btf*b=btf__load_vmlinux_btf();if(!b||libbpf_get_error(b))return 2;btf*types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),ptr=btf__add_ptr(types,0),proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",ptr);int fn=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);if(btf__load_into_kernel(types)<0)return 3;
 int cpu=btf__find_by_name_kind(b,"cpu_number",BTF_KIND_VAR),delta=btf__find_by_name_kind(b,"this_cpu_off",BTF_KIND_VAR),rcu=btf__find_by_name_kind(b,"rcu_data",BTF_KIND_VAR);if(cpu<1||delta<1||rcu<1)return 4;
 unsigned rtype=strip(b,btf__type_by_id(b,rcu)->type),cpuoff=member(b,rtype,"cpu"),pointeroff=member(b,rtype,"mynode");if(cpuoff==~0u||pointeroff==~0u)return 5;
 unsigned node=0;auto*rt=btf__type_by_id(b,rtype);for(unsigned i=0;i<btf_vlen(rt);++i)if(btf_member_bit_offset(rt,i)/8==pointeroff){auto*t=btf__type_by_id(b,strip(b,btf_members(rt)[i].type));if(btf_is_ptr(t))node=strip(b,t->type);}
 unsigned level=node?member(b,node,"level"):~0u;if(level==~0u)return 6;
 unsigned failures=0;
 for(unsigned width:{8u,16u,32u,64u}){int descriptor=btf__find_by_name_kind(b,("bpf_ebpfos_kop_percpu_read"+std::to_string(width)).c_str(),BTF_KIND_FUNC);if(descriptor<1)return 7;auto code=symbol(width==64?delta:cpu);kop(code,descriptor,0);failures+=!load(("read"+std::to_string(width)).c_str(),code,types,fn);if(width==32){code=symbol(cpu);kop(code,descriptor,4);failures+=load("outside_scalar",code,types,fn);code={I(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,7)};kop(code,descriptor,0);failures+=load("scalar_template",code,types,fn);code=symbol(rcu);code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,4));kop(code,descriptor,cpuoff);failures+=load("modified_template",code,types,fn);}}
 unsigned descriptor=btf__find_by_name_kind(b,"bpf_ebpfos_kop_percpu_read64",BTF_KIND_FUNC);auto code=symbol(rcu);kop(code,descriptor,pointeroff);code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,level,1));failures+=load("nullable_reload_write",code,types,fn,{{node,level,4,0}});
 auto selected=symbol(rcu);selected.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));code=selected;code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,cpuoff,0));failures+=!load("selected_struct_write",code,types,fn,{{rtype,cpuoff,4,0}});failures+=load("missing_write_authority",code,types,fn);code=selected;code.push_back(I(BPF_ST|BPF_DW|BPF_MEM,0,0,pointeroff,7));failures+=load("scalar_pointer_store",code,types,fn,{{rtype,pointeroff,8,0}});
 printf("CPU_COMPLETE failures=%u annotations=0\n",failures);btf__free(types);btf__free(b);return failures?1:0;
}
