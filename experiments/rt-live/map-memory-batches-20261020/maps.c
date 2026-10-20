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
static unsigned long long memory(int fd,unsigned type,unsigned value,unsigned entries,unsigned flags)
{
 char path[64],line[256];snprintf(path,sizeof(path),"/proc/self/fdinfo/%d",fd);
 FILE*f=fopen(path,"r");if(!f)return 0;
 unsigned seen=0,x;unsigned long long bytes=0;
 while(fgets(line,sizeof(line),f)){
  if(sscanf(line,"map_type: %u",&x)==1){if(x!=type)bytes=0;else seen|=1;}
  if(sscanf(line,"key_size: %u",&x)==1&&x==4)seen|=2;
  if(sscanf(line,"value_size: %u",&x)==1&&x==value)seen|=4;
  if(sscanf(line,"max_entries: %u",&x)==1&&x==entries)seen|=8;
  if(sscanf(line,"map_flags: %x",&x)==1&&x==flags)seen|=16;
  if(sscanf(line,"memlock: %llu",&bytes)==1)seen|=32;
 }
 if(fclose(f)||seen!=63)return 0;return bytes;
}
int main(void)
{
 long cpus=sysconf(_SC_NPROCESSORS_CONF),page=sysconf(_SC_PAGESIZE);
 if(cpus<1||cpus>256||page!=4096)return 1;
 unsigned entries_list[]={1,2,3,17,63,64,511,1024},values[]={1,7,8,9};
 unsigned long long bases[3]={0};
 puts("case,type,value,entries,flags,bytes,duplicate_bytes,roundtrip");
 for(unsigned i=0;i<96;i++){
  unsigned kind=i/32,type=kind==1?BPF_MAP_TYPE_PERCPU_ARRAY:BPF_MAP_TYPE_ARRAY;
  unsigned flags=kind==2?BPF_F_MMAPABLE:0,entries=entries_list[i%8],value=values[(i%32)/8],stride=(value+7)&~7U;
  union bpf_attr a={.map_type=type,.key_size=4,.value_size=value,.max_entries=entries,.map_flags=flags};
  int fd=call(BPF_MAP_CREATE,&a);if(fd<0){perror("map create");return 2;}
  unsigned long long first=memory(fd,type,value,entries,flags),payload=(unsigned long long)entries*stride;
  if(kind==1)payload=payload*cpus+(unsigned long long)entries*sizeof(void*);
  if(kind==2)payload=(payload+page-1)&~(unsigned long long)(page-1);
  if(!first||first<=payload)return 3;
  if(i%32==0)bases[kind]=first-payload;
  if(first!=bases[kind]+payload){fprintf(stderr,"memory case %u: %llu != %llu + %llu\n",i,first,bases[kind],payload);return 4;}
  unsigned key=entries-1;unsigned char input[256*16],output[256*16];memset(input,0x5a,sizeof(input));memset(output,0,sizeof(output));
  a=(union bpf_attr){.map_fd=fd,.key=(uintptr_t)&key,.value=(uintptr_t)input};if(call(BPF_MAP_UPDATE_ELEM,&a))return 5;
  int duplicate=dup(fd);if(duplicate<0||close(fd))return 6;
  a=(union bpf_attr){.map_fd=duplicate,.key=(uintptr_t)&key,.value=(uintptr_t)output};if(call(BPF_MAP_LOOKUP_ELEM,&a))return 7;
  for(long c=0;c<(kind==1?cpus:1);c++)for(unsigned j=0;j<value;j++)if(output[c*stride+j]!=0x5a)return 8;
  unsigned long long second=memory(duplicate,type,value,entries,flags);if(second!=first||close(duplicate))return 9;
  printf("%u,%u,%u,%u,%u,%llu,%llu,1\n",i,type,value,entries,flags,first,second);
 }
 return 0;
}
