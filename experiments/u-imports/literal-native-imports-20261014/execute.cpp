// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <fstream>
struct Context {uint64_t left,right,result;};
int main(int argc,char**argv){
 if(argc!=2)return 2;std::vector<char>log(4<<20);bpf_object_open_opts o={};o.sz=sizeof(o);
 o.kernel_log_buf=log.data();o.kernel_log_size=log.size();o.kernel_log_level=2;
 auto*object=bpf_object__open_file(argv[1],&o);int rc=libbpf_get_error(object);
 if(!rc)rc=bpf_object__load(object);std::ofstream("/output/verifier.log")<<log.data();
 printf("LOAD,%d\n",rc);if(rc)return 3;
 auto*p=bpf_object__find_program_by_name(object,"literal_entry");if(!p)return 4;
 for(unsigned i=0;i<2048;++i){Context input={i*0xd1342543de82ef95ULL,~(i*0xa24baed4963ee407ULL),0},output={};
  bpf_test_run_opts t={};t.sz=sizeof(t);t.ctx_in=&input;t.ctx_size_in=sizeof(input);
  rc=bpf_prog_test_run_opts(bpf_program__fd(p),&t);if(rc||t.retval){printf("RUN_FAILED,%d,%u\n",rc,t.retval);return 5;}
  output=input;
  printf("RESULT,%u,%llu,%llu,%llu\n",i,(unsigned long long)output.left,(unsigned long long)output.right,(unsigned long long)output.result);
 }
 puts("COMPLETED,2048");bpf_object__close(object);return 0;
}
