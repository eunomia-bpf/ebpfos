// SPDX-License-Identifier: GPL-2.0-only
// Private per-CPU storage only; rejected controls are never executed.
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cerrno>
#include <fstream>
#include <vector>
#include <string>
#include <sched.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <asm/prctl.h>
#ifndef NATIVE_ORACLE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,int off=0,int imm=0) {
  bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=off;i.imm=imm;return i;
}
#else
extern "C" unsigned store_operand(void *,unsigned long);
#endif
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  unsigned failures=0;
#ifndef NATIVE_ORACLE
  auto *native=btf__load_vmlinux_btf();if(libbpf_get_error(native))return 3;
  int layout=btf__find_by_name_kind(native,"ebpfos_percpu_store_sample",BTF_KIND_STRUCT);
  int area=btf__find_by_name_kind(native,"ebpfos_percpu_store_sample",BTF_KIND_VAR);
  if(layout<1||area<1||btf__type_by_id(native,layout)->size!=32)return 4;
  auto *object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 5;
  auto *body=bpf_object__find_program_by_name(object,"store_operand");if(!body)return 6;
  std::vector<int> programs,maps;
  for(const char *name:{"static","trusted","untrusted","missing","other","null","scalar","selected","pointer_value"}) {
    int map=bpf_map_create(BPF_MAP_TYPE_ARRAY,"store_io",4,40,1,nullptr);if(map<0)return 7;
    bool global=strcmp(name,"static")!=0;
    auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
    int word=btf__add_int(types,"unsigned long",8,0);
    int record=btf__add_struct(types,"ebpfos_percpu_store_sample",32);
    int pointer=btf__add_ptr(types,btf__add_type_tag(types,"percpu",record));
    int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",btf__add_ptr(types,0));
    int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
    proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"template",pointer);btf__add_func_param(types,"seed",word);
    int function=btf__add_func(types,"store_operand",global?BTF_FUNC_GLOBAL:BTF_FUNC_STATIC,proto);
    if(global)btf__add_decl_tag(types,!strcmp(name,"untrusted")?"arg:untrusted":"arg:trusted",function,0);
    int other=0;
    if(!strcmp(name,"other")) {proto=btf__add_func_proto(types,integer);other=btf__add_func(types,"other",BTF_FUNC_GLOBAL,proto);}
    if(btf__load_into_kernel(types)<0)return 8;
    std::vector<bpf_insn> code={I(BPF_LD|BPF_DW|BPF_IMM,7,BPF_PSEUDO_MAP_VALUE,0,map),I(0),
        I(BPF_LDX|BPF_DW|BPF_MEM,3,7),I(BPF_ALU64|BPF_MOV|BPF_X,2,3),
        I(BPF_ALU64|BPF_ADD|BPF_K,2,0,0,1),I(BPF_STX|BPF_DW|BPF_MEM,7,2),
        I(BPF_LD|BPF_DW|BPF_IMM,1,0,0,int(0xc79e7b1d)),I(0,0,0,0,int(0x91e10da5)),
        I(BPF_ALU64|BPF_MUL|BPF_X,2,1)};
    for(auto pair:std::vector<std::pair<unsigned,uint64_t>>{{0,0},{1,~0ULL},{2,0x8000000000000000ULL},{3,0x7fffffffULL}}) {
      code.push_back(I(BPF_JMP|BPF_JNE|BPF_K,3,0,2,pair.first));
      code.push_back(I(BPF_LD|BPF_DW|BPF_IMM,2,0,0,unsigned(pair.second)));
      code.push_back(I(0,0,0,0,unsigned(pair.second>>32)));
    }
    code.push_back(I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,area));code.push_back(I(0));
    if(!strcmp(name,"null"))code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,1));
    if(!strcmp(name,"scalar"))code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,7));
    if(!strcmp(name,"selected")) {
      code.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));
      code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,1,0));code.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,2,7));
    }
    if(!strcmp(name,"pointer_value"))code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,2,1));
    unsigned call=code.size();code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));
    code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,8,0));
    code.push_back(I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,area));code.push_back(I(0));
    code.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));
    for(auto pair:std::vector<std::pair<unsigned,unsigned>>{{0,BPF_DW},{8,BPF_B},{9,BPF_B},{10,BPF_H},{12,BPF_W},{16,BPF_DW},{24,BPF_DW}}) {
      code.push_back(I(BPF_LDX|pair.second|BPF_MEM,1,0,pair.first));
      code.push_back(I(BPF_STX|pair.second|BPF_MEM,7,1,pair.first+8));
    }
    if(other)code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));
    code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,0,8));code.push_back(I(BPF_JMP|BPF_EXIT));
    unsigned start=code.size();code[call].imm=start-call-1;
    code.insert(code.end(),bpf_program__insns(body),bpf_program__insns(body)+bpf_program__insn_cnt(body));
    unsigned otherstart=code.size();
    if(other) {code[start-3].imm=otherstart-(start-3)-1;code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));}
    bpf_func_info info[]={{0,(unsigned)entry},{start,(unsigned)function},{otherstart,(unsigned)other}};
    std::vector<bpf_ebpfos_field_access> fields;
    if(strcmp(name,"missing"))for(auto pair:std::vector<std::pair<unsigned,unsigned>>{{0,8},{8,1},{9,1},{10,2},{12,4},{16,8},{24,8}})
      fields.push_back({(unsigned)layout,pair.first,pair.second,other?2u:1u});
    std::vector<char> log(4<<20);bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
    a.insns=(uintptr_t)code.data();a.insn_cnt=code.size();a.license=(uintptr_t)"GPL";
    a.prog_btf_fd=btf__fd(types);a.func_info=(uintptr_t)info;a.func_info_cnt=other?3:2;a.func_info_rec_size=sizeof(info[0]);
    a.log_buf=(uintptr_t)log.data();a.log_size=log.size();a.log_level=2;
    a.ebpfos_field_accesses=fields.empty()?0:(uintptr_t)fields.data();a.ebpfos_field_access_cnt=fields.size();
    int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));bool valid=!strcmp(name,"static")||!strcmp(name,"trusted");
    std::ofstream(std::string("/output/")+name+".verifier")<<log.data();
    printf("CONTROL %s admitted=%d errno=%d\n",name,fd>=0,fd<0?errno:0);failures+=(fd>=0)!=valid;
    if(fd>=0&&valid) {programs.push_back(fd);maps.push_back(map);}
    else {if(fd>=0)close(fd);close(map);}
    btf__free(types);
  }
  if(failures||programs.size()!=2)return 9;
