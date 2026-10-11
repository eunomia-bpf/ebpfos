// SPDX-License-Identifier: GPL-2.0-only
// Load-only controls. No negative case executes a kernel write.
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
static std::vector<bpf_insn> symbol(unsigned id) {
  return {I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,id),I(0),
          I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr)};
}
int main() {
  auto *native=btf__load_vmlinux_btf();if(!native||libbpf_get_error(native))return 2;
  auto *types=btf__new_empty();auto integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  auto pointer=btf__add_ptr(types,0),proto=btf__add_func_proto(types,integer);
  btf__add_func_param(types,"ctx",pointer);unsigned fn=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
  auto second=btf__add_func_proto(types,integer);if(btf__add_func(types,"other",BTF_FUNC_GLOBAL,second)!=int(fn+2))return 2;
  if(btf__load_into_kernel(types)<0)return 2;
  int cpu=btf__find_by_name_kind(native,"kernel_cpustat",BTF_KIND_VAR);
  int scalar=btf__find_by_name_kind(native,"cpu_number",BTF_KIND_VAR);
  int rcu=btf__find_by_name_kind(native,"rcu_data",BTF_KIND_VAR);
  if(cpu<1||scalar<1||rcu<1)return 3;
  unsigned cpuType=btf__resolve_type(native,btf__type_by_id(native,cpu)->type);
  unsigned rcuType=btf__resolve_type(native,btf__type_by_id(native,rcu)->type),pointerOffset=~0u;
  auto *rcuStruct=btf__type_by_id(native,rcuType);
  for(unsigned i=0;i<btf_vlen(rcuStruct);++i)
    if(!strcmp(btf__name_by_offset(native,btf_members(rcuStruct)[i].name_off),"mynode"))pointerOffset=btf_member_bit_offset(rcuStruct,i)/8;
  if(pointerOffset==~0u)return 3;
  unsigned cases=0,failures=0;
  auto test=[&](std::string name,std::vector<bpf_insn> code,unsigned descriptor,
                std::vector<bpf_ebpfos_field_access> fields,bool expected,unsigned payload=0) {
    if(descriptor) {
      code.push_back(I(BPF_ALU|BPF_MOV|BPF_K,2,0,0,0x12345678));
      auto p=payload?payload:descriptor;
      code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,p&15,3,(p>>4)&65535,p>>20));
      code.push_back(I(BPF_JMP|BPF_CALL,0,4,0,descriptor));
    }
    bool other=name=="another_function_authority";
    if(other)code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,2));
    bool scratch=name.rfind("scratch_native",0)==0;
    code.push_back(scratch ? I(BPF_ALU64|BPF_MOV|BPF_X,0,3):I(BPF_ALU|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
    unsigned offset=code.size();
    if(other){code.push_back(I(BPF_ALU|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));}
    bpf_func_info functions[2]={{0,fn},{offset,fn+2}};std::vector<char> log(4<<20);bpf_attr a={};
    a.prog_type=name=="unmarked_raw_xor" ? BPF_PROG_TYPE_RAW_TRACEPOINT : BPF_PROG_TYPE_SYSCALL;
    a.prog_flags=name=="unmarked_raw_xor" ? 0 : BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
    a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)functions;a.func_info_cnt=other?2:1;a.func_info_rec_size=sizeof(functions[0]);
    a.ebpfos_field_accesses=(unsigned long)fields.data();a.ebpfos_field_access_cnt=fields.size();
    a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
    a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
    int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a)),error=fd<0?errno:0;
    std::ofstream(name+".verifier")<<log.data();++cases;failures+=(fd>=0)!=expected;
    printf("BITS_CASE name=%s admitted=%d expected=%d errno=%d executed=0\n",name.c_str(),fd>=0,expected,error);
    if(fd>=0){bpf_prog_info info={};unsigned size=sizeof(info);if(!bpf_obj_get_info_by_fd(fd,&info,&size)&&info.jited_prog_len){
      std::vector<char> jit(info.jited_prog_len);info={};info.jited_prog_len=jit.size();info.jited_prog_insns=(unsigned long)jit.data();
      if(!bpf_obj_get_info_by_fd(fd,&info,&size)){std::ofstream f(name+".jit",std::ios::binary);f.write(jit.data(),jit.size());}}
      if(scratch) {
        LIBBPF_OPTS(bpf_test_run_opts,run);
        int rc=bpf_prog_test_run_opts(fd,&run);failures+=rc!=0||run.retval!=0;
        printf("BITS_EFFECT name=%s rc=%d return=%u expected=0\n",name.c_str(),rc,run.retval);
      }
      close(fd);}
  };
  unsigned or8=0,xor8=0;
  for(unsigned width:{8u,16u})for(const char *op:{"and","or","xor"}) {
    int id=btf__find_by_name_kind(native,(std::string("bpf_ebpfos_kop_locked_")+op+std::to_string(width)).c_str(),BTF_KIND_FUNC);if(id<1)return 3;
    if(width==8&&!strcmp(op,"or"))or8=id;
    if(width==8&&!strcmp(op,"xor"))xor8=id;
    auto stack=std::vector<bpf_insn>{I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,-1),I(BPF_ALU64|BPF_MOV|BPF_X,1,10),I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8)};
    test(std::string("stack_")+op+std::to_string(width),stack,id,{},true);
    auto code=symbol(cpu);code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,1,0));
    test(std::string("typed_")+op+std::to_string(width),code,id,{{cpuType,0,width/8,0}},true);
  }
  auto dest=[&](unsigned var,int off=0){auto code=symbol(var);code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,1,0));if(off)code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,off));return code;};
  test("missing_field_xor",dest(cpu),xor8,{},false);
  test("partial_pointer_xor",dest(rcu,pointerOffset),xor8,{{rcuType,pointerOffset,1,0}},false);
  test("unmarked_raw_xor",{I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,-1),I(BPF_ALU64|BPF_MOV|BPF_X,1,10),
      I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8)},xor8,{},false);
  test("missing_field",dest(cpu),or8,{},false);
  test("another_function_authority",dest(cpu),or8,{{cpuType,0,1,1}},false);
  test("scalar_destination",{I(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,7)},or8,{},false);
  test("readonly_scalar",dest(scalar),or8,{},false);
  test("outside_object",dest(cpu,80),or8,{{cpuType,80,1,0}},false);
  test("partial_pointer",dest(rcu,pointerOffset),or8,{{rcuType,pointerOffset,1,0}},false);
  test("wrong_payload",dest(cpu),or8,{{cpuType,0,1,0}},false,or8+1);
  // Privileged stock policy permits an indeterminate scalar byte, not a
  // fabricated pointer or an out-of-frame address. Compare plain BPF too.
  test("privileged_uninitialized_read",{I(BPF_ALU64|BPF_MOV|BPF_X,1,10),I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8)},or8,{},true);
  test("stock_uninitialized_read",{I(BPF_LDX|BPF_B|BPF_MEM,3,10,-8)},0,{},true);
  test("outside_stack",{I(BPF_ALU64|BPF_MOV|BPF_X,1,10),I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-513)},or8,{},false);
  test("scratch_native",{I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,-1),I(BPF_ALU64|BPF_MOV|BPF_X,1,10),
      I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8),I(BPF_ALU64|BPF_MOV|BPF_K,3,0,0,777)},or8,{},true);
  int local=btf__find_by_name_kind(native,"bpf_ebpfos_kop_local_or8",BTF_KIND_FUNC);if(local<1)return 3;
  test("scratch_native_local",{I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,-1),I(BPF_ALU64|BPF_MOV|BPF_X,1,10),
      I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8),I(BPF_ALU64|BPF_MOV|BPF_K,3,0,0,777)},local,{},true);
  printf("BITS_CONTROL cases=%u failures=%u annotations=0\n",cases,failures);
  btf__free(types);btf__free(native);return failures?1:0;
}
