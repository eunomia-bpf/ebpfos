// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include "body.h"
int main(int argc,char **argv)
{
 if(argc!=2)return 10;int compiled=!strcmp(argv[1],"bpf"),program=-1,map=-1;
 struct bpf_object*object=0;
 if(compiled){
  object=bpf_object__open_file("/body.o",0);if(libbpf_get_error(object)||bpf_object__load(object))return 11;
  program=bpf_program__fd(bpf_object__find_program_by_name(object,"body_test"));map=bpf_map__fd(bpf_object__find_map_by_name(object,"samples"));if(program<0||map<0)return 12;
 }
 uint32_t random=0xd12b3f57;puts("index,depth,count,null_count");
 for(unsigned i=0;i<1024;i++){
  struct body_sample s={.depth=i%3};
  for(unsigned j=0;j<2;j++){
   random=1664525U*random+1013904223U;s.count[j]=random;
   s.named[j]=i%4==0?0:(random>>8);s.start[j]=i%8==0?0:random>>16;
  }
  if(compiled){unsigned zero=0;if(bpf_map_update_elem(map,&zero,&s,BPF_ANY))return 13;
   LIBBPF_OPTS(bpf_test_run_opts,opts);
   int rc=bpf_prog_test_run_opts(program,&opts);
   if(rc||opts.retval||bpf_map_lookup_elem(map,&zero,&s)){fprintf(stderr,"body case %u rc %d errno %d retval %u\n",i,rc,errno,opts.retval);return 14;}
  }else native_evaluate(&s);
  unsigned tail=s.depth==2,expected=s.depth?s.count[0]+(tail?s.count[1]:0):0;
  if(s.result[0]!=expected||s.result[3])return 15;
  printf("%u,%u,%u,%u\n",i,s.depth,s.result[0],s.result[3]);
 }
 if(object)bpf_object__close(object);return 0;
}
