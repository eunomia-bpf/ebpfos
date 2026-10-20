// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
struct sample {uint32_t from,to,maxsec,alias,mult,shift;};
extern void clocks_calc_mult_shift(uint32_t *,uint32_t *,uint32_t,uint32_t,uint32_t);
static int program,map,compiled;
static int check(unsigned index,uint32_t from,uint32_t to,uint32_t maxsec)
{
 for(unsigned alias=0;alias<2;alias++){
  struct sample s={from,to,maxsec,alias,0,0};
  if(compiled){
   unsigned key=0;if(bpf_map_update_elem(map,&key,&s,BPF_ANY))return 1;
   LIBBPF_OPTS(bpf_test_run_opts,opts);
   if(bpf_prog_test_run_opts(program,&opts)||opts.retval||bpf_map_lookup_elem(map,&key,&s))return 2;
  }else clocks_calc_mult_shift(&s.mult,alias?&s.mult:&s.shift,from,to,maxsec);
  printf("%u,%u,%u,%u,%u,%u,%u\n",index,from,to,maxsec,alias,s.mult,s.shift);
 }
 return 0;
}
int main(int argc,char **argv)
{
 if(argc!=2||(strcmp(argv[1],"native")&&strcmp(argv[1],"bpf")))return 10;
 compiled=!strcmp(argv[1],"bpf");struct bpf_object *object=NULL;
 if(compiled){
  object=bpf_object__open_file("/clock-probe.o",NULL);if(libbpf_get_error(object))return 11;
  if(bpf_object__load(object))return 12;
  program=bpf_program__fd(bpf_object__find_program_by_name(object,"clock_test"));
  map=bpf_map__fd(bpf_object__find_map_by_name(object,"samples"));if(program<0||map<0)return 13;
 }
 uint32_t corners[][3]={{1,0,0},{1,1,1},{1,UINT32_MAX,UINT32_MAX},
  {UINT32_MAX,1,UINT32_MAX},{UINT32_MAX,UINT32_MAX,UINT32_MAX},
  {1000000000,24000000,600},{24000000,1000000000,600},{3000000,1000000000,1200}};
 puts("index,from,to,maxsec,alias,mult,shift");unsigned index=0;
 for(unsigned i=0;i<sizeof(corners)/sizeof(corners[0]);i++)
  if(check(index++,corners[i][0],corners[i][1],corners[i][2]))return 14;
 uint64_t random=UINT64_C(0x5254434c4f434b53);
 for(unsigned i=0;i<1016;i++){
  random^=random<<13;random^=random>>7;random^=random<<17;
  if(check(index++,(uint32_t)random|1,(uint32_t)(random>>32),(uint32_t)(random>>11)))return 15;
 }
 if(object)bpf_object__close(object);return 0;
}
