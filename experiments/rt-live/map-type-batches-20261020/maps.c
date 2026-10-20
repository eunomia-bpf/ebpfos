// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
static int call(enum bpf_cmd op,union bpf_attr*a){return syscall(SYS_bpf,op,a,sizeof(*a));}
static int btf_fd(void)
{
 _Alignas(uint64_t)unsigned char blob[2048]={0};uint32_t types[128]={0};char strings[512]={0},log[8192]={0};unsigned words=0,used=1;
#define NAME(s) (memcpy(strings+used,s,sizeof(s)),used+=sizeof(s),used-sizeof(s))
#define WORD(v) do{types[words++]=(v);}while(0)
#define INTEGER(name,size,bits,encoding) do{WORD(NAME(name));WORD(BTF_KIND_INT<<24);WORD(size);WORD((encoding<<24)|bits);}while(0)
 INTEGER("u32",4,32,0);INTEGER("s32",4,32,BTF_INT_SIGNED);INTEGER("u64",8,64,0);INTEGER("u16",2,16,0);
 WORD(NAME("key_struct"));WORD((BTF_KIND_STRUCT<<24)|1);WORD(4);WORD(NAME("field"));WORD(1);WORD(0);
 WORD(NAME("key_alias"));WORD(BTF_KIND_TYPEDEF<<24);WORD(1);
 INTEGER("u24",4,24,0);
 WORD(NAME("global"));WORD(BTF_KIND_VAR<<24);WORD(3);WORD(BTF_VAR_GLOBAL_ALLOCATED);
 WORD(NAME(".data"));WORD((BTF_KIND_DATASEC<<24)|1);WORD(8);WORD(8);WORD(0);WORD(8);
#undef INTEGER
#undef WORD
#undef NAME
 struct btf_header*h=(void*)blob;*h=(struct btf_header){.magic=BTF_MAGIC,.version=BTF_VERSION,.hdr_len=sizeof(*h),.type_len=words*4,.str_off=words*4,.str_len=used};
 memcpy(blob+sizeof(*h),types,words*4);memcpy(blob+sizeof(*h)+words*4,strings,used);
 union bpf_attr a={.btf=(uintptr_t)blob,.btf_size=sizeof(*h)+words*4+used,.btf_log_buf=(uintptr_t)log,.btf_log_size=sizeof(log),.btf_log_level=1};
 int fd=call(BPF_BTF_LOAD,&a);if(fd<0)fprintf(stderr,"BTF load errno %d\n%s\n",errno,log);return fd;
}
int main(void)
{
 int btf=btf_fd();if(btf<0)return 1;long cpus=sysconf(_SC_NPROCESSORS_CONF);if(cpus<1||cpus>256)return 2;
 puts("case,type,key_id,value_id,entries,errno,roundtrip");
 for(unsigned i=0;i<256;i++){
  unsigned variant=i%16,type=variant<8?BPF_MAP_TYPE_ARRAY:BPF_MAP_TYPE_PERCPU_ARRAY,key=1,value=3,entries=4,key_size=4,value_size=8;int expected=0;
  if(variant<8){key=variant+1;if(key==3||key==4||key==5||key==7||key==8)expected=EINVAL;}
  else if(variant<12){key=0;value=9;entries=variant%2+1;if(type!=BPF_MAP_TYPE_ARRAY||entries!=1)expected=EINVAL;if(variant<10){type=BPF_MAP_TYPE_ARRAY;expected=entries==1?0:EINVAL;}}
  else{type=BPF_MAP_TYPE_PERF_EVENT_ARRAY;value=1;value_size=4;expected=524;}
  union bpf_attr a={.map_type=type,.key_size=key_size,.value_size=value_size,.max_entries=entries,.btf_fd=btf,.btf_key_type_id=key,.btf_value_type_id=value};
  errno=0;int fd=call(BPF_MAP_CREATE,&a),error=fd<0?errno:0,roundtrip=0;
  if(error!=expected){fprintf(stderr,"map case %u type %u key %u value %u entries %u errno %d expected %d\n",i,type,key,value,entries,error,expected);return 3;}
  if(fd>=0){
   struct bpf_map_info info={0};a=(union bpf_attr){.info={.bpf_fd=fd,.info_len=sizeof(info),.info=(uintptr_t)&info}};
   if(call(BPF_OBJ_GET_INFO_BY_FD,&a)||info.type!=type||info.key_size!=key_size||info.value_size!=value_size||info.max_entries!=entries||info.btf_key_type_id!=key||info.btf_value_type_id!=value||!info.btf_id)return 4;
   unsigned index=entries-1;uint64_t input[256],output[256]={0};for(unsigned c=0;c<256;c++)input[c]=1000+i;
   a=(union bpf_attr){.map_fd=fd,.key=(uintptr_t)&index,.value=(uintptr_t)input};if(call(BPF_MAP_UPDATE_ELEM,&a))return 5;
   a.value=(uintptr_t)output;if(call(BPF_MAP_LOOKUP_ELEM,&a))return 6;
   for(long c=0;c<(type==BPF_MAP_TYPE_PERCPU_ARRAY?cpus:1);c++)if(input[c]!=output[c])return 7;
   if(close(fd))return 8;roundtrip=1;
  }
  printf("%u,%u,%u,%u,%u,%d,%d\n",i,type,key,value,entries,error,roundtrip);
 }
 if(close(btf))return 9;return 0;
}
