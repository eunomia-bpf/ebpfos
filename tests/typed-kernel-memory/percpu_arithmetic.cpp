// SPDX-License-Identifier: GPL-2.0-only
// Load-only controls for single-instruction GS arithmetic and ordinary field authority.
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
  bool other=name.find("another_function_authority")!=std::string::npos;
  if(other)code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,2));
  code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
  unsigned second=code.size();
  if(other) {code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));}
  bpf_func_info info[2]={{0,fn},{second,fn+2}};bpf_attr a={};
  a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
  if(name=="unmarked_raw_entry") {a.prog_type=BPF_PROG_TYPE_RAW_TRACEPOINT;a.prog_flags=0;}
  a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)info;
  a.func_info_cnt=other?2:1;a.func_info_rec_size=sizeof(info[0]);
  a.ebpfos_field_accesses=(unsigned long)fields.data();a.ebpfos_field_access_cnt=fields.size();
  a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
  a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
  int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;
  std::ofstream(name+".verifier")<<log.data();
  printf("ARITH_CASE name=%s admitted=%d errno=%d executed=0\n",name.c_str(),fd>=0,error);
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
  int area=btf__find_by_name_kind(b,"__percpu_area",BTF_KIND_VAR);
  bool root=area>0;
  unsigned shift=root?24:16,sampleOffset=0,rcuOffset=0,annotations=0;
  if(root) {
    type=btf__resolve_type(b,btf__type_by_id(b,area)->type);
    auto *layout=btf__type_by_id(b,type);
    for(unsigned n=0;n<btf_vlen(layout);++n) {
      auto *field=btf__type_by_id(b,btf_members(layout)[n].type);
      auto *tag=field&&btf_is_ptr(field)?btf__type_by_id(b,field->type):nullptr;
      annotations+=tag&&btf_is_type_tag(tag)&&!strcmp(btf__name_by_offset(b,tag->name_off),"nonnull");
    }
    sampleOffset=member(b,type,"ebpfos_percpu_store_sample");
    rcuOffset=member(b,type,"rcu_data");
    sample=rcu=area;
    rtype=type;pointer+=rcuOffset;
  }
  unsigned sampleType=btf__resolve_type(b,btf__type_by_id(b,
      btf__find_by_name_kind(b,"ebpfos_percpu_store_sample",BTF_KIND_VAR))->type);
  std::string prefix=root?"bpf_ebpfos_kop_percpu_area_":"bpf_ebpfos_kop_percpu_";
  auto test=[&](const std::string &name,std::vector<bpf_insn> code,unsigned descriptor,
                unsigned long long payload,std::vector<bpf_ebpfos_field_access> fields,bool expect) {
    code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,-1));
    kop(code,descriptor,payload);++cases;
    failures+=load(name,code,types,fn,fields)!=expect;
  };
  unsigned add32=0,add64=0;
  for(unsigned width:{8u,16u,32u,64u})for(const char *operation:{"add","sub","inc","dec","and","or","xor"}) {
    if(width<32 && (!strcmp(operation,"add")||!strcmp(operation,"sub")||!strcmp(operation,"inc")||!strcmp(operation,"dec")))continue;
    std::string name=std::string(operation)+std::to_string(width);
    int descriptor=btf__find_by_name_kind(b,(prefix+name).c_str(),BTF_KIND_FUNC);
    if(descriptor<1)return 5;
    unsigned offset=sampleOffset+member(b,sampleType,width==8?"byte":width==16?"half":width==32?"word":"full");
    for(unsigned flag=0;flag<3;++flag)
      test(name+"_flag"+std::to_string(flag),symbol(sample),descriptor,
           (static_cast<unsigned long long>(flag)<<shift)|offset,{{type,offset,width/8,0}},true);
    if(width==32&&name=="add32")add32=descriptor;
    if(width==64&&name=="add64")add64=descriptor;
  }
  unsigned off=sampleOffset+member(b,sampleType,"word");
