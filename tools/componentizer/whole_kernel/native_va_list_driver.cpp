// SPDX-License-Identifier: GPL-2.0-only
#include "native_va_list_fixture.h"
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
extern "C" unsigned long native_va_oracle(unsigned, ...);
static __u32 stack_size;
static int prepare(struct bpf_program *program, struct bpf_prog_load_opts *opts, long) {
 if (!(bpf_program__flags(program)&BPF_F_TRUSTED_KERNEL))return 0;
 if(opts->func_info_cnt!=1)return -1;
 opts->trusted_stack_sizes=&stack_size;opts->trusted_stack_size_cnt=1;return 0;
}
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 stack_size=strtoul(argv[3],nullptr,10);
 libbpf_prog_handler_opts handler{};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;
 int registration=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler);
 if(registration<0)return 10;
 auto *object=bpf_object__open_file(argv[1],nullptr);
 if(libbpf_get_error(object))return 3;
 auto *program=bpf_object__find_program_by_name(object,"native_va_lists");
 if(!program)return 4;
 bpf_program__set_flags(program,BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT);
 std::vector<char> log(8<<20);
 bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
 int rc=bpf_object__load(object);
 auto *file=fopen((std::string(argv[2])+".normal").c_str(),"w");if(!file)return 5;
 fputs(log.data(),file);fclose(file);
 if(rc) {
  bpf_object__close(object);
  object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 3;
  program=bpf_object__find_program_by_name(object,"native_va_lists");if(!program)return 4;
  bpf_program__set_flags(program,BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL);
  log.assign(log.size(),0);
  bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
  rc=bpf_object__load(object);
  file=fopen((std::string(argv[2])+".trusted").c_str(),"w");if(!file)return 5;
  fputs(log.data(),file);fclose(file);if(rc)return 6;
 }
 unsigned errors=0;unsigned long random=0xd1b54a32d192ed03UL;
 for(unsigned i=0;i<4096;++i) {
  native_va_context actual{};actual.skip=i%8;
  for(auto &value:actual.values) {
   random^=random<<13;random^=random>>7;random^=random<<17;value=random;
  }
  auto *v=actual.values;
  unsigned long expected=native_va_oracle(actual.skip,v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8],v[9]);
  bpf_test_run_opts opts{};opts.sz=sizeof(opts);opts.ctx_in=&actual;opts.ctx_size_in=sizeof(actual);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&opts)||opts.retval)return 7;
  errors+=actual.sum!=expected;
 }
 bpf_prog_info info{};unsigned size=sizeof(info);
 if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&size))return 8;
 puts("comparisons,errors,tier");printf("4096,%u,%u\n",errors,info.tier);
 bpf_object__close(object);return errors?9:0;
}
