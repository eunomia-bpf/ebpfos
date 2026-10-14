// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#ifdef NATIVE
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#else
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <fstream>
#include <vector>
#include "../../../tools/componentizer/idioms/field_authority.h"
struct Fields{const btf *types;ebpfos_field_authority *authority;};
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long cookie){auto *fields=reinterpret_cast<Fields *>(cookie);opts->prog_flags|=BPF_F_SLEEPABLE;return ebpfos_field_authority_prepare(fields->types,opts,fields->authority);}
#endif
struct Context{uint32_t input,result;};
int main(int argc,char **argv){
#ifdef NATIVE
 int descriptor=open("/dev/u_guarded_oracle",O_RDONLY);if(descriptor<0)return 2;
#else
 if(argc!=3)return 2;Fields fields{};if(ebpfos_field_authority_open(argv[2],&fields.authority))return 3;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler);handler.cookie=reinterpret_cast<long>(&fields);handler.prog_prepare_load_fn=prepare;
 int registration=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler);if(registration<0)return 3;
 std::vector<char>log(8<<20);LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 auto *object=bpf_object__open_file(argv[1],&options);if(!object||libbpf_get_error(object))return 4;
 fields.types=bpf_object__btf(object);bpf_map *map;bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map))bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE);
 int rc=bpf_object__load(object);std::ofstream("/output/verifier")<<log.data();printf("LOAD,%d\n",rc);if(rc)return 5;
 auto *program=bpf_object__find_program_by_name(object,"guarded_entry");if(!program)return 6;
#endif
 for(unsigned i=0;i<2048;i++){Context context={i*0x9e3779b9U,0};
#ifdef NATIVE
  if(ioctl(descriptor,1,&context))return 7;
#else
  LIBBPF_OPTS(bpf_test_run_opts,run);run.ctx_in=&context;run.ctx_size_in=sizeof(context);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run))return 7;context.result=run.retval;
#endif
  printf("RESULT,%u,%u,%u\n",i,context.input,context.result);
 }
 puts("COMPLETED,2048");return 0;
}
