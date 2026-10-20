// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
extern uint64_t int_pow(uint64_t,unsigned);
struct math_case {uint64_t base;uint32_t exponent,padding;uint64_t result;};
static struct bpf_object *object;
static int program=-1,map=-1;
static int test(unsigned index,uint64_t base,unsigned exponent,int compiled)
{
 uint64_t result;
 if(!compiled)result=int_pow(base,exponent);
 else{
  unsigned key=0;struct math_case value={base,exponent,0,0};
  if(bpf_map_update_elem(map,&key,&value,BPF_ANY))return 1;
  LIBBPF_OPTS(bpf_test_run_opts,opts);if(bpf_prog_test_run_opts(program,&opts)||opts.retval||bpf_map_lookup_elem(map,&key,&value))return 2;
  result=value.result;
 }
 printf("%u,%llu,%u,%llu\n",index,(unsigned long long)base,exponent,(unsigned long long)result);return 0;
}
int main(int argc,char **argv)
{
 if(argc!=2||(strcmp(argv[1],"native")&&strcmp(argv[1],"bpf")))return 10;int compiled=!strcmp(argv[1],"bpf");
 if(compiled){
  object=bpf_object__open_file("/math-probe.o",NULL);if(libbpf_get_error(object))return 11;
  if(bpf_object__load(object))return 12;
  program=bpf_program__fd(bpf_object__find_program_by_name(object,"math_probe"));map=bpf_map__fd(bpf_object__find_map_by_name(object,"cases"));if(program<0||map<0)return 13;
 }
 puts("index,base,exponent,result");unsigned index=0;uint64_t bases[]={0,1,2,UINT64_MAX,UINT64_C(0x8000000000000000)};unsigned exponents[]={0,1,2,31,32,UINT32_MAX};
 for(unsigned b=0;b<5;b++)for(unsigned e=0;e<6;e++)if(test(index++,bases[b],exponents[e],compiled))return 14;
 uint64_t random=UINT64_C(0x52544d415448504f);
 for(unsigned i=0;i<1024;i++){random^=random<<13;random^=random>>7;random^=random<<17;if(test(index++,random,(unsigned)(random>>32),compiled))return 15;}
 if(object)bpf_object__close(object);return 0;
}
