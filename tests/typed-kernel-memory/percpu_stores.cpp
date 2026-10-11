// SPDX-License-Identifier: GPL-2.0-only
// Load-only controls for the generic immediate GS store family.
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
#ifdef REGISTER_STORE_CONTROL
#define STORE_FAMILY "bpf_ebpfos_kop_percpu_regstore"
#else
#define STORE_FAMILY "bpf_ebpfos_kop_percpu_store"
#endif
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,short o=0,int v=0) {
  bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=o;i.imm=v;return i;
}
static unsigned member(const btf *b,unsigned id,const char *name) {
  auto *t=btf__type_by_id(b,id);
  for(unsigned j=0;j<btf_vlen(t);++j)
    if(!strcmp(btf__name_by_offset(b,btf_members(t)[j].name_off),name))
      return btf_member_bit_offset(t,j)/8;
  return ~0u;
}
static std::vector<bpf_insn> symbol(unsigned id) {
  return {I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,id),I(0)};
}
static void kop(std::vector<bpf_insn> &code,unsigned function,unsigned long long p) {
  code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,p&15,3,(p>>4)&65535,p>>20));
  code.push_back(I(BPF_JMP|BPF_CALL,0,4,0,function));
}
static bool load(const std::string &name,std::vector<bpf_insn> code,btf *types,
                 unsigned fn,std::vector<bpf_ebpfos_field_access> fields) {
  std::vector<char> log(4<<20);
  bool other=name=="another_function_authority";
  if(other)code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,2));
  code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
  unsigned second=code.size();
  if(other) {code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));}
  bpf_func_info info[2]={{0,fn},{second,fn+2}};bpf_attr a={};
  a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
  a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)info;
  a.func_info_cnt=other?2:1;a.func_info_rec_size=sizeof(info[0]);
  a.ebpfos_field_accesses=(unsigned long)fields.data();a.ebpfos_field_access_cnt=fields.size();
  a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
  a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
  int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;
  std::ofstream(name+".verifier")<<log.data();
  printf("STORE_CASE name=%s admitted=%d errno=%d executed=0\n",name.c_str(),fd>=0,error);
  if(fd>=0) {
    bpf_prog_info pi={};unsigned size=sizeof(pi);
    if(!bpf_obj_get_info_by_fd(fd,&pi,&size)&&pi.jited_prog_len) {
      std::vector<char> machine(pi.jited_prog_len);pi={};pi.jited_prog_len=machine.size();
      pi.jited_prog_insns=(unsigned long)machine.data();
      if(!bpf_obj_get_info_by_fd(fd,&pi,&size)) {
        std::ofstream f(name+".jit",std::ios::binary);f.write(machine.data(),machine.size());
      }
    }
    close(fd);
  }
  return fd>=0;
}
int main() {
  auto *b=btf__load_vmlinux_btf();if(!b||libbpf_get_error(b))return 2;
  auto *types=btf__new_empty();unsigned integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  unsigned ptr=btf__add_ptr(types,0),proto=btf__add_func_proto(types,integer);
  btf__add_func_param(types,"ctx",ptr);
  unsigned fn=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
  auto second_proto=btf__add_func_proto(types,integer);
  if(btf__add_func(types,"other",BTF_FUNC_GLOBAL,second_proto)!=int(fn+2))return 3;
  if(btf__load_into_kernel(types)<0)return 3;
  int sample=btf__find_by_name_kind(b,"ebpfos_percpu_store_sample",BTF_KIND_VAR);
  int rcu=btf__find_by_name_kind(b,"rcu_data",BTF_KIND_VAR);
  int scalar=btf__find_by_name_kind(b,"cpu_number",BTF_KIND_VAR);
  if(sample<1||rcu<1||scalar<1)return 4;
  unsigned type=btf__resolve_type(b,btf__type_by_id(b,sample)->type);
  unsigned rtype=btf__resolve_type(b,btf__type_by_id(b,rcu)->type);
  unsigned pointer=member(b,rtype,"mynode"),failures=0,cases=0;
  unsigned store32=0,store64=0;
  auto test=[&](const char *name,std::vector<bpf_insn> code,unsigned function,
                unsigned long long payload,std::vector<bpf_ebpfos_field_access> fields,bool expect) {
#ifdef REGISTER_STORE_CONTROL
    auto word=static_cast<int>(payload>>16);
    code.push_back(I((function==store64 ? BPF_ALU64:BPF_ALU)|BPF_MOV|BPF_K,2,0,0,word));
    payload&=65535;
#endif
    kop(code,function,payload);++cases;failures+=load(name,code,types,fn,fields)!=expect;
  };
  for(unsigned width:{8u,16u,32u,64u}) {
    unsigned descriptor=btf__find_by_name_kind(b,(std::string(STORE_FAMILY)+std::to_string(width)).c_str(),BTF_KIND_FUNC);
    if(!descriptor||int(descriptor)<0)return 5;
    unsigned offset=member(b,type,width==8?"byte":width==16?"half":width==32?"word":"full");
    unsigned word=width==8?255:width==16?65535:width==32?0xffffffff:0x80000000;
    if(width==32)store32=descriptor;if(width==64)store64=descriptor;
    test(("width"+std::to_string(width)).c_str(),symbol(sample),descriptor,
         (static_cast<unsigned long long>(word)<<16)|offset,{{type,offset,width/8,0}},true);
    if(width==32)store32=descriptor;if(width==64)store64=descriptor;
  }
  unsigned off=member(b,type,"word");
  test("missing_authority",symbol(sample),store32,off,{},false);
  test("another_function_authority",symbol(sample),store32,off,{{type,off,4,1}},false);
  test("scalar_template",{I(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,7)},store32,off,{{type,off,4,0}},false);
  auto shifted=symbol(sample);shifted.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,4));
  test("shifted_template",shifted,store32,off,{{type,off,4,0}},false);
  test("readonly_scalar",symbol(scalar),store32,0,{},false);
  test("outside_object",symbol(sample),store32,32,{{type,32,4,0}},false);
  test("scalar7_pointer_field",symbol(rcu),store64,(7ULL<<16)|pointer,{{rtype,pointer,8,0}},false);
  test("null_pointer_field",symbol(rcu),store64,pointer,{{rtype,pointer,8,0}},true);
  // A malformed immediate must not be truncated into a different source effect.
  unsigned store8=btf__find_by_name_kind(b,"bpf_ebpfos_kop_percpu_store8",BTF_KIND_FUNC);
  auto bad=symbol(sample);kop(bad,store8,(256ULL<<16)|8);
  ++cases;failures+=load("too_wide_immediate",bad,types,fn,{{type,8,1,0}});
  test("negative_offset",symbol(sample),store32,65535,{{type,0,4,0}},false);
  // Nullable fields cannot turn NULL into an unchecked write destination.
  auto code=symbol(rcu);
