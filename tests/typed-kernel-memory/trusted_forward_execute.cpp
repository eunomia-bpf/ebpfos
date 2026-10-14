// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <sys/stat.h>
#ifndef NATIVE
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/resource.h>
#include <vector>
#include <fstream>
#include "../../tools/componentizer/idioms/field_authority.h"
struct FieldLoad {const btf *types=nullptr;ebpfos_field_authority *authority=nullptr;};
static int prepare_fields(bpf_program *,bpf_prog_load_opts *opts,long cookie) {
 auto *fields=reinterpret_cast<FieldLoad *>(cookie);
 opts->prog_flags|=BPF_F_SLEEPABLE;
 return ebpfos_field_authority_prepare(fields->types,opts,fields->authority);
}
#endif
int main(int argc,char **argv) {
  struct stat source{};
  if(stat("/proc/self/status",&source))return 2;
#ifndef NATIVE
  if(argc!=3)return 3;
  FieldLoad fields;
  if(ebpfos_field_authority_open(argv[2],&fields.authority))return 3;
  LIBBPF_OPTS(libbpf_prog_handler_opts,handler_options);
  handler_options.cookie=reinterpret_cast<long>(&fields);handler_options.prog_prepare_load_fn=prepare_fields;
  int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler_options);
  if(handler<0)return 3;
  rlimit limit{RLIM_INFINITY,RLIM_INFINITY};setrlimit(RLIMIT_MEMLOCK,&limit);
  std::vector<char> log(8<<20);
  bpf_object_open_opts options{};options.sz=sizeof(options);
  options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
  auto *object=bpf_object__open_file(argv[1],&options);
  if(!object || libbpf_get_error(object))return 4;
  fields.types=bpf_object__btf(object);
  bpf_map *owned;
  bpf_object__for_each_map(owned,object)
    if(bpf_map__is_internal(owned))bpf_map__set_map_flags(owned,bpf_map__map_flags(owned)&~BPF_F_MMAPABLE);
  int loaded=bpf_object__load(object);
  std::ofstream("/output/execution.verifier")<<log.data();
  if(loaded)return 5;
  auto *program=bpf_object__find_program_by_name(object,"trusted_entry");
  if(!program)return 6;
#endif
  for(uint32_t i=0;i<2048;++i) {
    uint64_t word=(uint64_t(i)*0x9e3779b185ebca87ull)^(uint64_t(i)<<37);
    uint32_t expected=uint32_t(word^(uint64_t(source.st_uid)<<32)^source.st_gid);
    uint32_t actual=expected;
#ifndef NATIVE
    LIBBPF_OPTS(bpf_test_run_opts,options);
    options.ctx_in=&word;options.ctx_size_in=sizeof(word);
    int rc=bpf_prog_test_run_opts(bpf_program__fd(program),&options);
    if(rc){printf("TEST_RUN_FAILED rc=%d\n",rc);return 8;}
    actual=options.retval;
#endif
    printf("case=%u uid=%u gid=%u input=%llu result=%u\n",i,unsigned(source.st_uid),unsigned(source.st_gid),(unsigned long long)word,actual);
    if(actual!=expected)return 9;
  }
#ifndef NATIVE
  bpf_object__close(object);
  ebpfos_field_authority_close(fields.authority);
  libbpf_unregister_prog_handler(handler);
#endif
  puts("TRUSTED_FORWARD_COMPLETE cases=2048");return 0;
}
