// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <cstdio>
#include <cerrno>
#include <cstring>
#include <vector>
#include <fstream>
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 std::vector<char>log(8<<20);bpf_object_open_opts options={};options.sz=sizeof(options);
 options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
 auto*object=bpf_object__open_file(argv[1],&options);int rc=libbpf_get_error(object);if(rc)return 3;
 bpf_program*p;bpf_object__for_each_program(p,object)bpf_program__set_flags(p,BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT);
 rc=bpf_object__load(object);std::ofstream("/output/execute.verifier")<<log.data();if(rc){printf("LOAD_FAILED,%d\n",rc);return 4;}
 p=bpf_object__find_program_by_name(object,"fixture_run");if(!p)return 5;
 for(unsigned i=0;i<2048;++i) {
  unsigned input=i*2654435761U;uint64_t word=input;
  bpf_test_run_opts test={};test.sz=sizeof(test);test.ctx_in=&word;test.ctx_size_in=sizeof(word);
  rc=bpf_prog_test_run_opts(bpf_program__fd(p),&test);if(rc){printf("EXECUTION_FAILED,%u,%d\n",i,rc);return 8;}
  if(test.retval!=(input^120U)){printf("MISMATCH,%u,%u\n",i,test.retval);return 9;}
  printf("RESULT,%u,%u,%u\n",i,input,test.retval);
 }
 puts("COMPLETED,2048,errors,0");bpf_object__close(object);return 0;
}