#ifdef REGISTER_STORE_CONTROL
  code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,2));
#endif
  kop(code,store64,pointer);
  auto reload=symbol(rcu);code.insert(code.end(),reload.begin(),reload.end());
  // Reload from original storage; no non-null promotion.
  unsigned read64=btf__find_by_name_kind(b,"bpf_ebpfos_kop_percpu_read64",BTF_KIND_FUNC);
  kop(code,read64,(static_cast<unsigned long long>(read64)<<16)|pointer);
  unsigned node=0;auto *rt=btf__type_by_id(b,rtype);
  for(unsigned i=0;i<btf_vlen(rt);++i)if(btf_member_bit_offset(rt,i)/8==pointer)
    node=btf__resolve_type(b,btf__type_by_id(b,btf__resolve_type(b,btf_members(rt)[i].type))->type);
  unsigned level=member(b,node,"level");code.push_back(I(BPF_ST|BPF_W|BPF_MEM,0,0,level,1));
  ++cases;failures+=load("nullable_reload_destination",code,types,fn,{{rtype,pointer,8,0},{node,level,4,0}});
#ifdef REGISTER_STORE_CONTROL
  // A real walked pointer must retain its BTF type through CPU selection.
  auto same=symbol(rcu);kop(same,read64,(static_cast<unsigned long long>(read64)<<16)|pointer);
  same.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,2,0));
  auto templ=symbol(rcu);same.insert(same.end(),templ.begin(),templ.end());
  kop(same,store64,pointer);++cases;
  failures+=!load("loaded_same_pointee",same,types,fn,{{rtype,pointer,8,0}});
  auto wrong=symbol(sample);
  wrong.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));
  wrong.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,2,0));
  wrong.insert(wrong.end(),templ.begin(),templ.end());kop(wrong,store64,pointer);++cases;
  failures+=load("incompatible_pointee",wrong,types,fn,{{rtype,pointer,8,0}});
  auto partial=same; // Rebuild to retain the loaded pointer for a partial store.
  partial=symbol(rcu);kop(partial,read64,(static_cast<unsigned long long>(read64)<<16)|pointer);
  partial.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,2,0));
  partial.insert(partial.end(),templ.begin(),templ.end());kop(partial,store32,pointer);++cases;
  failures+=load("partial_pointer_store",partial,types,fn,{{rtype,pointer,4,0}});
#endif
  printf("STORE_COMPLETE cases=%u failures=%u annotations=0\n",cases,failures);
  btf__free(types);btf__free(b);return failures?1:0;
}
