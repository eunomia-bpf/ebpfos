// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
static int call(enum bpf_cmd op,union bpf_attr*a){return syscall(SYS_bpf,op,a,sizeof(*a));}
static int memory(int fd,unsigned type,unsigned key,unsigned value,unsigned entries,unsigned long long*out)
{
 char path[64],line[256];snprintf(path,sizeof(path),"/proc/self/fdinfo/%d",fd);FILE*f=fopen(path,"r");if(!f)return -1;
 unsigned seen=0,x;while(fgets(line,sizeof(line),f)){
  if(sscanf(line,"map_type: %u",&x)==1&&x==type)seen|=1;
  if(sscanf(line,"key_size: %u",&x)==1&&x==key)seen|=2;
  if(sscanf(line,"value_size: %u",&x)==1&&x==value)seen|=4;
  if(sscanf(line,"max_entries: %u",&x)==1&&x==entries)seen|=8;
  if(sscanf(line,"map_flags: %x",&x)==1&&x==0)seen|=16;
  if(sscanf(line,"memlock: %llu",out)==1)seen|=32;
 }
 int failed=ferror(f);if(fclose(f)||failed||seen!=63)return -1;return 0;
}
int main(void)
{
 unsigned entries_list[]={1,3,16,63,128,255,1024,4096},widths[]={1,7,8,16},hashes[]={0,1,3,7};
 puts("case,type,key,value,entries,hashes,bytes,duplicate_bytes,after_bytes,membership,empty_errno");
 for(unsigned i=0;i<96;i++){
  unsigned type=i<64?BPF_MAP_TYPE_BLOOM_FILTER:BPF_MAP_TYPE_STACK_TRACE,key=i<64?0:4;
  unsigned width=i<64?widths[i/16]:8*(1+i%4),entries=i<64?entries_list[i%8]:1+i%8,hash=i<64?hashes[i%4]:0;
  union bpf_attr a;memset(&a,0,sizeof(a));a.map_type=type;a.key_size=key;a.value_size=width;a.max_entries=entries;a.map_extra=hash;
  int fd=call(BPF_MAP_CREATE,&a);if(fd<0){perror("accounting map create");return 10;}
  unsigned long long first=0,second=0,after=0;if(memory(fd,type,key,width,entries,&first)||!first)return 11;
  unsigned char bytes[32]={0};for(unsigned j=0;j<width;j++)bytes[j]=i*13+j;
  unsigned index=0;memset(&a,0,sizeof(a));a.map_fd=fd;a.key=key?(uintptr_t)&index:0;a.value=(uintptr_t)bytes;errno=0;
  if(call(BPF_MAP_LOOKUP_ELEM,&a)!=-1||errno!=ENOENT)return 12;int membership=0;
  if(i<64){if(call(BPF_MAP_UPDATE_ELEM,&a)||call(BPF_MAP_LOOKUP_ELEM,&a))return 13;membership=1;}
  int duplicate=dup(fd);if(duplicate<0||close(fd)||memory(duplicate,type,key,width,entries,&second)||second!=first)return 14;
  a.map_fd=duplicate;errno=0;int result=call(BPF_MAP_LOOKUP_ELEM,&a);
  if((i<64&&result)||(i>=64&&(result!=-1||errno!=ENOENT)))return 15;
  if(memory(duplicate,type,key,width,entries,&after)||after!=first||close(duplicate))return 16;
  printf("%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%d,%d\n",i,type,key,width,entries,hash,first,second,after,membership,ENOENT);
 }
 return 0;
}
