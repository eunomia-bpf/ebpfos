// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <string>
#include <vector>
struct Runtime {unsigned long input,reserved[21],value,shifted,source;};
static int run(int fd,Runtime &context)
{
 bpf_test_run_opts opts{};opts.sz=sizeof(opts);opts.ctx_in=&context;opts.ctx_size_in=sizeof(context);
 return bpf_prog_test_run_opts(fd,&opts)||opts.retval;
}
int main(int argc,char **argv)
{
 if(argc!=4)return 2;
 auto *native=bpf_object__open_file(argv[1],nullptr);
 auto *compiled=bpf_object__open_file(argv[2],nullptr);
 if(libbpf_get_error(native)||libbpf_get_error(compiled))return 3;
 std::vector<char> log(8<<20);
 auto *candidate=bpf_object__find_program_by_name(compiled,"runtime_candidate");
 auto *oracle=bpf_object__find_program_by_name(native,"runtime_oracle");
 auto *change=bpf_object__find_program_by_name(native,"runtime_change");
 if(!candidate||!oracle||!change)return 4;
 bpf_program__set_log_buf(candidate,log.data(),log.size());bpf_program__set_log_level(candidate,2);
 int rc=bpf_object__load(native);if(!rc)rc=bpf_object__load(compiled);
 auto *file=fopen((std::string(argv[3])+"/runtime.verifier").c_str(),"w");if(!file)return 5;
 fputs(log.data(),file);fclose(file);if(rc)return 6;
 unsigned errors=0,controls=0;
 for(unsigned i=0;i<4096;++i) {
  Runtime source{};source.input=0x13579bdf2468ace0UL^(i+1);source.reserved[0]=i&31;
  if(run(bpf_program__fd(change),source))return 7;
  controls+=source.source==source.input;
  Runtime expected{},actual{};expected.input=actual.input=i*0x9e3779b9U;
  if(run(bpf_program__fd(oracle),expected)||run(bpf_program__fd(candidate),actual))return 8;
  errors+=actual.value!=expected.value||actual.shifted!=expected.shifted||
      expected.value!=0x13579bdf2468ace0UL||expected.shifted!=((unsigned)expected.input>>5);
 }
 printf("program,comparisons,errors,mutable_source_controls\nruntime_candidate,4096,%u,%u\n",errors,controls);
 bpf_object__close(compiled);bpf_object__close(native);return errors||controls!=4096?9:0;
}
