// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>
#include "state.h"
static char logs[4*1024*1024];
static struct bpf_object *load(unsigned variant)
{
 char path[64];snprintf(path,sizeof(path),"/arguments-%u.o",variant);
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=logs,.kernel_log_size=sizeof(logs),.kernel_log_level=1);
 memset(logs,0,sizeof(logs));struct bpf_object *object=bpf_object__open_file(path,&options);
 if(libbpf_get_error(object))return 0;
 int rc=bpf_object__load(object),error=errno;
 snprintf(path,sizeof(path),"/output/argument-types-%u.log",variant);
 FILE *output=fopen(path,"w");if(!output){bpf_object__close(object);return 0;}
 fputs(logs,output);if(fclose(output)){bpf_object__close(object);return 0;}
 if(variant){
  const char *message=variant==1?"expected an initialized iter_num":"must be a known constant";
  bpf_object__close(object);
  if(rc<0&&error==EINVAL&&strstr(logs,message))return (void*)1;
  fprintf(stderr,"wrong variant=%u rc=%d errno=%d\n%s\n",variant,rc,error,logs);return 0;
 }
 if(rc){fprintf(stderr,"right rc=%d errno=%d\n%s\n",rc,error,logs);bpf_object__close(object);return 0;}
 return object;
}
int main(void)
{
 if(!load(1)||!load(2))return 10;
 struct bpf_object *object=load(0);if(!object)return 11;
 int program=bpf_program__fd(bpf_object__find_program_by_name(object,"arguments"));
 int map=bpf_map__fd(bpf_object__find_map_by_name(object,"cases"));if(program<0||map<0)return 12;
 int payload_map=bpf_map__fd(bpf_object__find_map_by_name(object,"payloads"));
 unsigned payload_key=0;struct parameter_payload payload;
 for(unsigned i=0;i<16;i++)payload.bytes[i]=i;
 if(payload_map<0||bpf_map_update_elem(payload_map,&payload_key,&payload,0))return 14;
 puts("case,start,end,initialization,visits,sum,offset,slice,refusals");
 for(unsigned i=0;i<512;i++){
  struct parameter_case v={.offset=i%18};
  switch(i%8){
   case 0:v.start=i;v.end=i+i%65;break;
   case 1:v.start=-(int)i;v.end=v.start+i%65;break;
   case 2:v.start=v.end=INT_MIN;break;
   case 3:v.start=4;v.end=3;break;
   case 4:v.start=-1;v.end=8388609;break;
   case 5:v.start=INT_MIN;v.end=INT_MIN+(int)(i%65);break;
   case 6:v.start=INT_MAX-(int)(i%65);v.end=INT_MAX;break;
   default:v.start=-32;v.end=32;break;
  }
  struct parameter_case expected=v;
  long long length=(long long)v.end-v.start;
  expected.initialization=length<0?-EINVAL:length>8388608?-E2BIG:0;
  if(!expected.initialization){
   expected.visits=length;for(long long n=v.start;n<v.end;n++)expected.sum+=n;
  }
  expected.slice=v.offset<=8?8+2*v.offset:0;
  unsigned key=0;LIBBPF_OPTS(bpf_test_run_opts,opts);
  if(bpf_map_update_elem(map,&key,&v,0)||bpf_prog_test_run_opts(program,&opts)||opts.retval||
     bpf_map_lookup_elem(map,&key,&v)||memcmp(&v,&expected,sizeof(v))){
   fprintf(stderr,"case=%u errno=%d result=%u start=%d end=%d init=%d/%d visits=%u/%u sum=%lld/%lld slice=%u/%u\n",i,errno,opts.retval,v.start,v.end,v.initialization,expected.initialization,v.visits,expected.visits,v.sum,expected.sum,v.slice,expected.slice);return 13;
  }
  printf("%u,%d,%d,%d,%u,%lld,%u,%u,2\n",i,v.start,v.end,v.initialization,v.visits,v.sum,v.offset,v.slice);
 }
 bpf_object__close(object);return 0;
}
