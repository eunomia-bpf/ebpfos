// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "strings.h"
static int program,map;
static int check(unsigned index, struct sample *sample)
{
 unsigned key=0;
 if(bpf_map_update_elem(map,&key,sample,BPF_ANY))return 1;
 LIBBPF_OPTS(bpf_test_run_opts,opts);
 if(bpf_prog_test_run_opts(program,&opts)||opts.retval||bpf_map_lookup_elem(map,&key,sample))return 2;
 for(unsigned row=0;row<3;row++)for(unsigned column=0;column<4;column++){
  unsigned length=8U<<column;
  int expected=0;
  for(unsigned i=0;i<length;i++){
   unsigned char a=sample->input[i],b=references[row][i];
   if(a!=b){expected=a<b?-1:1;break;}
   if(!a)break;
  }
  long long actual=sample->result[row*4+column];
  if(actual!=expected){fprintf(stderr,"case %u row %u size %u: %lld expected %d\n",index,row,length,actual,expected);return 3;}
  printf("%u,%u,%u,%lld\n",index,row,length,actual);
 }
 return 0;
}
int main(void)
{
 struct bpf_object *object=bpf_object__open_file("/strings.o",NULL);
 if(libbpf_get_error(object))return 10;
 if(bpf_object__load(object))return 11;
 program=bpf_program__fd(bpf_object__find_program_by_name(object,"string_test"));
 map=bpf_map__fd(bpf_object__find_map_by_name(object,"samples"));
 if(program<0||map<0)return 12;
 puts("index,reference,size,result");
 uint32_t state=0x913fea37;
 for(unsigned index=0;index<1024;index++){
  struct sample s={0};
  for(unsigned j=0;j<64;j++){state=1664525U*state+1013904223U;s.input[j]=state>>24;}
  switch(index%8){
   case 0:memset(s.input,0,64);break;
   case 1:memcpy(s.input,references[1],64);break;
   case 2:memcpy(s.input,references[2],64);break;
   case 3:memcpy(s.input,references[2],64);s.input[(index/8)%64]=0;break;
   case 4:memcpy(s.input,references[2],64);s.input[(index/8)%64]^=128;break;
   case 5:memset(s.input,255,64);break;
  }
  if(check(index,&s))return 13;
 }
 bpf_object__close(object);return 0;
}
