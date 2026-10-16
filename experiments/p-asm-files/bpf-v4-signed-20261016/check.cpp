// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include "tools/componentizer/native_set/jit_readback.h"
struct input { signed char byte; unsigned char pad; short half; int word; };
extern "C" void native_family(const input *,long[3]);
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 if(!strcmp(argv[1],"--reject")) {
  std::vector<char> log(8<<20);LIBBPF_OPTS(bpf_object_open_opts,options,
      .kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file(argv[2],&options);if(libbpf_get_error(object))return 7;
  auto *program=bpf_object__next_program(object,nullptr);
  bpf_program__set_type(program,BPF_PROG_TYPE_SYSCALL);bpf_program__set_flags(program,BPF_F_SLEEPABLE);
  int error=bpf_object__load(object);std::ofstream(argv[3])<<log.data();
  bpf_object__close(object);if(!error)return 8;
  printf("SIGNED_LOAD unsafe_scalar_pointer_rejected=1\n");return 0;
 }
 std::vector<char> log(8<<20);bpf_object *objects[2];int programs[2],maps[2];
 for(unsigned arm=0;arm<2;++arm) {
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  objects[arm]=bpf_object__open_file(argv[arm+1],&options);if(libbpf_get_error(objects[arm]))return 3;
  auto *program=bpf_object__next_program(objects[arm],nullptr);
  bpf_program__set_type(program,BPF_PROG_TYPE_SYSCALL);bpf_program__set_flags(program,BPF_F_SLEEPABLE);
  int error=bpf_object__load(objects[arm]);std::string prefix=std::string(argv[3])+(arm?"-v4":"-v3");
  std::ofstream(prefix+".verifier")<<log.data();if(error)return 4;
  programs[arm]=bpf_program__fd(program);maps[arm]=bpf_map__fd(bpf_object__find_map_by_name(objects[arm],".bss"));
  if(maps[arm]<0 || ebpfos::native_set::readbackJit(programs[arm],prefix))return 5;
 }
 uint32_t seed=0x92fe71;unsigned cases=0;int32_t edges[]={0,-1,INT32_MIN,INT32_MAX,-2,1};
 for(unsigned i=0;i<65542;++i) {
  seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;
  input in={};in.byte=(signed char)i;in.half=(short)i;in.word=i<65536 ? (int32_t)seed:edges[i-65536];
  long expected[3];native_family(&in,expected);
  for(unsigned arm=0;arm<2;++arm) {
   LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=&in,.ctx_size_in=sizeof(in));
   int error=bpf_prog_test_run_opts(programs[arm],&run);long actual[3]={};unsigned key=0;
   if(error || run.retval || bpf_map_lookup_elem(maps[arm],&key,actual) || memcmp(expected,actual,sizeof(actual))) {
    fprintf(stderr,"mismatch case=%u arm=%u error=%d\n",i,arm,error);return 6;
   }
  }
  ++cases;
 }
 printf("SIGNED_LOAD cases=%u bpf_comparisons=%u signed_words=%u differences=0\n",cases,cases*2,cases*6);
 for(auto *object:objects)bpf_object__close(object);return 0;
}
