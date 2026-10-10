// SPDX-License-Identifier: GPL-2.0-only
// Load diagnostics, and execution only of the private-object read case.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cerrno>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
static std::vector<char> logbuf(8<<20);
static bpf_insn op(unsigned char code,unsigned d,unsigned s,short off,int imm) {
  bpf_insn i={};i.code=code;i.dst_reg=d;i.src_reg=s;i.off=off;i.imm=imm;return i;
}
static int syscall_bpf(int cmd,bpf_attr &a) {return syscall(__NR_bpf,cmd,&a,sizeof(a));}
static void log(const std::string &name) {
  std::ofstream file(name+".verifier");file<<logbuf.data();
}
static int object(const char *path,const char *fieldpath,bool run) {
  LIBBPF_OPTS(bpf_object_open_opts, options,
    .kernel_log_buf=logbuf.data(),.kernel_log_size=logbuf.size(),.kernel_log_level=2);
  auto *obj=bpf_object__open_file(path,&options);
  int rc=libbpf_get_error(obj);
  std::vector<bpf_ebpfos_field_access> fields;
  std::ifstream input(fieldpath);bpf_ebpfos_field_access field={};
  while(input>>field.btf_id>>field.offset>>field.size)fields.push_back(field);
  bpf_program *program=nullptr;
  if(!rc) {
    program=bpf_object__next_program(obj,nullptr);
    bpf_program__set_type(program,static_cast<bpf_prog_type>(BPF_PROG_TYPE_NETFILTER+1));
    bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT);
    bpf_program__set_ebpfos_field_accesses(program,fields.data(),fields.size());
    rc=bpf_object__load(obj);
    // A libbpf fallback without function BTF does not test this model.
    if(!rc && bpf_object__btf_fd(obj)<0)rc=-ENODATA;
  }
  printf("CASE file=%s rc=%d errno=%d fields=%zu\n",path,rc,rc?errno:0,fields.size());log(path);
  if(!rc) {
    bpf_prog_info info={};unsigned size=sizeof(info);
    if(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size) && info.jited_prog_len) {
      std::vector<char> machine(info.jited_prog_len);
      info={};info.jited_prog_len=machine.size();info.jited_prog_insns=(__u64)machine.data();
      if(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size)) {
        std::ofstream file(std::string(path)+".jit",std::ios::binary);
        file.write(machine.data(),machine.size());
      }
    }
  }
  if(!rc && run)for(unsigned n=0;n<64;n++) {
    __u64 value=n;
    LIBBPF_OPTS(bpf_test_run_opts,opts,.ctx_in=&value,.ctx_size_in=sizeof(value));
    int err=bpf_prog_test_run_opts(bpf_program__fd(program),&opts);
    printf("BPF input=%u result=%u rc=%d\n",n,opts.retval,err);
    if(err)rc=err;
  }
  if(!libbpf_get_error(obj))bpf_object__close(obj);
  return rc;
}
static void calibrate(const btf *kernel) {
  int list=btf__find_by_name_kind(kernel,"list_head",BTF_KIND_STRUCT);
  if(list<=0){printf("CALIBRATION missing_list_type\n");return;}
  auto *types=btf__new_empty();
  int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int pointer=btf__add_ptr(types,0);
  int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",pointer);
  int function=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
  int btf_fd=btf__load_into_kernel(types);
  if(btf_fd<0){printf("CALIBRATION btf_error=%d\n",btf_fd);btf__free(types);return;}
  bpf_func_info info={0,static_cast<__u32>(function)};
  for(unsigned mode=0;mode<4;mode++) {
    // Context list is a valid private kernel fixture. The loaded next is
    // typed by actual vmlinux BTF, not a map or locally allocated BPF object.
    std::vector<bpf_insn> code={
      op(BPF_LDX|BPF_DW|BPF_MEM,2,1,16,0),
      op(BPF_LDX|BPF_DW|BPF_MEM,3,2,0,0)};
    if(mode==3)code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,7));
    code.push_back(op(BPF_STX|BPF_DW|BPF_MEM,3,2,8,0));
    code.push_back(op(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0));
    code.push_back(op(BPF_JMP|BPF_EXIT,0,0,0,0));
    bpf_ebpfos_field_access f={static_cast<__u32>(list),8,8,0};
    if(mode==2)f.offset=0;
    bpf_attr a={};a.prog_type=BPF_PROG_TYPE_NETFILTER+1;a.prog_flags=BPF_F_EBPFOS_COMPONENT;
    a.insns=(__u64)code.data();a.insn_cnt=code.size();a.license=(__u64)"GPL";
    a.prog_btf_fd=btf__fd(types);a.func_info=(__u64)&info;a.func_info_cnt=1;a.func_info_rec_size=sizeof(info);
    if(mode!=1){a.ebpfos_field_accesses=(__u64)&f;a.ebpfos_field_access_cnt=1;}
    a.log_buf=(__u64)logbuf.data();a.log_size=logbuf.size();a.log_level=2;
    memset(logbuf.data(),0,logbuf.size());int fd=syscall_bpf(BPF_PROG_LOAD,a);int error=errno;
    printf("CALIBRATION mode=%u admitted=%d errno=%d executed=0\n",mode,fd>=0,fd<0?error:0);
    log("calibration-"+std::to_string(mode));if(fd>=0)close(fd);
  }
  btf__free(types);
  int taskvar=btf__find_by_name_kind(kernel,"current_task",BTF_KIND_VAR);
  if(taskvar>0) {
    std::vector<bpf_insn> code={
      op(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,taskvar),op(0,0,0,0,0),
      op(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr),
      op(BPF_LDX|BPF_DW|BPF_MEM,1,0,0,0),
      op(BPF_LDX|BPF_W|BPF_MEM,0,1,0,0),op(BPF_JMP|BPF_EXIT,0,0,0,0)};
    bpf_attr a={};a.prog_type=BPF_PROG_TYPE_NETFILTER+1;a.prog_flags=BPF_F_EBPFOS_COMPONENT;
    a.insns=(__u64)code.data();a.insn_cnt=code.size();a.license=(__u64)"GPL";
    a.log_buf=(__u64)logbuf.data();a.log_size=logbuf.size();a.log_level=2;
    memset(logbuf.data(),0,logbuf.size());int fd=syscall_bpf(BPF_PROG_LOAD,a);int error=errno;
    printf("CALIBRATION current_task_slot admitted=%d errno=%d executed=0\n",fd>=0,fd<0?error:0);
    log("current-task-slot");if(fd>=0)close(fd);
  }
  for(auto *name:{"cpu_number","this_cpu_off"}) {
    int variable=btf__find_by_name_kind(kernel,name,BTF_KIND_VAR);
    if(variable<=0){printf("CALIBRATION scalar_slot=%s missing_BTF_VAR\n",name);continue;}
    int width=btf__resolve_size(kernel,btf__type_by_id(kernel,variable)->type);
    if(width!=4 && width!=8)continue;
    for(unsigned write=0;write<2;write++) {
      std::vector<bpf_insn> code={
        op(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,variable),op(0,0,0,0,0),
        op(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr)};
      if(write)code.push_back(op(BPF_ST|BPF_MEM|(width==4?BPF_W:BPF_DW),0,0,0,0));
      code.push_back(op(BPF_LDX|BPF_MEM|(width==4?BPF_W:BPF_DW),0,0,0,0));
      code.push_back(op(BPF_JMP|BPF_EXIT,0,0,0,0));
      bpf_attr a={};a.prog_type=BPF_PROG_TYPE_NETFILTER+1;a.prog_flags=BPF_F_EBPFOS_COMPONENT;
      a.insns=(__u64)code.data();a.insn_cnt=code.size();a.license=(__u64)"GPL";
      a.log_buf=(__u64)logbuf.data();a.log_size=logbuf.size();a.log_level=2;
      memset(logbuf.data(),0,logbuf.size());int fd=syscall_bpf(BPF_PROG_LOAD,a);int error=errno;
      printf("CALIBRATION scalar_slot=%s write=%u admitted=%d errno=%d executed=0\n",name,write,fd>=0,fd<0?error:0);
      log(std::string(name)+(write?"-write":"-read"));if(fd>=0)close(fd);
    }
  }
}
int main(int argc,char **argv) {
  if(argc==2 && std::string(argv[1])=="calibrate") {
    auto *kernel=btf__load_vmlinux_btf();if(libbpf_get_error(kernel))return 2;
    calibrate(kernel);btf__free(kernel);return 0;
  }
  if(argc!=4)return 2;
  object(argv[1],argv[2],std::string(argv[3])=="run");return 0;
}
