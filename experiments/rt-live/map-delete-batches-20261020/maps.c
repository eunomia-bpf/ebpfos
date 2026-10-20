// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <linux/bpf.h>
#include <bpf/bpf.h>
#include <stdint.h>
#include <errno.h>
#include <stdio.h>
#include <unistd.h>
int main(void)
{
 puts("case,type,entries,rejected_deletes,retained_values,empty_errno");
 for(unsigned round=0;round<32;round++){
  unsigned entries=1+round%8;int fd=bpf_map_create(BPF_MAP_TYPE_ARRAY,"rt_delete",4,8,entries,0);if(fd<0)return 10;
  for(uint32_t i=0;i<entries;i++){uint64_t value=1000*round+i;if(bpf_map_update_elem(fd,&i,&value,BPF_ANY))return 11;}
  uint32_t keys[]={0,entries-1,entries};
  for(unsigned k=0;k<3;k++){errno=0;if(bpf_map_delete_elem(fd,&keys[k])!=-EINVAL||errno!=EINVAL)return 12;}
  for(uint32_t i=0;i<entries;i++){uint64_t value=0;if(bpf_map_lookup_elem(fd,&i,&value)||value!=1000*round+i)return 13;}
  if(close(fd))return 14;printf("%u,%u,%u,3,%u,0\n",round,BPF_MAP_TYPE_ARRAY,entries,entries);
 }
 for(unsigned round=0;round<32;round++){
  unsigned type=round&1?BPF_MAP_TYPE_STACK:BPF_MAP_TYPE_QUEUE,entries=4+round%4;
  int fd=bpf_map_create(type,"rt_delete",0,8,entries,0);if(fd<0){perror("queue map");return 15;}
  for(unsigned i=0;i<entries;i++){uint64_t value=1000*round+i;if(bpf_map_update_elem(fd,0,&value,BPF_ANY))return 16;}
  errno=0;if(bpf_map_delete_elem(fd,0)!=-EINVAL||errno!=EINVAL)return 17;
  for(unsigned i=0;i<entries;i++){
   uint64_t value=0,wanted=1000*round+(type==BPF_MAP_TYPE_STACK?entries-1-i:i);
   if(bpf_map_lookup_and_delete_elem(fd,0,&value)||value!=wanted)return 18;
  }
  uint64_t value=0;errno=0;if(bpf_map_lookup_and_delete_elem(fd,0,&value)!=-ENOENT||errno!=ENOENT)return 19;
  if(close(fd))return 20;printf("%u,%u,%u,1,%u,%u\n",round+32,type,entries,entries,ENOENT);
 }
 return 0;
}
