// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
extern "C" unsigned long long array_step(unsigned long long);
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 auto *object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 3;
 auto *program=bpf_object__find_program_by_name(object,"storage_array");if(!program)return 4;
 std::vector<char> log(4<<20);bpf_program__set_log_buf(program,log.data(),log.size());
 bpf_program__set_log_level(program,2);int rc=bpf_object__load(object);
 auto *file=fopen((std::string(argv[2])+"/array.verifier").c_str(),"w");if(!file)return 5;
 fputs(log.data(),file);fclose(file);if(rc)return 6;
 unsigned errors=0;
 for(unsigned i=0;i<4096;++i) {
  unsigned long x=i*0x9e3779b97f4a7c15UL,context[38]{};context[0]=x;
  auto expected=array_step(x);
  bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run)||run.retval)return 7;
  errors+=context[22]!=expected;
 }
 const char *tier=strstr(log.data(),"relies on verifier option")?"option":"ordinary";
 printf("program,comparisons,errors,tier\nstorage_array,4096,%u,%s\n",errors,tier);
 bpf_object__close(object);return errors?8:0;
}
