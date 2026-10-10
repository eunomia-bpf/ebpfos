// SPDX-License-Identifier: GPL-2.0-only
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cerrno>
#include <vector>
#include "offsets.h"
#ifdef NATIVE
extern "C" int subtraction_control(void*);
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#endif
struct alignas(8) Packet { unsigned char initial[STATE_BYTES];int64_t sec,nsec;unsigned char result[STATE_BYTES]; };
template<typename T> void put(Packet &p,unsigned off,T value){memcpy(p.initial+off,&value,sizeof(value));}
int main(int argc,char **argv){
#ifndef NATIVE
  if(argc!=2)return 2;
  std::vector<char> log(8<<20);
  LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=4);
  auto *object=bpf_object__open_file(argv[1],&open);if(libbpf_get_error(object))return 3;
  int rc=bpf_object__load(object);std::ofstream(std::string(argv[1])+".verifier.log")<<log.data();
  printf("SUB_LOAD rc=%d\n",rc);if(rc)return 4;
  auto *program=bpf_object__find_program_by_name(object,"subtraction_control");if(!program)return 5;
#endif
  for(unsigned n=0;n<256;++n){
    Packet p={};uint32_t shift=(n%5)*6;
    uint64_t unit=uint64_t(1000000000)<<shift;
    put(p,MONO_SHIFT,shift);put(p,RAW_SHIFT,uint32_t(24-shift));
    put(p,MONO_SEC,uint64_t(100000+n));put(p,RAW_SEC,uint64_t(50000+3*n));
    put(p,MONO_NSEC,unit*(n%4)+unit/3);
    uint64_t rawunit=uint64_t(1000000000)<<(24-shift);
    put(p,RAW_NSEC,rawunit*((n/4)%4)+rawunit/5);
    p.sec=int64_t(n%7)-3;p.nsec=n%3==0?0:n%3==1?999999999:300000000;
    auto before=p;
#ifdef NATIVE
    if(subtraction_control(&p))return 6;
#else
    LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=&p,.ctx_size_in=sizeof(p));
    rc=bpf_prog_test_run_opts(bpf_program__fd(program),&run);
    if(rc || run.retval){printf("SUB_RUN_ERROR case=%u rc=%d errno=%d retval=%u\n",n,rc,errno,run.retval);return 6;}
#endif
    if(memcmp(p.initial,before.initial,STATE_BYTES) || p.sec!=before.sec || p.nsec!=before.nsec)return 7;
    printf("SUB case=%u output=",n);
    for(unsigned char byte:p.result)printf("%02x",byte);
    puts("");
  }
#ifndef NATIVE
  bpf_object__close(object);
#endif
  return 0;
}
