// SPDX-License-Identifier: GPL-2.0-only
// Correct-BTF global contracts around actual compiler-emitted GS operations.
// Only admitted reads execute. Writer and negative controls are load-only.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <sched.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <asm/prctl.h>
#include <vector>
#include <fstream>
#include <string>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <linux/bpf.h>
#ifdef NATIVE_ORACLE
extern "C" unsigned read_cpu(void *);
#endif
static unsigned field(const btf *types,unsigned id,const char *name) {
  auto *t=btf__type_by_id(types,id);
  for(unsigned n=0;n<btf_vlen(t);++n)
    if(!strcmp(btf__name_by_offset(types,btf_members(t)[n].name_off),name))
      return btf_member_bit_offset(t,n)/8;
  return ~0u;
}
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,int off=0,int imm=0) {
  bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=off;i.imm=imm;return i;
}
int main(int argc,char **argv) {
  if(argc==3&&!strcmp(argv[1],"describe")) {
    auto *types=btf__parse(argv[2],nullptr);if(libbpf_get_error(types))return 2;
    int id=btf__find_by_name_kind(types,"__percpu_layout",BTF_KIND_STRUCT);
    if(id<1)return 2;
    printf("%u %u\n",field(types,id,"cpu_number"),btf__type_by_id(types,id)->size);
    btf__free(types);return 0;
  }
  if(argc!=4)return 2;
  unsigned offset=strtoul(argv[2],nullptr,0),size=strtoul(argv[3],nullptr,0);
  if(offset>size||4>size-offset)return 3;
  std::vector<int> readfds;
#ifdef NATIVE_ORACLE
  static char original[1<<20];std::vector<char> selected(size);
  if(size>sizeof(original))return 3;
  uintptr_t delta=uintptr_t(selected.data())-uintptr_t(original);
  if(syscall(SYS_arch_prctl,ARCH_SET_GS,delta))return 4;
#else
  auto *native=btf__load_vmlinux_btf();if(libbpf_get_error(native))return 4;
  int layout=btf__find_by_name_kind(native,"__percpu_layout",BTF_KIND_STRUCT);
  int area=btf__find_by_name_kind(native,"__percpu_area",BTF_KIND_VAR);
  if(layout<1||area<1||offset!=field(native,layout,"cpu_number")||
      size!=btf__type_by_id(native,layout)->size)return 5;
  auto *object=bpf_object__open_file(argv[1],nullptr);
  if(libbpf_get_error(object))return 6;
  unsigned failures=0;
  for(const char *name:{"read", "update", "missing_field", "other_global_field",
                        "null_argument", "selected_argument", "untrusted_argument",
                        "global_read", "global_update", "global_missing_field",
                        "global_other_field", "incompatible_pointee", "template_dereference",
                        "scalar_argument", "offset_argument", "global_chain"}) {
    bool writer=!strcmp(name,"update")||!strcmp(name,"missing_field")||
        !strcmp(name,"other_global_field")||!strcmp(name,"global_update")||
        !strcmp(name,"global_missing_field")||!strcmp(name,"global_other_field");
    bool other=!strcmp(name,"other_global_field")||!strcmp(name,"global_other_field");
    bool untrusted=!strcmp(name,"untrusted_argument"),chain=!strcmp(name,"global_chain");
    bool global=!strcmp(name,"null_argument")||!strcmp(name,"selected_argument")||
        untrusted||!strncmp(name,"global_",7)||!strcmp(name,"incompatible_pointee")||
        !strcmp(name,"template_dereference")||!strcmp(name,"scalar_argument")||
        !strcmp(name,"offset_argument");
    auto *p=bpf_object__find_program_by_name(object,writer?"update_cpu":"read_cpu");
    if(!p)return 7;
    auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
    int record=btf__add_struct(types,!strcmp(name,"incompatible_pointee")?"task_struct":"__percpu_layout",
        !strcmp(name,"incompatible_pointee")?btf__type_by_id(native,
          btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT))->size:size);
    int pointer=btf__add_ptr(types,btf__add_type_tag(types,"percpu",record));
    int voidptr=btf__add_ptr(types,0),proto=btf__add_func_proto(types,integer);
    btf__add_func_param(types,"ctx",voidptr);
    int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
    proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"template",pointer);
    int function=btf__add_func(types,"operation",global?BTF_FUNC_GLOBAL:BTF_FUNC_STATIC,proto);
    if(global)btf__add_decl_tag(types,untrusted?"arg:untrusted":"arg:trusted",function,0);
    int otherfn=0;
    if(other) {proto=btf__add_func_proto(types,integer);otherfn=btf__add_func(types,"other",BTF_FUNC_GLOBAL,proto);}
    if(chain) {
      proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"template",pointer);
      otherfn=btf__add_func(types,"second",BTF_FUNC_GLOBAL,proto);
      btf__add_decl_tag(types,"arg:trusted",otherfn,0);
    }
    if(btf__load_into_kernel(types)<0)return 8;
    std::vector<bpf_insn> code={I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,area),I(0)};
    if(!strcmp(name,"null_argument"))code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,1));
    if(!strcmp(name,"scalar_argument"))code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,1,0,0,7));
    if(!strcmp(name,"offset_argument"))code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,8));
    if(!strcmp(name,"selected_argument")) {
      code.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));
      code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,1,0));
    }
    code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,other?2:1));
    if(other)code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));
    code.push_back(I(BPF_JMP|BPF_EXIT));
    unsigned start=code.size();
    unsigned secondstart=0;
    if(chain) {
      code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1));
      code.push_back(I(BPF_JMP|BPF_EXIT));secondstart=code.size();
    }
    if(!strcmp(name,"template_dereference")) {
      code.push_back(I(BPF_LDX|BPF_W|BPF_MEM,0,1));code.push_back(I(BPF_JMP|BPF_EXIT));
    } else {
      auto *body=bpf_program__insns(p);code.insert(code.end(),body,body+bpf_program__insn_cnt(p));
    }
    unsigned otherstart=code.size();
    if(other) {
      // The entry calls this separately after operation, retaining both globals.
      code[start-2].imm=otherstart-(start-2)-1;
      code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
    }
    bpf_func_info info[]={{0,(unsigned)entry},{start,(unsigned)function},{chain?secondstart:otherstart,(unsigned)otherfn}};
    std::vector<bpf_ebpfos_field_access> fields;
    if(writer&&strcmp(name,"missing_field")&&strcmp(name,"global_missing_field"))
      fields.push_back({(unsigned)layout,offset,4,other?2u:1u});
    std::vector<char> log(4<<20);bpf_attr a={};a.prog_type=BPF_PROG_TYPE_SYSCALL;
    a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
    a.insns=(uintptr_t)code.data();a.insn_cnt=code.size();a.license=(uintptr_t)"GPL";
    a.prog_btf_fd=btf__fd(types);a.func_info=(uintptr_t)info;a.func_info_cnt=other||chain?3:2;
    a.func_info_rec_size=sizeof(info[0]);a.log_buf=(uintptr_t)log.data();a.log_size=log.size();a.log_level=2;
    a.ebpfos_field_accesses=fields.empty()?0:(uintptr_t)fields.data();a.ebpfos_field_access_cnt=fields.size();
    int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));int error=fd<0?errno:0;
    std::ofstream(std::string("/output/")+name+".verifier")<<log.data();
    bool execute=!strcmp(name,"read")||!strcmp(name,"global_read")||chain;
    printf("OPERAND case=%s admitted=%d errno=%d executed=%d global=%d\n",name,fd>=0,error,execute&&fd>=0,global);
    bool valid=!strcmp(name,"read")||!strcmp(name,"update")||
        !strcmp(name,"global_read")||!strcmp(name,"global_update")||chain;
    failures+=(fd>=0)!=valid;
    if(fd>=0) {
      bpf_prog_info pi={};unsigned bytes=sizeof(pi);
      if(!bpf_obj_get_info_by_fd(fd,&pi,&bytes)&&pi.jited_prog_len) {
        std::vector<char> machine(pi.jited_prog_len);pi={};pi.jited_prog_len=machine.size();
        pi.jited_prog_insns=(uintptr_t)machine.data();
        if(!bpf_obj_get_info_by_fd(fd,&pi,&bytes)) {
          std::ofstream f(std::string("/output/")+name+".jit",std::ios::binary);
          f.write(machine.data(),machine.size());
        }
      }
    }
    if(execute&&fd>=0)readfds.push_back(fd);else if(fd>=0)close(fd);
    btf__free(types);
  }
  printf("OPERAND_COMPLETE cases=16 failures=%u\n",failures);
  if(failures||readfds.size()!=3)return 9;
  bpf_object__close(object);btf__free(native);
#endif
  std::ofstream effects("/output/effects.csv");effects<<"cpu,case,contract,result\n";
  unsigned errors=0;
  for(unsigned cpu=0;cpu<4;++cpu) {
    cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);
    if(sched_setaffinity(0,sizeof(mask),&mask))return 10;
#ifdef NATIVE_ORACLE
    memcpy(selected.data()+offset,&cpu,4);
#endif
    for(unsigned n=0;n<256;++n) {
      for(unsigned contract=0;contract<3;++contract) {
        unsigned result=0;
#ifdef NATIVE_ORACLE
        result=read_cpu(original);
#else
        LIBBPF_OPTS(bpf_test_run_opts,opts);
        errors+=bpf_prog_test_run_opts(readfds[contract],&opts)!=0;
        result=opts.retval;
#endif
        errors+=result!=cpu;
        effects<<cpu<<','<<n<<','<<contract<<','<<result<<'\n';
      }
    }
  }
  printf("EFFECTS cases=3072 errors=%u\n",errors);
  for(int fd:readfds)close(fd);
  return errors?11:0;
}
