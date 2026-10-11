// SPDX-License-Identifier: GPL-2.0-only
// Same scalar packet interface in separate native and BPF guests.
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#ifdef NATIVE
extern "C" int __v_scalar_driver(void *);
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#endif
int main(int argc,char **argv){
 if(argc!=3)return 2;
#ifndef NATIVE
 std::vector<char> log(8<<20);LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=4);auto *obj=bpf_object__open_file(argv[1],&opts);if(libbpf_get_error(obj))return 3;int rc=bpf_object__load(obj);std::ofstream("/output/execute.verifier")<<log.data();printf("LOAD %d\n",rc);if(rc)return 4;auto *prog=bpf_object__find_program_by_name(obj,"__v_scalar_driver");if(!prog)return 5;
#endif
 FILE *f=fopen(argv[2],"rb");if(!f)return 6;unsigned cases=0;uint64_t data[6],before[6];
 while(fread(data,sizeof(data),1,f)==1){memcpy(before,data,sizeof(data));
#ifdef NATIVE
  if(__v_scalar_driver(data))return 7;
#else
  LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=data,.ctx_size_in=sizeof(data));rc=bpf_prog_test_run_opts(bpf_program__fd(prog),&run);if(rc||run.retval){printf("RUN_ERROR %u %d %u\n",cases,rc,run.retval);return 7;}
#endif
  if(memcmp(data,before,5*sizeof(uint64_t)))return 8;
  printf("SCALAR,%u,%llu,%llu\n",cases,(unsigned long long)before[0],(unsigned long long)data[5]);++cases;
 }
 if(ferror(f))return 9;printf("CASES %u\n",cases);return 0;
}
