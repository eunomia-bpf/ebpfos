// SPDX-License-Identifier: GPL-2.0-only
#include <cstdio>
#include <unistd.h>
#ifndef NATIVE
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/resource.h>
#include <vector>
#include <fstream>
#include "../../../tools/componentizer/idioms/field_authority.h"
struct FieldLoad {const btf *types=nullptr;ebpfos_field_authority *authority=nullptr;};
static int prepare_fields(bpf_program *,bpf_prog_load_opts *opts,long cookie) {
 auto *fields=reinterpret_cast<FieldLoad *>(cookie);opts->prog_flags|=BPF_F_SLEEPABLE;
 return ebpfos_field_authority_prepare(fields->types,opts,fields->authority);
}
#endif
int main(int argc,char **argv) {
#ifndef NATIVE
 if(argc!=3)return 2;
 FieldLoad fields;if(ebpfos_field_authority_open(argv[2],&fields.authority))return 3;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler);
 handler.cookie=reinterpret_cast<long>(&fields);handler.prog_prepare_load_fn=prepare_fields;
 int registered=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler);
 if(registered<0)return 3;
 rlimit limit{RLIM_INFINITY,RLIM_INFINITY};setrlimit(RLIMIT_MEMLOCK,&limit);
 std::vector<char> log(8<<20);bpf_object_open_opts options{};options.sz=sizeof(options);
 options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
 auto *object=bpf_object__open_file(argv[1],&options);
 if(!object || libbpf_get_error(object))return 4;
 fields.types=bpf_object__btf(object);bpf_map *owned;
 bpf_object__for_each_map(owned,object)if(bpf_map__is_internal(owned))
  bpf_map__set_map_flags(owned,bpf_map__map_flags(owned)&~BPF_F_MMAPABLE);
 int loaded=bpf_object__load(object);std::ofstream("/output/execution.verifier")<<log.data();
 if(loaded)return 5;
 auto *program=bpf_object__find_program_by_name(object,"task_scope");
 if(!program)return 6;
#endif
 for(unsigned i=0;i<2048;++i) {
  unsigned allowed;
#ifdef NATIVE
  // proc fd readlink calls the original ptrace_may_access(task,READ_FSCREDS).
  char destination[1024];auto length=readlink("/proc/self/fd/2",destination,sizeof(destination));
  if(length<0)return 7;allowed=1;
#else
  unsigned long ctx=0;LIBBPF_OPTS(bpf_test_run_opts,run);run.ctx_in=&ctx;run.ctx_size_in=sizeof(ctx);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run))return 8;allowed=run.retval;
#endif
  printf("case=%u allowed=%u\n",i,allowed);if(allowed!=1)return 9;
 }
#ifndef NATIVE
 bpf_object__close(object);ebpfos_field_authority_close(fields.authority);libbpf_unregister_prog_handler(registered);
#endif
 puts("SOURCE_TASK_COMPLETE cases=2048");return 0;
}
