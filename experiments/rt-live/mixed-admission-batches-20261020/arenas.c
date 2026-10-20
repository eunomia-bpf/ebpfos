// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <linux/bpf.h>
#include <bpf/bpf.h>
#include <sys/mman.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
int main(void)
{
 puts("case,pages,mapped,descriptor_alias,metadata");
 for(unsigned i=0;i<64;i++){
  unsigned pages=1+i%16;struct bpf_map_create_opts opts={.sz=sizeof(opts),.map_flags=BPF_F_MMAPABLE};
  int fd=bpf_map_create(BPF_MAP_TYPE_ARENA,"rt_ranges",0,0,pages,&opts);if(fd<0){perror("arena");return 10;}
  void*p=mmap(0,pages*4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(p==MAP_FAILED){perror("arena mmap");return 11;}
  int alias=dup(fd);if(alias<0||close(fd))return 12;
  struct bpf_map_info info={0};uint32_t size=sizeof(info);
  if(bpf_map_get_info_by_fd(alias,&info,&size)||info.type!=BPF_MAP_TYPE_ARENA||info.key_size||info.value_size||info.max_entries!=pages||info.map_flags!=BPF_F_MMAPABLE)return 13;
  if(munmap(p,pages*4096)||close(alias))return 14;
  printf("%u,%u,1,1,1\n",i,pages);
 }
 return 0;
}
