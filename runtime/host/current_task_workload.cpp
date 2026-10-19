// SPDX-License-Identifier: GPL-2.0-only
// One family comparison, driven by the shared runtime workload interface.
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <cstdio>
static int prepare(bpf_program *,bpf_prog_load_opts *options,long) {
 options->prog_flags|=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
 return 0;
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 libbpf_prog_handler_opts handler={};handler.sz=sizeof(handler);
 handler.prog_prepare_load_fn=prepare;
 int registered=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,(bpf_attach_type)0,&handler);
 if(registered<0)return 3;
 bpf_object *object=bpf_object__open_file(argv[1],nullptr);
 if(libbpf_get_error(object))return 4;
 if(bpf_object__load(object))return 5;
 bpf_program *program=bpf_object__find_program_by_name(object,"compare_current");
 unsigned calls=0,different=0,nulls=0;
 for(unsigned i=0;i<4096;++i) {
  bpf_test_run_opts run={};run.sz=sizeof(run);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run))return 6;
  ++calls;different+=run.retval==3;nulls+=run.retval==1 || run.retval==2;
  if(run.retval>3)return 7;
 }
 FILE *log=std::fopen("/output/current-task-observations.csv","a");
 if(!log)return 8;
 std::fprintf(log,"%u,%u,%u\n",calls,different,nulls);std::fclose(log);
 bpf_object__close(object);libbpf_unregister_prog_handler(registered);
 if(different || nulls)return 9;
 std::puts("current-task-family,4096,0-different,0-null");return 0;
}
