// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
static int call(enum bpf_cmd command,union bpf_attr*a){return syscall(SYS_bpf,command,a,sizeof(*a));}
static int element(enum bpf_cmd command,int fd,uint32_t key,struct bpf_insn_array_value*v,unsigned flags)
{
 union bpf_attr a;memset(&a,0,sizeof(a));a.map_fd=fd;a.key=(uintptr_t)&key;a.value=(uintptr_t)v;a.flags=flags;return call(command,&a);
}
static unsigned long long memory(int fd,unsigned entries)
{
 char path[80],line[256];snprintf(path,sizeof(path),"/proc/self/fdinfo/%d",fd);FILE*f=fopen(path,"r");if(!f)return 0;unsigned seen=0,value;unsigned long long bytes=0;
 while(fgets(line,sizeof(line),f)){
  if(sscanf(line,"map_type: %u",&value)==1&&value==BPF_MAP_TYPE_INSN_ARRAY)seen|=1;
  if(sscanf(line,"key_size: %u",&value)==1&&value==4)seen|=2;
  if(sscanf(line,"value_size: %u",&value)==1&&value==sizeof(struct bpf_insn_array_value))seen|=4;
  if(sscanf(line,"max_entries: %u",&value)==1&&value==entries)seen|=8;
  if(sscanf(line,"map_flags: %x",&value)==1&&value==BPF_F_RDONLY_PROG)seen|=16;
  if(sscanf(line,"memlock: %llu",&bytes)==1)seen|=32;
 }
 int failed=ferror(f);if(fclose(f)||failed||seen!=63)return 0;return bytes;
}
int main(void)
{
 puts("case,variant,entries,errno,empty_bytes,populated_bytes,duplicate_bytes,values,refusals");
 for(unsigned i=0;i<64;i++){
  unsigned variant=i%8,entries=1+(i/8)*4+variant,key=4,width=sizeof(struct bpf_insn_array_value),flags=0;
  if(variant==4)entries=0;if(variant==5)key=8;if(variant==6)width=8;if(variant==7)flags=BPF_F_RDONLY_PROG;
  union bpf_attr a;memset(&a,0,sizeof(a));a.map_type=BPF_MAP_TYPE_INSN_ARRAY;a.key_size=key;a.value_size=width;a.max_entries=entries;a.map_flags=flags;
  errno=0;int fd=call(BPF_MAP_CREATE,&a),error=fd<0?errno:0;if(error!=(variant<4?0:EINVAL)){fprintf(stderr,"insn map case %u errno %d\n",i,error);return 10;}
  unsigned long long first=0,populated=0,duplicate=0;unsigned values=0,refusals=0;
  if(fd>=0){
   first=memory(fd,entries);if(!first)return 11;
   for(unsigned j=0;j<entries;j++){
    struct bpf_insn_array_value v={0};if(element(BPF_MAP_LOOKUP_ELEM,fd,j,&v,0)||v.orig_off||v.xlated_off||v.jitted_off)return 12;
    v.orig_off=1000+i*64+j;if(element(BPF_MAP_UPDATE_ELEM,fd,j,&v,BPF_ANY))return 13;
    struct bpf_insn_array_value bad=v;bad.xlated_off=1;errno=0;if(element(BPF_MAP_UPDATE_ELEM,fd,j,&bad,BPF_ANY)!=-1||errno!=EINVAL)return 14;refusals++;
    bad=v;bad.jitted_off=1;errno=0;if(element(BPF_MAP_UPDATE_ELEM,fd,j,&bad,BPF_ANY)!=-1||errno!=EINVAL)return 15;refusals++;
    errno=0;if(element(BPF_MAP_UPDATE_ELEM,fd,j,&v,BPF_NOEXIST)!=-1||errno!=EEXIST)return 16;refusals++;
    memset(&v,0,sizeof(v));if(element(BPF_MAP_LOOKUP_ELEM,fd,j,&v,0)||v.orig_off!=1000+i*64+j||v.xlated_off||v.jitted_off)return 17;values++;
   }
   populated=memory(fd,entries);if(populated!=first)return 18;
   struct bpf_insn_array_value v={0};errno=0;if(element(BPF_MAP_UPDATE_ELEM,fd,entries,&v,BPF_ANY)!=-1||errno!=E2BIG)return 19;refusals++;
   errno=0;if(element(BPF_MAP_LOOKUP_ELEM,fd,entries,&v,0)!=-1||errno!=ENOENT)return 20;refusals++;
   errno=0;if(element(BPF_MAP_DELETE_ELEM,fd,0,0,0)!=-1||errno!=EINVAL)return 21;refusals++;
   int held=dup(fd);if(held<0||close(fd))return 22;fd=held;duplicate=memory(fd,entries);if(duplicate!=first)return 23;
   for(unsigned j=0;j<entries;j++){memset(&v,0,sizeof(v));if(element(BPF_MAP_LOOKUP_ELEM,fd,j,&v,0)||v.orig_off!=1000+i*64+j||v.xlated_off||v.jitted_off)return 24;values++;}
   if(close(fd))return 25;
  }
  printf("%u,%u,%u,%d,%llu,%llu,%llu,%u,%u\n",i,variant,entries,error,first,populated,duplicate,values,refusals);
 }
 return 0;
}
