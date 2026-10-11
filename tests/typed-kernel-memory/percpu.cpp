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
#include <sched.h>
#include <fstream>
#include <vector>
#include <string>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,short o=0,int v=0){bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=o;i.imm=v;return i;}
static unsigned member(const btf*b,unsigned id,const char*name){const auto*t=btf__type_by_id(b,id);for(unsigned i=0;i<btf_vlen(t);++i)if(!strcmp(btf__name_by_offset(b,btf_members(t)[i].name_off),name))return btf_member_bit_offset(t,i)/8;return ~0u;}
static unsigned strip(const btf*b,unsigned id){return btf__resolve_type(b,id);}
static std::vector<bpf_insn> symbol(int id){return {I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,id),I(0)};}
static void kop(std::vector<bpf_insn>&code,unsigned function,unsigned offset){unsigned long long p=((unsigned long long)function<<16)|offset;code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,p&15,3,(p>>4)&0xffff,p>>20));code.push_back(I(BPF_JMP|BPF_CALL,0,4,0,function));}
static bool load(const char*name,std::vector<bpf_insn> code,btf*types,int fn,std::vector<bpf_ebpfos_field_access>fields={},bool execute=false){
 std::vector<char>log(4<<20);if(!execute){code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));}bpf_func_info info={0,(unsigned)fn};bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);a.ebpfos_field_accesses=(unsigned long)fields.data();a.ebpfos_field_access_cnt=fields.size();a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;std::ofstream(std::string(name)+".verifier")<<log.data();printf("CPU_CASE name=%s admitted=%d errno=%d instructions=%zu executed=0\n",name,fd>=0,error,code.size());
 if(fd>=0){bpf_prog_info pi={};unsigned size=sizeof(pi);if(!bpf_obj_get_info_by_fd(fd,&pi,&size)&&pi.jited_prog_len){std::vector<char>machine(pi.jited_prog_len);pi={};pi.jited_prog_len=machine.size();pi.jited_prog_insns=(unsigned long)machine.data();if(!bpf_obj_get_info_by_fd(fd,&pi,&size)){std::ofstream f(std::string(name)+".jit",std::ios::binary);f.write(machine.data(),machine.size());}}
  if(execute){
   unsigned errors=0;puts("cpu,case,return,errors,object_bytes");
   for(unsigned cpu=0;cpu<4;++cpu){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return false;
    for(unsigned n=0;n<256;++n){alignas(8) unsigned char frame[304]={},io[64];for(unsigned j=0;j<64;++j)io[j]=j*17+n*13+cpu*19;memcpy(frame+40,io,64);
     LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));errors+=bpf_prog_test_run_opts(fd,&run)!=0;memcpy(io,frame+176,64);
     unsigned word;unsigned short half;memcpy(&word,io+12,4);memcpy(&half,io+10,2);unsigned expected=io[8]+half+word+1;unsigned char after[32];memcpy(after,io,32);++word;memcpy(after+12,&word,4);
     errors+=run.retval!=expected||memcmp(after,io+32,32);printf("%u,%u,%u,%u,",cpu,n,run.retval,errors);for(auto byte:io)printf("%02x",byte);putchar('\n');
    }
   }
   close(fd);return !errors;
  }
  close(fd);}return fd>=0;
}
int main(int argc,char**argv){
 btf*b=btf__load_vmlinux_btf();if(!b||libbpf_get_error(b))return 2;btf*types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),ptr=btf__add_ptr(types,0),proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",ptr);int fn=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);if(btf__load_into_kernel(types)<0)return 3;
 int cpu=btf__find_by_name_kind(b,"cpu_number",BTF_KIND_VAR),delta=btf__find_by_name_kind(b,"this_cpu_off",BTF_KIND_VAR),rcu=btf__find_by_name_kind(b,"rcu_data",BTF_KIND_VAR);if(cpu<1||delta<1||rcu<1)return 4;
 unsigned rtype=strip(b,btf__type_by_id(b,rcu)->type),cpuoff=member(b,rtype,"cpu"),pointeroff=member(b,rtype,"mynode");if(cpuoff==~0u||pointeroff==~0u)return 5;
 unsigned node=0;auto*rt=btf__type_by_id(b,rtype);for(unsigned i=0;i<btf_vlen(rt);++i)if(btf_member_bit_offset(rt,i)/8==pointeroff){auto*t=btf__type_by_id(b,strip(b,btf_members(rt)[i].type));if(btf_is_ptr(t))node=strip(b,t->type);}
 unsigned level=node?member(b,node,"level"):~0u;if(level==~0u)return 6;
 unsigned failures=0;
 int area=btf__find_by_name_kind(b,"__percpu_area",BTF_KIND_VAR);
 if(area>0){
  unsigned type=strip(b,btf__type_by_id(b,area)->type),word=member(b,type,"__preempt_count"),task=member(b,type,"current_task");
  unsigned extent=btf__type_by_id(b,type)->size;
  unsigned obligations=0;auto *layout=btf__type_by_id(b,type);
  for(unsigned n=0;n<btf_vlen(layout);++n){auto *pointer=btf__type_by_id(b,btf_members(layout)[n].type);
   auto *tag=pointer&&btf_is_ptr(pointer)?btf__type_by_id(b,pointer->type):nullptr;
   obligations+=tag&&btf_is_type_tag(tag)&&!strcmp(btf__name_by_offset(b,tag->name_off),"nonnull");}
  if(word==~0u||task==~0u)return 8;
  auto base=symbol(area);base.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));
  if(argc==2&&!strcmp(argv[1],"execute")){
   unsigned sample=member(b,type,"ebpfos_percpu_store_sample");if(sample==~0u)return 10;
   std::vector<bpf_insn> code={I(BPF_ALU64|BPF_MOV|BPF_X,7,1)};
   for(unsigned off=0;off<64;off+=8){code.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,2,7,40+off));code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,10,2,-64+off));}
   code.insert(code.end(),base.begin(),base.end());code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,6,0));code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,6,0,0,sample));
   std::vector<bpf_ebpfos_field_access> fields;
   for(auto part:std::vector<std::pair<unsigned,unsigned>>{{0,8},{8,1},{9,1},{10,2},{12,4},{16,8},{24,8}}){unsigned off=part.first,size=part.second,op=size==8?BPF_DW:size==4?BPF_W:size==2?BPF_H:BPF_B;
    code.push_back(I(BPF_LDX|op|BPF_MEM,2,10,-64+off));code.push_back(I(BPF_STX|op|BPF_MEM,6,2,off));fields.push_back({type,sample+off,size,0});}
   code.push_back(I(BPF_LDX|BPF_W|BPF_MEM,2,6,12));code.push_back(I(BPF_ALU|BPF_ADD|BPF_K,2,0,0,1));code.push_back(I(BPF_STX|BPF_W|BPF_MEM,6,2,12));
   for(auto part:std::vector<std::pair<unsigned,unsigned>>{{0,8},{8,1},{9,1},{10,2},{12,4},{16,8},{24,8}}){unsigned off=part.first,size=part.second,op=size==8?BPF_DW:size==4?BPF_W:size==2?BPF_H:BPF_B;
    code.push_back(I(BPF_LDX|op|BPF_MEM,2,6,off));code.push_back(I(BPF_STX|op|BPF_MEM,10,2,-32+off));}
   for(unsigned off=0;off<64;off+=8){code.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,2,10,-64+off));code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,7,2,176+off));}
   code.push_back(I(BPF_LDX|BPF_B|BPF_MEM,0,6,8));code.push_back(I(BPF_LDX|BPF_H|BPF_MEM,2,6,10));code.push_back(I(BPF_ALU|BPF_ADD|BPF_X,0,2));code.push_back(I(BPF_LDX|BPF_W|BPF_MEM,2,6,12));code.push_back(I(BPF_ALU|BPF_ADD|BPF_X,0,2));
   // load() appends a zero return for load-only controls; retain this result.
   code.push_back(I(BPF_JMP|BPF_EXIT));return load("area_execution",code,types,fn,fields,true)?0:11;
  }
  auto code=base;code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,word));code.push_back(I(BPF_LDX|BPF_W|BPF_MEM,1,0));
  failures+=!load("area_scalar_read",code,types,fn);
  code=base;code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,word));code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,0,7));
  failures+=!load("area_scalar_write",code,types,fn,{{type,word,4,0}});
  failures+=load("area_missing_authority",code,types,fn);
  code=base;code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,extent));code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,0,7));
  failures+=load("area_bounds",code,types,fn,{{type,extent,4,0}});
  code=base;code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,task));code.push_back(I(BPF_ST|BPF_DW|BPF_MEM,0,0,0,7));
  failures+=load("area_scalar_pointer_store",code,types,fn,{{type,task,8,0}});
  code=base;code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,task));code.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,0,0));
  unsigned task_type=strip(b,btf__type_by_id(b,strip(b,btf__type_by_id(b,btf__find_by_name_kind(b,"current_task",BTF_KIND_VAR))->type))->type);
  unsigned priority=member(b,task_type,"prio");if(priority==~0u)return 9;
  code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,priority,7));
  failures+=load("area_nullable_destination",code,types,fn,{{task_type,priority,4,0}});
  code=base;code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,task));code.push_back(I(BPF_ST|BPF_DW|BPF_MEM,0,0,0,0));code.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,0,0));code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,priority,7));
  failures+=load("area_null_reload",code,types,fn,{{type,task,8,0},{task_type,priority,4,0}});
  // A helper's non-null contract must survive every writer of its source
  // slot. Loading NULL through the ordinary walker is not the only reader.
  code=base;code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,task));code.push_back(I(BPF_ST|BPF_DW|BPF_MEM,0,0,0,0));
  code.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf));code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,priority,7));
  failures+=load("area_null_then_current_task",code,types,fn,{{type,task,8,0},{task_type,priority,4,0}});
  code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),I(BPF_ALU64|BPF_MOV|BPF_X,6,0)};
  code.insert(code.end(),base.begin(),base.end());code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,task));code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,0,6));
  failures+=!load("area_task_nonnull_store",code,types,fn,{{type,task,8,0}});
  code=base;code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,task));code.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,1,0));code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,0,1));
  failures+=load("area_task_maybe_null_store",code,types,fn,{{type,task,8,0}});
  code=base;code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,6,0));auto wrong=symbol(rcu);code.insert(code.end(),wrong.begin(),wrong.end());code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,6,0,0,task));code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,6,1));
  failures+=load("area_incompatible_pointer",code,types,fn,{{type,task,8,0}});
  printf("CPU_AREA type=%u bytes=%u word_offset=%u task_offset=%u\n",type,extent,word,task);
  printf("CPU_COMPLETE failures=%u annotations=%u scope=section-base\n",failures,obligations);return failures?1:0;
 }
 for(unsigned width:{8u,16u,32u,64u}){int descriptor=btf__find_by_name_kind(b,("bpf_ebpfos_kop_percpu_read"+std::to_string(width)).c_str(),BTF_KIND_FUNC);if(descriptor<1)return 7;auto code=symbol(width==64?delta:cpu);kop(code,descriptor,0);failures+=!load(("read"+std::to_string(width)).c_str(),code,types,fn);if(width==32){code=symbol(cpu);kop(code,descriptor,4);failures+=load("outside_scalar",code,types,fn);code={I(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,7)};kop(code,descriptor,0);failures+=load("scalar_template",code,types,fn);code=symbol(rcu);code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,4));kop(code,descriptor,cpuoff);failures+=load("modified_template",code,types,fn);}}
 unsigned descriptor=btf__find_by_name_kind(b,"bpf_ebpfos_kop_percpu_read64",BTF_KIND_FUNC);auto code=symbol(rcu);kop(code,descriptor,pointeroff);code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,level,1));failures+=load("nullable_reload_write",code,types,fn,{{node,level,4,0}});
 auto selected=symbol(rcu);selected.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));code=selected;code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,cpuoff,0));failures+=!load("selected_struct_write",code,types,fn,{{rtype,cpuoff,4,0}});failures+=load("missing_write_authority",code,types,fn);code=selected;code.push_back(I(BPF_ST|BPF_DW|BPF_MEM,0,0,pointeroff,7));failures+=load("scalar_pointer_store",code,types,fn,{{rtype,pointeroff,8,0}});
 printf("CPU_COMPLETE failures=%u annotations=0\n",failures);btf__free(types);btf__free(b);return failures?1:0;
}