#else
  alignas(8) static unsigned char original[32]={};
  alignas(8) unsigned char selected[32]={};
  if(syscall(SYS_arch_prctl,ARCH_SET_GS,uintptr_t(selected)-uintptr_t(original)))return 3;
#endif
  std::ofstream effects("/output/effects.csv");effects<<"cpu,case,contract,return,errors,bytes\n";
  for(unsigned cpu=0;cpu<4;++cpu) {
    cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return 10;
    for(unsigned n=0;n<256;++n)for(unsigned contract=0;contract<2;++contract) {
      unsigned index=cpu*256+n;
      uint64_t seed=index<4?std::vector<uint64_t>{0,~0ULL,0x8000000000000000ULL,0x7fffffffULL}[index]:
          0x91e10da5c79e7b1dULL*(index+1);
      unsigned answer;unsigned char bytes[32];
#ifdef NATIVE_ORACLE
      answer=store_operand(original,seed);memcpy(bytes,selected,32);
#else
      uint32_t key=0;uint64_t data[5]={};
      LIBBPF_OPTS(bpf_test_run_opts,opts);if(bpf_prog_test_run_opts(programs[contract],&opts))return 12;
      answer=opts.retval;if(bpf_map_lookup_elem(maps[contract],&key,data))return 13;memcpy(bytes,data+1,32);
#endif
      unsigned char expected[32]={};memcpy(expected,&seed,8);expected[8]=255;expected[9]=seed>>8;
      uint16_t half=seed;uint32_t word=~seed;uint64_t full=seed^0x55,after=0xffffffff80000000ULL;
#ifdef NARROW_ARITHMETIC_CONTROL
      expected[8]=seed;
      half+=uint16_t(seed>>16)+1;
#endif
      memcpy(expected+10,&half,2);memcpy(expected+12,&word,4);memcpy(expected+16,&full,8);memcpy(expected+24,&after,8);
      unsigned expectedAnswer=unsigned(seed)^unsigned(seed>>32);
#ifdef NARROW_ARITHMETIC_CONTROL
      expectedAnswer^=(expected[8]==0)^(unsigned(half>>15)<<1);
#endif
      failures+=memcmp(bytes,expected,32)!=0;failures+=answer!=expectedAnswer;
      effects<<cpu<<','<<n<<','<<contract<<','<<answer<<','<<failures<<',';
      for(auto byte:bytes) {char hex[3];snprintf(hex,sizeof(hex),"%02x",byte);effects<<hex;}effects<<'\n';
    }
  }
#ifndef NATIVE_ORACLE
  for(int fd:programs)close(fd);for(int fd:maps)close(fd);bpf_object__close(object);btf__free(native);
#endif
  printf("EFFECTS records=2048 errors=%u\n",failures);return failures?14:0;
}
