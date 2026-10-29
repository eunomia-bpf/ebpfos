// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <string>
#include <vector>
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 std::puts("program,load_rc,comparisons,errors");
 for(unsigned n=0;n<3;++n) {
  auto path=std::string(argv[1])+"/"+std::to_string(n)+".o";
  bpf_object *object=bpf_object__open_file(path.c_str(),nullptr);
  if(libbpf_get_error(object))return 3;
  bpf_program *program=bpf_object__next_program(object,nullptr);
  if(!program)return 4;
  std::vector<char> log(1<<20);
  bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
  int rc=bpf_object__load(object);unsigned comparisons=0,errors=0;
  auto output=std::string(argv[2])+"/"+std::to_string(n)+".verifier";
  FILE *file=std::fopen(output.c_str(),"w");if(!file)return 5;
  std::fputs(log.data(),file);std::fclose(file);
  if(!rc)for(unsigned i=0;i<512;++i) {
   unsigned long x=i*0x9e3779b97f4a7c15UL,context[38]{};context[0]=x;
   bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
   if(bpf_prog_test_run_opts(bpf_program__fd(program),&run)||run.retval)return 6;
   errors+=context[22]!=x*(2*n+3)+n+1;++comparisons;
  }
  std::printf("queued%u,%d,%u,%u\n",n,rc,comparisons,errors);std::fflush(stdout);
  bpf_object__close(object);if(rc||errors)return 7;
 }
 return 0;
}