#ifdef XADD_CONTROL
#ifdef NARROW_XADD_CONTROL
  for(unsigned width:{8u,16u}) {
    std::string name="xadd"+std::to_string(width);
    int descriptor=btf__find_by_name_kind(b,(prefix+name).c_str(),BTF_KIND_FUNC);
    if(descriptor<1)return 5;
    unsigned field=sampleOffset+member(b,sampleType,width==8?"byte":"half");
    test(name+"_old_value",symbol(sample),descriptor,field,{{type,field,width/8,0}},true);
    test(name+"_missing_authority",symbol(sample),descriptor,field,{},false);
    test(name+"_another_function_authority",symbol(sample),descriptor,field,{{type,field,width/8,1}},false);
    test(name+"_null_template",{I(BPF_ALU64|BPF_MOV|BPF_K,1)},descriptor,field,{{type,field,width/8,0}},false);
    test(name+"_readonly_scalar",symbol(scalar),descriptor,0,{},false);
    test(name+"_partial_pointer",symbol(rcu),descriptor,pointer,{{rtype,pointer,width/8,0}},false);
  }
#endif
  add32=btf__find_by_name_kind(b,(prefix+"xadd32").c_str(),BTF_KIND_FUNC);
  add64=btf__find_by_name_kind(b,(prefix+"xadd64").c_str(),BTF_KIND_FUNC);
  if (!add32 || !add64)return 5;
  test("xadd32_old_value",symbol(sample),add32,off,{{type,off,4,0}},true);
  unsigned full=sampleOffset+member(b,sampleType,"full");
  test("xadd64_old_value",symbol(sample),add64,full,{{type,full,8,0}},true);
  test("unmarked_raw_entry",symbol(sample),add32,off,{{type,off,4,0}},false);
#endif
  test("missing_authority",symbol(sample),add32,off,{},false);
  test("another_function_authority",symbol(sample),add32,off,{{type,off,4,1}},false);
  test("scalar_template",{I(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,7)},add32,off,{{type,off,4,0}},false);
  auto shifted=symbol(sample);shifted.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,4));
  test("shifted_template",shifted,add32,off,{{type,off,4,0}},false);
  test("readonly_scalar",symbol(scalar),add32,0,{},false);
  for(unsigned width:{8u,16u,32u,64u}) {
    std::string name="or"+std::to_string(width);
    int descriptor=btf__find_by_name_kind(b,(prefix+name).c_str(),BTF_KIND_FUNC);
    int slot=width==64?btf__find_by_name_kind(b,"this_cpu_off",BTF_KIND_VAR):scalar;
    if(descriptor<1||slot<1)return 5;
    test("readonly_scalar_"+name,symbol(slot),descriptor,0,{},false);
  }
  unsigned outside=root?btf__type_by_id(b,type)->size:32;
  test("outside_object",symbol(sample),add32,outside,{{type,outside,4,0}},false);
  test("pointer_arithmetic_store",symbol(rcu),add64,pointer,{{rtype,pointer,8,0}},false);
  for(const char *operation:{"and","or","xor"}) {
    std::string name=std::string(operation)+"64";
    int descriptor=btf__find_by_name_kind(b,(prefix+name).c_str(),BTF_KIND_FUNC);
    if(descriptor<1)return 5;
    test("pointer_"+name+"_store",symbol(rcu),descriptor,pointer,{{rtype,pointer,8,0}},false);
  }
  test("partial_pointer_store",symbol(rcu),add32,pointer,{{rtype,pointer,4,0}},false);
  test("negative_offset",symbol(sample),add32,root?0xffffff:65535,{{type,0,4,0}},false);
  test("unsupported_flag",symbol(sample),add32,(3ULL<<shift)|off,{{type,off,4,0}},false);
  printf("ARITH_COMPLETE cases=%u failures=%u annotations=%u\n",cases,failures,annotations);
  btf__free(types);btf__free(b);return failures?1:0;
}
