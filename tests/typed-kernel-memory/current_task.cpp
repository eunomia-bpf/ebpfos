// SPDX-License-Identifier: GPL-2.0-only
// Read-only current-task KOperation control; stock syscall program type.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sys/resource.h>
#include <cerrno>
#include <cstdio>
#include <fstream>
#include <vector>

int main(int argc,char **argv) {
  if(argc!=2)return 2;
  std::vector<char> log(8<<20);
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),
    .kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file(argv[1],&options);
  if(libbpf_get_error(object))return 2;
  auto *program=bpf_object__next_program(object,nullptr);
  bpf_program__set_type(program,BPF_PROG_TYPE_SYSCALL);
  bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE);
  int rc=bpf_object__load(object);
  if(!rc && bpf_object__btf_fd(object)<0)rc=-ENODATA;
  printf("LOAD rc=%d errno=%d btf_retained=%d\n",rc,errno,bpf_object__btf_fd(object)>=0);
  std::ofstream("current-task.verifier")<<log.data();
  if(rc){bpf_object__close(object);return 1;}
  bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size) || !info.jited_prog_len)return 2;
  std::vector<char> machine(info.jited_prog_len);
  info={};info.jited_prog_len=machine.size();info.jited_prog_insns=(__u64)machine.data();
  if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size))return 2;
  std::ofstream jit("current-task.jit",std::ios::binary);jit.write(machine.data(),machine.size());jit.close();
  for(int nice:{0,1,5,10,19}) {
    int set=setpriority(PRIO_PROCESS,0,nice);
    int actual=getpriority(PRIO_PROCESS,0);
    LIBBPF_OPTS(bpf_test_run_opts,opts);
    int run=bpf_prog_test_run_opts(bpf_program__fd(program),&opts);
    printf("BPF nice=%d result=%u rc=%d set=%d\n",actual,opts.retval,run,set);
    if(run || set || opts.retval!=unsigned(20+actual))rc=1;
  }
  bpf_object__close(object);return rc;
}
