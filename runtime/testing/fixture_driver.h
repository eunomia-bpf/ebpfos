// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Private scalar-record differentials through tools/rt.py run. This client
// supplies no Linux-entry, publication or per-call timing evidence. Records
// expose a 32-bit seed and result; the caller prints every observed byte.
#include <cstdint>
#include <cstdio>
#ifdef EBPFOS_COMPILED_FIXTURE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <memory>
#endif
namespace ebpfos::testing {
template<class Record,class Oracle,class Print>
int fixtureCases(int argc,char **argv,unsigned cases,Oracle oracle,Print print) {
#ifdef EBPFOS_COMPILED_FIXTURE
  if(argc!=2)return 2;
  if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,
      static_cast<bpf_attach_type>(0),nullptr)<0)return 2;
  static char verifier[2*1024*1024];
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_level=2);
  auto *opened=bpf_object__open_file(argv[1],&options);
  if(libbpf_get_error(opened))return 3;
  std::unique_ptr<bpf_object,decltype(&bpf_object__close)> object(opened,bpf_object__close);
  bpf_program *program;
  bpf_object__for_each_program(program,opened) {
    bpf_program__set_flags(program,BPF_F_SLEEPABLE);
    bpf_program__set_log_buf(program,verifier,sizeof(verifier));
  }
  int result=bpf_object__load(opened);
  FILE *log=fopen("/output/verifier.log","w");
  if(log){fputs(verifier,log);fclose(log);}
  if(result)return 4;
  auto *map=bpf_object__find_map_by_name(opened,".bss");
  program=bpf_object__find_program_by_name(opened,"entry");
  if(!map || !program || bpf_map__value_size(map)!=sizeof(Record))return 5;
  int memory=bpf_map__fd(map),entry=bpf_program__fd(program);unsigned key=0;
#endif
  std::uint32_t seed=2166136261U;
  for(unsigned index=0;index<cases;++index) {
    seed=seed*1664525U+1013904223U;Record value={};value.seed=seed;
#ifdef EBPFOS_COMPILED_FIXTURE
    if(bpf_map_update_elem(memory,&key,&value,BPF_ANY))return 6;
    LIBBPF_OPTS(bpf_test_run_opts,run);
    if(bpf_prog_test_run_opts(entry,&run))return 7;
    if(bpf_map_lookup_elem(memory,&key,&value) || run.retval!=value.result)return 8;
#else
    oracle(value);
#endif
    print(index,value);
  }
  return 0;
}
} // namespace ebpfos::testing
