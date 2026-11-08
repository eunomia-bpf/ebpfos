// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#ifdef TRAMPOLINE_CHECK
#include <pthread.h>
#include <unistd.h>
#include <fcntl.h>
#include <string.h>
#include <errno.h>
#include "scalar_context_trampoline.h"
#endif
int main(int argc,char **argv)
{
#ifdef TRAMPOLINE_CHECK
 if(argc==2&&!strcmp(argv[1],"--trampoline"))return trampoline_check();
#endif
 char *log=calloc(1,8<<20);if(!log)return 2;
 puts("case,loaded,tier,verified_insns,observed,elapsed_ns");
 for(int i=1;i<argc;i++) {
  int number=atoi(argv[i]+6),rc;unsigned observed=0;
  struct bpf_object_open_opts opts={.sz=sizeof(opts),.kernel_log_buf=log,.kernel_log_size=8<<20,.kernel_log_level=2};
  struct bpf_prog_info info={};unsigned size=sizeof(info);struct timespec before,after;
  clock_gettime(CLOCK_MONOTONIC,&before);
  struct bpf_object *object=bpf_object__open_file(argv[i],&opts);
  rc=libbpf_get_error(object);
  if(!rc) {
   struct bpf_program *program=bpf_object__next_program(object,NULL);
   if(number==19)bpf_program__set_expected_attach_type(program,BPF_TRACE_REPLACE);
   if(number!=12)bpf_program__set_flags(program,bpf_program__flags(program)|BPF_F_EBPFOS_COMPONENT);
   rc=bpf_object__load(object);
   if(!rc) {
    if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&size))return 3;
    if(number<4 || number==16) {
     struct bpf_link *link=bpf_program__attach(program);if(libbpf_get_error(link))return 4;
     unsigned long a;unsigned b,c,d;FILE *file=fopen("/proc/scalar_context","r");if(!file)return 5;
     if(fscanf(file,"%lu %u %u %u",&a,&b,&c,&d)!=4)return 6;fclose(file);
     observed=number==1?b:number==2?c:number==3?d:a;
     bpf_link__destroy(link);
    }
   }
  }
  clock_gettime(CLOCK_MONOTONIC,&after);
  printf("%d,%d,%u,%u,%u,%lld\n",number,!rc,info.tier,info.verified_insns,observed,
    (long long)(after.tv_sec-before.tv_sec)*1000000000LL+after.tv_nsec-before.tv_nsec);fflush(stdout);
  char path[128];snprintf(path,sizeof(path),"/output/case-%d.verifier",number);FILE *file=fopen(path,"w");if(!file)return 7;fputs(log,file);fclose(file);
  if(!libbpf_get_error(object))bpf_object__close(object);log[0]=0;
 }
 free(log);return 0;
}
