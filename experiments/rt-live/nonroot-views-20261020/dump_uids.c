// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
struct key {uint64_t task;uint32_t slot,uid;};
int main(int argc,char **argv)
{
 if(argc!=2)return 1;
 FILE *maps=fopen(argv[1],"r");if(!maps){perror("counter receipt");return 1;}
 char line[256],name[128];unsigned id=0,matched=0;puts("map,slot,tgid,pid,uid,calls");
 while(fgets(line,sizeof(line),maps)){
  if(sscanf(line,"%127[^,],%u",name,&id)!=2||strcmp(name,"pid_calls"))continue;
  if(matched)continue;
  int fd=bpf_map_get_fd_by_id(id);if(fd<0){perror("counter map");return 1;}
  struct bpf_map_info info={0};unsigned bytes=sizeof(info);
  if(bpf_obj_get_info_by_fd(fd,&info,&bytes)){close(fd);return 2;}
  if(info.type!=BPF_MAP_TYPE_HASH||info.key_size!=sizeof(struct key)||info.value_size!=sizeof(uint64_t)){close(fd);return 3;}++matched;
  struct key key,next;int first=1;
  while(!bpf_map_get_next_key(fd,first?NULL:&key,&next)){
   uint64_t value;if(bpf_map_lookup_elem(fd,&next,&value)){close(fd);return 4;}
   printf("%u,%u,%u,%u,%u,%llu\n",id,next.slot,(unsigned)(next.task>>32),(unsigned)next.task,next.uid,(unsigned long long)value);
   key=next;first=0;
  }
  close(fd);
 }
 fclose(maps);
 return matched==1?0:5;
}
