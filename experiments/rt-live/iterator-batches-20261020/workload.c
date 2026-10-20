// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
struct sample {int start,end,result;unsigned count;long long sum;};
static int program,map;
static int check(unsigned index,int start,int end)
{
 unsigned key=0;struct sample sample={.start=start,.end=end};
 if(bpf_map_update_elem(map,&key,&sample,BPF_ANY))return 1;
 LIBBPF_OPTS(bpf_test_run_opts,opts);
 if(bpf_prog_test_run_opts(program,&opts)||opts.retval||bpf_map_lookup_elem(map,&key,&sample))return 2;
 long long length=(long long)end-start;
 int error=start>end?-EINVAL:length>8*1024*1024?-E2BIG:0;
 unsigned count=error?0:(unsigned)length;
 long long sum=error?0:((long long)start+end-1)*count/2;
 if(sample.result!=error||sample.count!=count||sample.sum!=sum){
  fprintf(stderr,"case %u: %d:%d result=%d/%d count=%u/%u sum=%lld/%lld\n",
          index,start,end,sample.result,error,sample.count,count,sample.sum,sum);return 3;
 }
 printf("%u,%d,%d,%d,%u,%lld\n",index,start,end,sample.result,sample.count,sample.sum);return 0;
}
int main(void)
{
 struct bpf_object *object=bpf_object__open_file("/iterator.o",NULL);
 if(libbpf_get_error(object))return 10;
 if(bpf_object__load(object))return 11;
 program=bpf_program__fd(bpf_object__find_program_by_name(object,"iterator_test"));
 map=bpf_map__fd(bpf_object__find_map_by_name(object,"samples"));
 if(program<0||map<0)return 12;
 int bounds[][2]={{0,0},{0,1},{-17,19},{32,-32},{0,8388609},
                 {INT_MIN,INT_MIN+4},{INT_MAX-4,INT_MAX},{INT_MIN,INT_MAX}};
 puts("index,start,end,result,count,sum");unsigned index=0;
 for(unsigned repeat=0;repeat<64;repeat++){
  for(unsigned i=0;i<sizeof(bounds)/sizeof(bounds[0]);i++)
   if(check(index++,bounds[i][0],bounds[i][1]))return 13;
  for(int i=-32;i<32;i++)if(check(index++,i*7919,i*7919+i+32))return 14;
 }
 bpf_object__close(object);return 0;
}
