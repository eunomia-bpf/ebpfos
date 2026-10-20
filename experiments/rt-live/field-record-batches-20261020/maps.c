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
 _Alignas(uint64_t)unsigned char blob[4096]={0};uint32_t types[256]={0};char strings[1024]={0},log[8192]={0};unsigned words=0,used=1;
#define NAME(s) (memcpy(strings+used,s,strlen(s)+1),used+=strlen(s)+1,used-strlen(s)-1)
#define WORD(v) do{types[words++]=(v);}while(0)
#define INTEGER(name,size,bits,encoding) do{WORD(NAME(name));WORD(BTF_KIND_INT<<24);WORD(size);WORD((encoding<<24)|bits);}while(0)
#define MEMBER(name,type,offset) do{WORD(NAME(name));WORD(type);WORD(offset);}while(0)
 INTEGER("u32",4,32,0);INTEGER("u64",8,64,0);INTEGER("s32",4,32,BTF_INT_SIGNED);
 WORD(NAME("bpf_spin_lock"));WORD((BTF_KIND_STRUCT<<24)|1);WORD(4);MEMBER("val",1,0);
 for(unsigned offset=0;offset<16;offset+=4){
  char name[24];snprintf(name,sizeof(name),"value%u",offset);WORD(NAME(name));WORD((BTF_KIND_STRUCT<<24)|2);WORD(16);
  if(offset<8){MEMBER("lock",4,offset*8);MEMBER("data",2,64);}
  else{MEMBER("data",2,0);MEMBER("lock",4,offset*8);}
 }
 WORD(NAME("plain"));WORD((BTF_KIND_STRUCT<<24)|2);WORD(16);MEMBER("left",2,0);MEMBER("right",2,64);
 WORD(NAME("key_alias"));WORD(BTF_KIND_TYPEDEF<<24);WORD(1);
#undef MEMBER
#undef INTEGER
#undef WORD
#undef NAME
 struct btf_header*h=(void*)blob;*h=(struct btf_header){.magic=BTF_MAGIC,.version=BTF_VERSION,.hdr_len=sizeof(*h),.type_len=words*4,.str_off=words*4,.str_len=used};
 memcpy(blob+sizeof(*h),types,words*4);memcpy(blob+sizeof(*h)+words*4,strings,used);
 union bpf_attr a={.btf=(uintptr_t)blob,.btf_size=sizeof(*h)+words*4+used,.btf_log_buf=(uintptr_t)log,.btf_log_size=sizeof(log),.btf_log_level=1};
 int fd=call(BPF_BTF_LOAD,&a);if(fd<0)fprintf(stderr,"BTF load errno %d\n%s\n",errno,log);return fd;
}
static int create(int btf,unsigned key_type,unsigned value_type)
{union bpf_attr a={.map_type=BPF_MAP_TYPE_ARRAY,.key_size=4,.value_size=16,.max_entries=4,.btf_fd=btf,.btf_key_type_id=key_type,.btf_value_type_id=value_type};return call(BPF_MAP_CREATE,&a);}
static int update(int fd,unsigned key,void*value)
{union bpf_attr a={.map_fd=fd,.key=(uintptr_t)&key,.value=(uintptr_t)value};return call(BPF_MAP_UPDATE_ELEM,&a);}
static int lookup(int fd,unsigned key,void*value)
{union bpf_attr a={.map_fd=fd,.key=(uintptr_t)&key,.value=(uintptr_t)value};return call(BPF_MAP_LOOKUP_ELEM,&a);}
static int info(int fd,struct bpf_map_info*out)
{union bpf_attr a={.info={.bpf_fd=fd,.info_len=sizeof(*out),.info=(uintptr_t)out}};return call(BPF_OBJ_GET_INFO_BY_FD,&a);}
static unsigned data_word(unsigned value_type){return value_type==5||value_type==6?1:0;}
int main(void)
{
 int btf[2]={btf_fd(),btf_fd()};if(btf[0]<0||btf[1]<0)return 1;
 puts("case,variant,key_type,template_value,candidate_value,other_btf,errno,roundtrip");
 for(unsigned i=0;i<192;i++){
  unsigned variant=i<128?i%8:(i-128)%4,key_type=i<128?1:(unsigned[]){1,3,10,4}[variant];
  unsigned template_value=9,candidate_value=9,other=0;int expected=0,roundtrip=0,error=0;
  if(i<128){
   if(variant>=1&&variant<=5)template_value=variant==5?6:5;
   if(variant==1||variant==2||variant==6)candidate_value=5;
   if(variant==3)candidate_value=6;
   if(variant==4)candidate_value=7;
   if(variant==5)candidate_value=8;
   if(variant==7)template_value=5;
   if(variant==2)other=1;
   if(variant>=3)expected=EINVAL;
  }else if(variant==3)expected=EINVAL;
  int outer=-1,template=-1;
  if(i<128){
   template=create(btf[0],1,template_value);if(template<0){perror("template");return 2;}
   union bpf_attr a={.map_type=BPF_MAP_TYPE_ARRAY_OF_MAPS,.key_size=4,.value_size=4,.max_entries=1,.inner_map_fd=template};
   outer=call(BPF_MAP_CREATE,&a);if(outer<0){perror("outer");return 3;}if(close(template))return 4;
  }
  errno=0;int candidate=create(btf[other],key_type,candidate_value);error=candidate<0?errno:0;
  if(candidate>=0){
   uint64_t input[2]={0},output[2]={0};input[data_word(candidate_value)]=1000+i;
   if(update(candidate,3,input))return 5;
   if(i<128){errno=0;int rc=update(outer,0,&candidate);error=rc<0?errno:0;}
   if(!error){
    struct bpf_map_info first={0},again={0};if(info(candidate,&first))return 6;
    int retained=candidate;
    if(i<128){
     unsigned id=0;if(lookup(outer,0,&id)||id!=first.id||close(candidate))return 7;candidate=-1;
     union bpf_attr a={.map_id=id};retained=call(BPF_MAP_GET_FD_BY_ID,&a);if(retained<0)return 8;
    }
    if(info(retained,&again)||again.id!=first.id||again.btf_value_type_id!=candidate_value||again.btf_key_type_id!=key_type||!again.btf_id||lookup(retained,3,output)||memcmp(input,output,sizeof(input)))return 9;
    if(i<128){unsigned key=0;union bpf_attr a={.map_fd=outer,.key=(uintptr_t)&key};if(call(BPF_MAP_DELETE_ELEM,&a)||lookup(retained,3,output)||memcmp(input,output,sizeof(input))||close(retained))return 10;}
    roundtrip=1;
   }else if(i<128){unsigned id=0;errno=0;if(lookup(outer,0,&id)!=-1||errno!=ENOENT)return 11;}
  }
  if(error!=expected){fprintf(stderr,"record case %u variant %u key %u values %u/%u errno %d expected %d\n",i,variant,key_type,template_value,candidate_value,error,expected);return 12;}
  if((candidate>=0&&close(candidate))||(outer>=0&&close(outer)))return 13;
  printf("%u,%u,%u,%u,%u,%u,%d,%d\n",i,variant,key_type,template_value,candidate_value,other,error,roundtrip);
 }
 if(close(btf[0])||close(btf[1]))return 14;return 0;
}
