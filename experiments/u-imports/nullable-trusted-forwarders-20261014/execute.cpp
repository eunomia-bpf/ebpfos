// SPDX-License-Identifier: GPL-2.0-only
#include <cstdio>
#include <cstdint>
#include <sys/stat.h>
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
 struct stat source{};if(stat("/proc/self/status",&source))return 2;
#ifndef NATIVE
 if(argc!=3 && argc!=4)return 2;FieldLoad fields;if(ebpfos_field_authority_open(argv[2],&fields.authority))return 3;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler);handler.cookie=reinterpret_cast<long>(&fields);handler.prog_prepare_load_fn=prepare_fields;
 int registered=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler);if(registered<0)return 3;
 rlimit limit{RLIM_INFINITY,RLIM_INFINITY};setrlimit(RLIMIT_MEMLOCK,&limit);
 std::vector<char> log(8<<20);bpf_object_open_opts open{};open.sz=sizeof(open);open.kernel_log_buf=log.data();open.kernel_log_size=log.size();open.kernel_log_level=2;
 auto *object=bpf_object__open_file(argv[1],&open);if(!object || libbpf_get_error(object))return 4;
 fields.types=bpf_object__btf(object);bpf_map *owned;
 bpf_object__for_each_map(owned,object)if(bpf_map__is_internal(owned))bpf_map__set_map_flags(owned,bpf_map__map_flags(owned)&~BPF_F_MMAPABLE);
 int loaded=bpf_object__load(object);std::ofstream("/output/execution.verifier")<<log.data();if(loaded)return 5;
 if(argc==4){puts("LOAD_ONLY_ADMITTED");bpf_object__close(object);ebpfos_field_authority_close(fields.authority);libbpf_unregister_prog_handler(registered);return 0;}
 auto *program=bpf_object__find_program_by_name(object,"nullable_entry");if(!program)return 6;
#endif
 for(uint32_t i=0;i<2048;++i) {
  uint64_t ctx[2]={(uint64_t(i)*0x9e3779b185ebca87ull)^(uint64_t(i)<<37),i&1};
  uint32_t expected=uint32_t(ctx[0]^(ctx[1] ? ((uint64_t(source.st_uid)<<32)^source.st_gid) : 0x51));uint32_t actual=expected;
#ifndef NATIVE
  LIBBPF_OPTS(bpf_test_run_opts,run);run.ctx_in=ctx;run.ctx_size_in=sizeof(ctx);if(bpf_prog_test_run_opts(bpf_program__fd(program),&run))return 8;actual=run.retval;
#endif
  printf("case=%u present=%llu input=%llu result=%u\n",i,(unsigned long long)ctx[1],(unsigned long long)ctx[0],actual);if(actual!=expected)return 9;
 }
#ifndef NATIVE
 bpf_object__close(object);ebpfos_field_authority_close(fields.authority);libbpf_unregister_prog_handler(registered);
#endif
 puts("NULLABLE_FORWARD_COMPLETE cases=2048");return 0;
}
