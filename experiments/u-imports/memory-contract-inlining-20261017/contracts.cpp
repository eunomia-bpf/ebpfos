// SPDX-License-Identifier: GPL-2.0-only
// Load only: an invalid contract control is never executed.
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <cstdio>
#include <fstream>
#include <vector>
static int prepare(bpf_program *,bpf_prog_load_opts *options,long) {
 options->prog_flags|=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;return 0;
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);
 if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 3;
 puts("case,admitted,executed");
 for(int i=1;i<5;++i) {
  std::vector<char> log(4<<20);LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file(argv[i],&options);if(!object||libbpf_get_error(object))return 4;
  int rc=bpf_object__load(object);std::ofstream(std::string("/output/")+argv[i]+".verifier")<<log.data();
  printf("%s,%u,0\n",argv[i],rc==0);bpf_object__close(object);
 }
}
