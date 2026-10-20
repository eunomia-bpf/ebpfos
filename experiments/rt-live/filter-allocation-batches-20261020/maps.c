// SPDX-License-Identifier: GPL-2.0-only
#define main retained_map_type_main
#include "../map-type-batches-20261020/maps.c"
#undef main
int main(void)
{
 int btf=btf_fd();if(btf<0)return 10;
 puts("case,variant,value_size,key_id,value_id,errno,membership,retained_after_refusal");
 for(unsigned i=0;i<128;i++){
  unsigned variant=i%16,size=8,key=0,value=0,entries=16,flags=0;uint64_t extra=0;int expected=0;
  switch(variant){
   case 1:extra=1;break;case 2:extra=15;break;
   case 3:size=1U<<31;expected=E2BIG;break;
   case 4:key=1;expected=EINVAL;break;
   case 5:size=0;expected=EINVAL;break;
   case 6:entries=0;expected=EINVAL;break;
   case 7:flags=BPF_F_RDONLY|BPF_F_WRONLY;expected=EINVAL;break;
   case 8:extra=16;expected=EINVAL;break;
   case 9:value=3;break;
   case 10:key=1;value=3;expected=EINVAL;break;
   case 11:size=4;value=1;break;
   case 12:size=7;break;
   case 13:size=16;extra=3;break;
   case 14:key=5;value=3;expected=EINVAL;break;
   case 15:size=16;entries=32;extra=7;break;
  }
  union bpf_attr a;memset(&a,0,sizeof(a));
  a.map_type=BPF_MAP_TYPE_BLOOM_FILTER;a.key_size=variant==4?4:0;a.value_size=size;a.max_entries=entries;a.map_flags=flags;a.map_extra=extra;a.btf_fd=value?btf:0;a.btf_key_type_id=value?key:0;a.btf_value_type_id=value;
  errno=0;int fd=call(BPF_MAP_CREATE,&a),error=fd<0?errno:0,membership=0,retained=0;
  if(error!=expected){fprintf(stderr,"Bloom case %u variant %u errno %d expected %d type %u size %u entries %u key_size %u flags %u extra %llu btf_fd %u key_id %u value_id %u\n",i,variant,error,expected,a.map_type,a.value_size,a.max_entries,a.key_size,a.map_flags,(unsigned long long)a.map_extra,a.btf_fd,a.btf_key_type_id,a.btf_value_type_id);return 11;}
  if(fd>=0){
   unsigned char bytes[16];for(unsigned j=0;j<sizeof(bytes);j++)bytes[j]=i*13+j;
   memset(&a,0,sizeof(a));a.map_fd=fd;a.value=(uintptr_t)bytes;errno=0;
   if(call(BPF_MAP_LOOKUP_ELEM,&a)!=-1||errno!=ENOENT)return 12;
   if(call(BPF_MAP_UPDATE_ELEM,&a)||call(BPF_MAP_LOOKUP_ELEM,&a))return 13;membership=1;
   a.flags=BPF_EXIST;errno=0;if(call(BPF_MAP_UPDATE_ELEM,&a)!=-1||errno!=EINVAL)return 14;
   a.flags=0;if(call(BPF_MAP_LOOKUP_ELEM,&a))return 15;retained=1;
   struct bpf_map_info info={0};memset(&a,0,sizeof(a));a.info.bpf_fd=fd;a.info.info_len=sizeof(info);a.info.info=(uintptr_t)&info;
   if(call(BPF_OBJ_GET_INFO_BY_FD,&a)||info.type!=BPF_MAP_TYPE_BLOOM_FILTER||info.key_size||info.value_size!=size||info.max_entries!=entries||info.btf_key_type_id||info.btf_value_type_id!=value||!!info.btf_id!=!!value||close(fd))return 16;
  }
  printf("%u,%u,%u,%u,%u,%d,%d,%d\n",i,variant,size,key,value,error,membership,retained);
 }
 if(close(btf))return 17;return 0;
}
