// SPDX-License-Identifier: GPL-2.0-only
// Focused execution and machine-code readback; no clock or activation.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstdarg>
#include <fstream>
#include <vector>
#include "tools/componentizer/native_set/jit_readback.h"
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long) {
  opts->prog_flags|=BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE;return 0;
}
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  libbpf_set_print([](libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);});
  LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);
  if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,(bpf_attach_type)0,&handler)<0)return 3;
  std::vector<char> log(16<<20);LIBBPF_OPTS(bpf_object_open_opts,options,
      .kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file(argv[1],&options);if(libbpf_get_error(object))return 4;
  int error=bpf_object__load(object);std::ofstream(std::string(argv[2])+".verifier")<<log.data();
  if(error){fprintf(stderr,"load=%d\n",error);return 5;}
  if(bpf_object__btf_fd(object)<0)return 8;
  int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));
  if(ebpfos::native_set::readbackJit(fd,argv[2]))return 6;
  unsigned cases=0;
  for(unsigned trial=0;trial<256;trial++)for(unsigned cpu:{0U,1U,2U,3U,0x7fffffffU,0xffffffffU}) {
    unsigned long context[2]={cpu,0};LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=context,.ctx_size_in=sizeof(context));
    error=bpf_prog_test_run_opts(fd,&run);
    if(error || run.retval!=unsigned(cpu>=4)){fprintf(stderr,"run=%d cpu=%u result=%u\n",error,cpu,run.retval);return 7;}
    ++cases;
  }
  printf("CPU_INSTANCE_BOUNDARY cases=%u valid=1024 null=512 errors=0 timings=0 activation=0\n",cases);
  bpf_object__close(object);return 0;
}
