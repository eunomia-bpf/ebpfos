// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/resource.h>
struct trial { unsigned length,exhausted; unsigned long repetitions,result,duration; };
int main(int argc,char **argv) {
 if(argc!=2)return 2;struct rlimit limit={RLIM_INFINITY,RLIM_INFINITY};setrlimit(RLIMIT_MEMLOCK,&limit);
 puts("copy,trial,length,arm,total_ns,invocations,result,exhausted");
 for(unsigned copy=0;copy<3;copy++) {
  static char log[8*1024*1024];LIBBPF_OPTS(bpf_object_open_opts,open_options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=1);
  struct bpf_object *object=bpf_object__open_file(argv[1],&open_options);if(libbpf_get_error(object))return 3;
  struct bpf_program *candidate;bpf_object__for_each_program(candidate,object)
   {bpf_program__set_type(candidate,BPF_PROG_TYPE_SYSCALL);bpf_program__set_flags(candidate,BPF_F_SLEEPABLE);}
  if(bpf_object__load(object)){fputs(log,stderr);return 4;}
  struct bpf_program *before=bpf_object__find_program_by_name(object,"before_entry"),*after=bpf_object__find_program_by_name(object,"after_entry");
  struct bpf_map *map;int bss=-1;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss"))bss=bpf_map__fd(map);
  if(!before||!after||bss<0)return 5;
  unsigned lengths[]={16,32,64,128};
  for(unsigned l=0;l<4;l++)for(unsigned trial=0;trial<7;trial++) {
   unsigned long reference=0;
   for(unsigned side=0;side<2;side++) {
    unsigned arm=side^(trial&1);struct bpf_program *program=arm?after:before;
    unsigned key=0;struct trial state={.length=lengths[l],.repetitions=256};
    if(bpf_map_update_elem(bss,&key,&state,BPF_ANY))return 10;
    LIBBPF_OPTS(bpf_test_run_opts,options);
    if(bpf_prog_test_run_opts(bpf_program__fd(program),&options))return 6;
    if(bpf_map_lookup_elem(bss,&key,&state))return 7;
    printf("%u,%u,%u,%s,%lu,%lu,%lu,%u\n",copy,trial,lengths[l],arm?"after":"before",state.duration,state.repetitions,state.result,state.exhausted);
    if(state.exhausted)return 8;if(options.retval)return 11;if(side&&reference!=state.result)return 9;reference=state.result;
   }
  }
  bpf_object__close(object);
 }
 return 0;
}
