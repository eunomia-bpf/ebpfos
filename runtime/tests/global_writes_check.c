// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

int main(int argc,char **argv)
{
 int safe=argc>1 && !strcmp(argv[1],"--safe");
 char *log=calloc(1,8<<20);
 if(!log)return 2;
 puts("case,loaded,tier,verified_insns,run_error,return_value,elapsed_ns");
 for(int i=1+safe;i<argc;i++) {
  int number=atoi(argv[i]+6),rc,run_error=-1;
  struct bpf_object_open_opts opts={.sz=sizeof(opts),.kernel_log_buf=log,
    .kernel_log_size=8<<20,.kernel_log_level=2};
  struct timespec before,after;
  struct bpf_prog_info info={};unsigned size=sizeof(info);
  struct bpf_test_run_opts run={.sz=sizeof(run)};
  clock_gettime(CLOCK_MONOTONIC,&before);
  struct bpf_object *object=bpf_object__open_file(argv[i],&opts);
  rc=libbpf_get_error(object);
  if(!rc) {
   struct bpf_program *program;
   bpf_object__for_each_program(program,object) {
    bpf_program__set_flags(program,bpf_program__flags(program)|
      (number==9?0:BPF_F_EBPFOS_COMPONENT));
    if(safe && bpf_program__set_safety_policy(program,BPF_POLICY_SAFE))return 4;
   }
   rc=bpf_object__load(object);
   if(!rc) {
    program=bpf_object__next_program(object,NULL);
    if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&size))return 3;
    if(info.safety_policy!=(safe?BPF_POLICY_SAFE:BPF_POLICY_LIVEPATCH))return 5;
    if((!safe && number<2) || number==10)run_error=bpf_prog_test_run_opts(bpf_program__fd(program),&run);
   }
  }
  clock_gettime(CLOCK_MONOTONIC,&after);
  printf("%d,%d,%u,%u,%d,%u,%lld\n",number,!rc,info.tier,info.verified_insns,
    run_error,run.retval,(long long)(after.tv_sec-before.tv_sec)*1000000000LL+after.tv_nsec-before.tv_nsec);
  fflush(stdout);
  char path[128];snprintf(path,sizeof(path),"/output/case-%d.verifier",number);
  FILE *file=fopen(path,"w");if(!file)return 2;fputs(log,file);fclose(file);
  if(!libbpf_get_error(object))bpf_object__close(object);
  log[0]=0;
 }
 free(log);return 0;
}
