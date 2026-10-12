// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <sched.h>
#include <fstream>
#include <string>
#include <vector>
#ifdef NATIVE_ORACLE
extern "C" uint32_t iter_div_u64_rem(uint64_t,uint32_t,uint64_t *);
#else
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "../../tools/componentizer/idioms/field_authority.h"
struct Fields {const btf *types=nullptr;ebpfos_field_authority *authority=nullptr;};
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long cookie) {
  auto *fields=reinterpret_cast<Fields *>(cookie);opts->prog_flags|=BPF_F_SLEEPABLE;
  return ebpfos_field_authority_prepare(fields->types,opts,fields->authority);
}
#endif
struct Sample {uint64_t n;uint32_t d,guard;uint64_t remainder,after;};
int main(int argc,char **argv) {
  unsigned errors=0;
#ifndef NATIVE_ORACLE
  if(argc!=3)return 2;Fields fields;
  if(ebpfos_field_authority_open(argv[2],&fields.authority))return 3;
  LIBBPF_OPTS(libbpf_prog_handler_opts,handler_opts,.cookie=reinterpret_cast<long>(&fields),.prog_prepare_load_fn=prepare);
  int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler_opts);
  if(handler<0)return 3;
  std::vector<char> log(8<<20);
  LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file(argv[1],&opts);
  if(!object||libbpf_get_error(object))return 4;
  fields.types=bpf_object__btf(object);int rc=bpf_object__load(object);
  std::ofstream("/output/source.verifier")<<log.data();if(rc)return 5;
  auto *program=bpf_object__find_program_by_name(object,"__wk_load_test");
  if(!program||bpf_object__next_map(object,nullptr))return 6;
  bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size)||!info.jited_prog_len)return 7;
  std::vector<bpf_func_info> functions(info.nr_func_info);std::vector<char> jit(info.jited_prog_len);
  info={};info.nr_func_info=functions.size();info.func_info=(uintptr_t)functions.data();
  info.func_info_rec_size=sizeof(bpf_func_info);info.jited_prog_len=jit.size();info.jited_prog_insns=(uintptr_t)jit.data();
  if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size))return 7;
  std::string encoded="__wk_btf_";for(unsigned char ch:std::string("iter_div_u64_rem")){char hex[3];snprintf(hex,sizeof(hex),"%02x",ch);encoded+=hex;}
  bool namedSource=false;
  for(auto f:functions){auto*t=btf__type_by_id(fields.types,f.type_id);if(t&&btf_is_func(t)){
#ifdef STATIC_DIAGNOSTIC
    bool linkage=btf_vlen(t)==BTF_FUNC_STATIC;
#else
    bool linkage=btf_vlen(t)==BTF_FUNC_GLOBAL;
#endif
    auto*n=btf__name_by_offset(fields.types,t->name_off);namedSource|=linkage&&(!strcmp(n,"iter_div_u64_rem")||encoded==n);
  }}
  if(!namedSource)return 8;
  std::ofstream machine("/output/source.jit",std::ios::binary);machine.write(jit.data(),jit.size());
#endif
  puts("cpu,case,dividend,divisor,quotient,remainder,input_guard,output_guard,errors");
  for(unsigned cpu=0;cpu<4;++cpu){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return 9;
    unsigned count=256+(cpu==0?2:0);
    for(unsigned n=0;n<count;++n){Sample io={};io.d=uint32_t(n*7919+cpu*313+1);uint64_t q=(n*13+cpu*59)%4096;io.n=q*io.d+(n*3)%io.d;
      if(n==0){io.d=1;io.n=0;}if(n==1){io.d=~0U;io.n=io.d-1;}if(n==2){io.d=~0U;io.n=io.d;}
      if(n==256){io.d=1;io.n=(1ULL<<32)+5;}if(n==257){io.d=~0U;io.n=~0ULL;}
      io.guard=0xa5a50000U^n;io.after=0x55aa0123456789abULL^cpu;io.remainder=0x55aa55aa55aa55aaULL;
      Sample input=io;uint32_t answer=0;
#ifdef NATIVE_ORACLE
      answer=iter_div_u64_rem(io.n,io.d,&io.remainder);
#else
      alignas(8) unsigned char frame[304]={};memcpy(frame+40,&io,sizeof(io));
      LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));
      errors+=bpf_prog_test_run_opts(bpf_program__fd(program),&run)!=0;answer=run.retval;memcpy(&io,frame+176,sizeof(io));
#endif
      errors+=answer!=uint32_t(input.n/input.d)||io.remainder!=input.n%input.d||io.n!=input.n||io.d!=input.d||io.guard!=input.guard||io.after!=input.after;
      printf("%u,%u,%llu,%u,%u,%llu,%u,%llu,%u\n",cpu,n,(unsigned long long)io.n,io.d,answer,(unsigned long long)io.remainder,io.guard,(unsigned long long)io.after,errors);
    }}
#ifndef NATIVE_ORACLE
  bpf_object__close(object);libbpf_unregister_prog_handler(handler);ebpfos_field_authority_close(fields.authority);
#endif
  return errors?10:0;
}
