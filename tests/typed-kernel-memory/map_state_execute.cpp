// SPDX-License-Identifier: GPL-2.0-only
// Native Linux and component guests execute the same private-global source.
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <vector>
#include <sched.h>
#ifdef NATIVE_ORACLE
extern "C" unsigned store_test(void *);
#else
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "../../tools/componentizer/idioms/field_authority.h"
struct Fields { const btf *types; ebpfos_field_authority *table; };
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long cookie) {
  auto *f=reinterpret_cast<Fields *>(cookie);
  opts->prog_flags|=BPF_F_SLEEPABLE;
  return ebpfos_field_authority_prepare(f->types,opts,f->table);
}
#endif
int main(int argc,char **argv) {
#ifndef NATIVE_ORACLE
  if(argc!=3)return 2;
  Fields f={};if(ebpfos_field_authority_open(argv[2],&f.table))return 3;
  LIBBPF_OPTS(libbpf_prog_handler_opts,handler_opts,.cookie=reinterpret_cast<long>(&f),.prog_prepare_load_fn=prepare);
  int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler_opts);
  if(handler<0)return 4;
  std::vector<char> log(8<<20);
  LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file(argv[1],&opts);
  if(!object||libbpf_get_error(object))return 5;
  f.types=bpf_object__btf(object);
  unsigned maps=0;bpf_map *map;
  bpf_object__for_each_map(map,object) {
    if(!bpf_map__is_internal(map))return 6;
    if(bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE))return 7;
    ++maps;
  }
  if(maps!=3)return 8;
  int rc=bpf_object__load(object);
  std::ofstream("/output/source.verifier")<<log.data();
  if(rc)return 9;
  auto *program=bpf_object__find_program_by_name(object,"__wk_load_test");
  if(!program)return 10;
  bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size))return 11;
  std::vector<bpf_func_info> functions(info.nr_func_info);
  info={};info.nr_func_info=functions.size();info.func_info=(uintptr_t)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);
  if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size))return 11;
  bool global=false;
  for(auto &function:functions) {
    auto *t=btf__type_by_id(f.types,function.type_id);
    if(t&&btf_is_func(t)&&btf_vlen(t)==BTF_FUNC_GLOBAL&&
       !strcmp(btf__name_by_offset(f.types,t->name_off),"__wk_btf_73746f72655f74657374"))global=true;
  }
  if(!global)return 12;
#endif
  uint64_t state=0x12345,accumulated=0;unsigned errors=0;
  puts("cpu,case,return,errors,object_bytes");
  for(unsigned cpu=0;cpu<4;++cpu) {
    cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(cpu,&affinity);
    if(sched_setaffinity(0,sizeof(affinity),&affinity))return 13;
    for(unsigned n=0;n<256;++n) {
      alignas(8) uint64_t io[8];auto *bytes=reinterpret_cast<unsigned char *>(io);
      for(unsigned j=0;j<64;++j)bytes[j]=j*17+n*13+cpu*19;
      uint64_t expected[4];memcpy(expected,io,32);
      state=state*17+io[0];accumulated+=io[0]^state;
      expected[0]=state;expected[2]=17;expected[3]=accumulated;
      unsigned answer;
#ifdef NATIVE_ORACLE
      answer=store_test(io);
#else
      alignas(8) unsigned char frame[304]={};memcpy(frame+40,io,64);
      LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));
      if(bpf_prog_test_run_opts(bpf_program__fd(program),&run))return 14;
      answer=run.retval;memcpy(io,frame+176,64);
#endif
      errors+=memcmp(io+4,expected,32)!=0;errors+=answer!=unsigned(state+accumulated);
      printf("%u,%u,%u,%u,",cpu,n,answer,errors);
      for(unsigned j=0;j<64;++j)printf("%02x",bytes[j]);putchar('\n');
    }
  }
#ifndef NATIVE_ORACLE
  bpf_object__close(object);libbpf_unregister_prog_handler(handler);ebpfos_field_authority_close(f.table);
#endif
  return errors?15:0;
}
