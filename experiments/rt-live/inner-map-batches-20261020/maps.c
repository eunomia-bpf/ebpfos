// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>
static int call(enum bpf_cmd op,union bpf_attr*a){return syscall(SYS_bpf,op,a,sizeof(*a));}
static int create(unsigned type,unsigned value,unsigned entries,unsigned flags,int inner)
{union bpf_attr a={.map_type=type,.key_size=4,.value_size=value,.max_entries=entries,.map_flags=flags,.inner_map_fd=inner};return call(BPF_MAP_CREATE,&a);}
static int lookup(int fd,unsigned key,void*value)
{union bpf_attr a={.map_fd=fd,.key=(uintptr_t)&key,.value=(uintptr_t)value};return call(BPF_MAP_LOOKUP_ELEM,&a);}
static int update(int fd,unsigned key,void*value)
{union bpf_attr a={.map_fd=fd,.key=(uintptr_t)&key,.value=(uintptr_t)value};return call(BPF_MAP_UPDATE_ELEM,&a);}
static int info(int fd,struct bpf_map_info*out)
{union bpf_attr a={.info={.bpf_fd=fd,.info_len=sizeof(*out),.info=(uintptr_t)out}};return call(BPF_OBJ_GET_INFO_BY_FD,&a);}
int main(void)
{
 puts("case,class,variant,template_flags,type,value,entries,flags,errno,roundtrip");
 for(unsigned i=0;i<144;i++){
  unsigned group=i>=96,variant=group?(i-96)%4:(i/2)%6,template_flags=group?0:(i%2?BPF_F_INNER_MAP:0);
  unsigned base_type=group?BPF_MAP_TYPE_PERF_EVENT_ARRAY:BPF_MAP_TYPE_ARRAY,base_value=group?4:8;
  unsigned type=base_type,value=base_value,entries=4,flags=template_flags;int expected=0;
  if(!group){
   if(variant==1||variant==5){entries=variant==1?8:1;if(!template_flags)expected=EINVAL;}
   if(variant==2){value=16;expected=EINVAL;}
   if(variant==3){type=BPF_MAP_TYPE_PERCPU_ARRAY;flags=0;expected=EINVAL;}
   if(variant==4){flags^=BPF_F_INNER_MAP;expected=EINVAL;}
  }else{
   if(variant==1)entries=2;
   if(variant==2){type=BPF_MAP_TYPE_ARRAY;expected=EINVAL;}
   if(variant==3){flags=BPF_F_PRESERVE_ELEMS;expected=EINVAL;}
  }
  int template=create(base_type,base_value,4,template_flags,0);if(template<0){perror("template");return 1;}
  int outer=create(BPF_MAP_TYPE_ARRAY_OF_MAPS,4,1,0,template);if(outer<0){perror("outer");return 2;}
  if(close(template))return 3;
  int candidate=create(type,value,entries,flags,0);if(candidate<0){perror("candidate");return 4;}
  uint64_t marker=1000+i,observed=0;if(!group&&type==BPF_MAP_TYPE_ARRAY&&update(candidate,entries-1,&marker))return 5;
  errno=0;int rc=update(outer,0,&candidate),error=rc<0?errno:0,roundtrip=0;
  if(error!=expected){fprintf(stderr,"inner case %u class %u variant %u flags %u errno %d expected %d\n",i,group,variant,template_flags,error,expected);return 6;}
  unsigned id=0;
  if(!error){
   struct bpf_map_info first={0},again={0};if(info(candidate,&first)||lookup(outer,0,&id)||id!=first.id||close(candidate))return 7;candidate=-1;
   union bpf_attr a={.map_id=id};int retained=call(BPF_MAP_GET_FD_BY_ID,&a);if(retained<0||info(retained,&again)||again.id!=id||again.type!=type||again.value_size!=value||again.max_entries!=entries||again.map_flags!=flags)return 8;
   if(!group&&(lookup(retained,entries-1,&observed)||observed!=marker))return 9;
   unsigned key=0;a=(union bpf_attr){.map_fd=outer,.key=(uintptr_t)&key};if(call(BPF_MAP_DELETE_ELEM,&a))return 10;
   if(!group&&(lookup(retained,entries-1,&observed)||observed!=marker))return 11;
   errno=0;if(lookup(outer,0,&id)!=-1||errno!=ENOENT||close(retained))return 12;roundtrip=1;
  }else{errno=0;if(lookup(outer,0,&id)!=-1||errno!=ENOENT)return 13;}
  if((candidate>=0&&close(candidate))||close(outer))return 14;
  printf("%u,%u,%u,%u,%u,%u,%u,%u,%d,%d\n",i,group,variant,template_flags,type,value,entries,flags,error,roundtrip);
 }
 return 0;
}
