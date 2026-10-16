// SPDX-License-Identifier: GPL-2.0-only
#include "tools/componentizer/native_set/jit_readback.h"
#include <bpf/libbpf.h>
#include <fstream>
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long) {
 opts->prog_flags|=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;return 0;
}
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);
 if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,(bpf_attach_type)0,&handler)<0)return 3;
 std::vector<char> log(8<<20);
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 auto *object=bpf_object__open_file(argv[1],&options);if(libbpf_get_error(object))return 4;
 int error=bpf_object__load(object);std::ofstream(std::string(argv[2])+".verifier")<<log.data();
 if(error){fprintf(stderr,"load=%d\n",error);return 5;}
 int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));
 error=ebpfos::native_set::readbackJit(fd,argv[2]);if(error)return 6;
 unsigned long context[38]={};
 LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=context,.ctx_size_in=sizeof(context));
 error=bpf_prog_test_run_opts(fd,&run);
 printf("load,0\nrun,%d\nretval,%u\nexpected,4\n",error,run.retval);
 bpf_object__close(object);return error || run.retval!=4;
}
