// SPDX-License-Identifier: GPL-2.0-only
#include "jit_readback.h"
#include <bpf/libbpf.h>
#include <sched.h>
#include <fstream>
#include <vector>
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long){opts->prog_flags|=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;return 0;}
int main(int argc,char **argv) {
  if(argc!=3)return 2;cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(0,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))return 3;
  LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);
  if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,(bpf_attach_type)0,&handler)<0)return 4;
  std::vector<char> log(16<<20);LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file(argv[1],&options);if(libbpf_get_error(object))return 5;
  int error=bpf_object__load(object);std::ofstream(std::string(argv[2])+".verifier")<<log.data();if(error){fprintf(stderr,"load=%d\n",error);return 6;}
  int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));int readback=ebpfos::native_set::readbackJit(fd,argv[2]);
  std::ofstream(std::string(argv[2])+".readback")<<readback<<'\n';
  std::ofstream data(std::string(argv[2])+".timings.csv");data<<"trial,count,enabled,elapsed_ns,value\n";
  // Warm each loaded copy before collecting paired, alternating trials.
  for(unsigned count:{0U,1U,64U,1024U,4096U})for(unsigned trial=0;trial<41;++trial)for(unsigned which=0;which<2;++which){
    unsigned enabled=which^(trial&1);unsigned long context[38]={count,enabled};
    LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=context,.ctx_size_in=sizeof(context));error=bpf_prog_test_run_opts(fd,&run);
    if(error || run.retval){fprintf(stderr,"run=%d retval=%u\n",error,run.retval);return 7;}
    if(trial>=10)data<<trial-10<<','<<count<<','<<enabled<<','<<context[22]<<','<<context[23]<<'\n';
  }
  bpf_object__close(object);return 0;
}
