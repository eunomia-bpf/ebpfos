// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static int bpf_call(enum bpf_cmd command,union bpf_attr *arg)
{return syscall(SYS_bpf,command,arg,sizeof(*arg));}
static int identifier(const unsigned char *name)
{
 size_t length=strlen((const char*)name);if(!length||length>512)return 0;
 for(size_t i=0;i<length;i++){
  unsigned c=name[i];
  // Linux's byte character table includes Latin-1 letters, independent of libc locale.
  int letter=(c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>=192&&c!=215&&c!=247);
  if(!(letter||c=='_'||c=='.'||(i&&c>='0'&&c<='9')))return 0;
 }
 return 1;
}
static void check(unsigned sequence,unsigned form,const unsigned char *name,size_t bytes)
{
 _Alignas(uint64_t) unsigned char blob[2048]={0},again[2048]={0};char log[8192]={0};
 struct btf_header *header=(void*)blob;
 *header=(struct btf_header){.magic=BTF_MAGIC,.version=BTF_VERSION,.hdr_len=sizeof(*header)};
 uint32_t *types=(void*)(blob+sizeof(*header));
 static const char strings[]="\0base_i32\0container";
 // A fixed integer followed by a forward declaration, typedef, field or enum value.
 types[0]=1;types[1]=BTF_KIND_INT<<24;types[2]=4;types[3]=(BTF_INT_SIGNED<<24)|32;
 unsigned offset=sizeof(strings),words=7;
 types[4]=offset;
 if(form==0)types[5]=BTF_KIND_FWD<<24;
 if(form==1){types[5]=BTF_KIND_TYPEDEF<<24;types[6]=1;}
 if(form==2){
  types[4]=10;types[5]=(BTF_KIND_STRUCT<<24)|1;types[6]=4;
  types[7]=offset;types[8]=1;types[9]=0;words=10;
 }
 if(form==3){
  types[4]=10;types[5]=(BTF_KIND_ENUM<<24)|1;types[6]=4;
  types[7]=offset;types[8]=7;words=9;
 }
 header->type_len=header->str_off=words*4;
 header->str_len=sizeof(strings)+bytes;
 unsigned size=sizeof(*header)+header->type_len+header->str_len;
 memcpy(blob+sizeof(*header)+header->str_off,strings,sizeof(strings));
 memcpy(blob+sizeof(*header)+header->str_off+sizeof(strings),name,bytes);
 union bpf_attr arg={.btf=(uintptr_t)blob,.btf_size=size,.btf_log_buf=(uintptr_t)log,.btf_log_size=sizeof(log),.btf_log_level=1};
 errno=0;int fd=bpf_call(BPF_BTF_LOAD,&arg),error=errno,valid=identifier(name),roundtrip=0;
 if((valid&&fd<0)||(!valid&&(fd!=-1||error!=EINVAL||!strstr(log,"Invalid name")))){
  fprintf(stderr,"case=%u form=%u length=%zu valid=%d fd=%d errno=%d\n%s\n",sequence,form,strlen((const char*)name),valid,fd,error,log);exit(1);
 }
 if(fd>=0){
  struct bpf_btf_info info={.btf=(uintptr_t)again,.btf_size=sizeof(again)};
  arg=(union bpf_attr){.info={.bpf_fd=fd,.info_len=sizeof(info),.info=(uintptr_t)&info}};
  if(bpf_call(BPF_OBJ_GET_INFO_BY_FD,&arg)||info.btf_size!=size||memcmp(blob,again,size)||close(fd)){
   fprintf(stderr,"roundtrip case=%u form=%u\n",sequence,form);exit(2);
  }
  roundtrip=1;
 }
 printf("%u,%u,%zu,%d,%d,%d\n",sequence,form,strlen((const char*)name),valid,fd<0?error:0,roundtrip);
}
static void forms(unsigned sequence,unsigned char *name,size_t bytes)
{for(unsigned form=0;form<4;form++)check(sequence,form,name,bytes);}
int main(void)
{
 unsigned char name[515];unsigned sequence=0;
 puts("case,form,length,accepted,errno,roundtrip");
 for(unsigned byte=0;byte<256;byte++){
  name[0]=byte;name[1]='X';name[2]=0;forms(sequence++,name,3);
 }
 for(unsigned byte=0;byte<256;byte++){
  name[0]='A';name[1]=byte;name[2]='7';name[3]=0;forms(sequence++,name,4);
 }
 static const unsigned lengths[]={0,1,2,255,510,511,512,513};
 for(unsigned i=0;i<sizeof(lengths)/sizeof(lengths[0]);i++){
  unsigned n=lengths[i];memset(name,'a',n);name[n]=0;forms(sequence++,name,n+1);
 }
 static const unsigned positions[]={0,1,254,510};
 for(unsigned i=0;i<sizeof(positions)/sizeof(positions[0]);i++){
  memset(name,'a',511);name[positions[i]]='-';name[511]=0;forms(sequence++,name,512);
 }
 return 0;
}
