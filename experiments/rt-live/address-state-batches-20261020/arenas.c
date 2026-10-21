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
static int call(enum bpf_cmd command,union bpf_attr*a){return syscall(SYS_bpf,command,a,sizeof(*a));}
static int empty_btf(void)
{
 unsigned char blob[128]={0};uint32_t type[]={1,BTF_KIND_STRUCT<<24,0};const char names[]="\0empty\0";char log[2048]={0};
 struct btf_header*h=(void*)blob;*h=(struct btf_header){.magic=BTF_MAGIC,.version=BTF_VERSION,.hdr_len=sizeof(*h),.type_len=sizeof(type),.str_off=sizeof(type),.str_len=sizeof(names)};
 memcpy(blob+sizeof(*h),type,sizeof(type));memcpy(blob+sizeof(*h)+sizeof(type),names,sizeof(names));
 union bpf_attr a;memset(&a,0,sizeof(a));a.btf=(uintptr_t)blob;a.btf_size=sizeof(*h)+sizeof(type)+sizeof(names);a.btf_log_buf=(uintptr_t)log;a.btf_log_size=sizeof(log);a.btf_log_level=1;
 int fd=call(BPF_BTF_LOAD,&a);if(fd<0)fprintf(stderr,"empty BTF errno %d %s\n",errno,log);return fd;
}
static int inspect(int fd,unsigned pages,unsigned btf,unsigned*reported)
{
 char path[80],line[256];snprintf(path,sizeof(path),"/proc/self/fdinfo/%d",fd);FILE*f=fopen(path,"r");if(!f)return 1;unsigned seen=0,value;unsigned long long bytes=1;
 while(fgets(line,sizeof(line),f)){
  if(sscanf(line,"map_type: %u",&value)==1&&value==BPF_MAP_TYPE_ARENA)seen|=1;
  if(sscanf(line,"key_size: %u",&value)==1&&value==0)seen|=2;
  if(sscanf(line,"value_size: %u",&value)==1&&value==0)seen|=4;
  if(sscanf(line,"max_entries: %u",&value)==1&&value==pages)seen|=8;
  if(sscanf(line,"map_flags: %x",&value)==1&&value==BPF_F_MMAPABLE)seen|=16;
  if(sscanf(line,"memlock: %llu",&bytes)==1&&bytes==0)seen|=32;
 }
 int failed=ferror(f);if(fclose(f)||failed||seen!=63)return 1;*reported=(unsigned)bytes;
 struct bpf_map_info info;memset(&info,0,sizeof(info));union bpf_attr a;memset(&a,0,sizeof(a));a.info.bpf_fd=fd;a.info.info_len=sizeof(info);a.info.info=(uintptr_t)&info;
 if(call(BPF_OBJ_GET_INFO_BY_FD,&a)||info.type!=BPF_MAP_TYPE_ARENA||info.key_size||info.value_size||info.max_entries!=pages||info.map_flags!=BPF_F_MMAPABLE||!!info.btf_id!=!!btf||info.btf_key_type_id||info.btf_value_type_id!=btf)return 1;return 0;
}
int main(void)
{
 int btf=empty_btf();if(btf<0)return 10;puts("case,pages,btf,errno,empty_bytes,duplicate_bytes,original_closed");
 for(unsigned i=0;i<64;i++){
  unsigned pages=1+i%16,typed=i&1;union bpf_attr a;memset(&a,0,sizeof(a));a.map_type=BPF_MAP_TYPE_ARENA;a.max_entries=pages;a.map_flags=BPF_F_MMAPABLE;
  if(typed){a.btf_fd=btf;a.btf_value_type_id=1;}
  int fd=call(BPF_MAP_CREATE,&a);if(fd<0){fprintf(stderr,"arena %u errno %d\n",i,errno);return 11;}
  unsigned first=1,duplicate=1;if(inspect(fd,pages,typed,&first))return 12;
  int alias=dup(fd);if(alias<0||close(fd))return 13;if(inspect(alias,pages,typed,&duplicate)||close(alias))return 14;
  printf("%u,%u,%u,0,%u,%u,1\n",i,pages,typed,first,duplicate);
 }
 return close(btf)?15:0;
}
