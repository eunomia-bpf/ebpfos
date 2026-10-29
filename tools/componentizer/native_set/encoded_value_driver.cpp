// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
extern "C" int encoded_step(unsigned);
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 auto *object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 3;
 auto *program=bpf_object__find_program_by_name(object,"encoded_values");if(!program)return 4;
 std::vector<char> log(4<<20);bpf_program__set_log_buf(program,log.data(),log.size());
 bpf_program__set_log_level(program,2);
 int rc=bpf_object__load(object);
 auto *file=fopen((std::string(argv[2])+"/encoded.verifier").c_str(),"w");if(!file)return 5;
 fputs(log.data(),file);fclose(file);if(rc)return 6;
 unsigned comparisons=0,errors=0;
 for(unsigned i=0;i<4096;++i) {
  unsigned x=i*2654435761u;unsigned long context[38]{};context[0]=x;
  int expected=encoded_step(x);
  bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run)||run.retval)return 7;
  errors+=context[22]!=(unsigned long)(long)expected;++comparisons;
 }
 const char *tier="ordinary";
 if(strstr(log.data(),"relies on verifier option"))tier="option";
 printf("program,comparisons,errors,tier\nencoded_values,%u,%u,%s\n",comparisons,errors,tier);
 bpf_object__close(object);return errors?8:0;
}
