// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../../formal/Instances/Examples/epoch_words.h"
static void need(int yes,const char *message){if(!yes){perror(message);exit(1);}}
static uint32_t call(struct bpf_program *program)
{unsigned char packet[64]={0};struct bpf_test_run_opts o={.sz=sizeof(o),.data_in=packet,.data_size_in=sizeof(packet),.repeat=1};need(!bpf_prog_test_run_opts(bpf_program__fd(program),&o),"run");return o.retval;}
int main(void)
{
 setvbuf(stdout,NULL,_IOLBF,0);
 struct bpf_object *object=bpf_object__open_file("/epoch-words.o",NULL);need(!libbpf_get_error(object),"open");
 const char *names[]={"load_epoch_old","load_epoch_new","write_epoch_new"};struct bpf_program *p[3];static char logs[3][262144];
 for(unsigned i=0;i<3;++i){p[i]=bpf_object__find_program_by_name(object,names[i]);need(p[i]!=NULL,"program");bpf_program__set_flags(p[i],0);bpf_program__set_log_buf(p[i],logs[i],sizeof(logs[i]));bpf_program__set_log_level(p[i],2);}
 int loaded=bpf_object__load(object);
 for(unsigned i=0;i<3;++i){char path[128];snprintf(path,sizeof(path),"/output/%s-verifier.log",names[i]);FILE *f=fopen(path,"w");if(f){fputs(logs[i],f);fclose(f);}}
 need(!loaded,"ordinary verified load");int map=bpf_object__find_map_fd_by_name(object,"payload");need(map>=0,"map");
 for(unsigned i=0;i<3;++i){struct bpf_prog_info info={0};uint32_t size=sizeof(info);need(!bpf_prog_get_info_by_fd(bpf_program__fd(p[i]),&info,&size),"info");
  printf("%s id=%u jited_bytes=%u verified_insns=%u",names[i],info.id,info.jited_prog_len,info.verified_insns);
  if(size>=offsetof(struct bpf_prog_info,tier)+sizeof(info.tier)){printf(" tier=%u\n",info.tier);need(info.tier==BPF_PROG_TIER_VERIFIED,"tier");}else puts(" tier_extension=absent");
  need(info.jited_prog_len&&info.verified_insns,"verified JIT");}
 const uint32_t values[]={0,1,255,256,0x12345678U,0x80000000U,0xffffffffU};uint32_t key=0;
 for(unsigned i=0;i<sizeof(values)/sizeof(values[0]);++i){
  union epoch_payload input={0},actual;input.old=(struct epoch_old){values[i],values[i]^0xa5a5a5a5U};
  need(!bpf_map_update_elem(map,&key,&input,BPF_ANY),"old input");need(call(p[0])==epoch_old_key(&input.old),"old native/JIT");
  struct epoch_new next;epoch_forward(&next,&input.old);need(next.added==7&&next.key==values[i]&&next.private_word==input.old.private_word,"retained forward fields");memset(&input,0,sizeof(input));input.new=next;
  need(!bpf_map_update_elem(map,&key,&input,BPF_ANY),"stopped forward transfer");need(call(p[1])==epoch_new_key(&next),"new native/JIT");
  uint32_t written=call(p[2]);epoch_new_write(&next,next.key+1);
  need(written==epoch_new_key(&next),"new write native/JIT");need(!bpf_map_lookup_elem(map,&key,&actual),"new bytes");need(!memcmp(&actual.new,&next,sizeof(next)),"new fields/default");
  next.private_word^=0x5a5a5a5aU;input.new=next;need(!bpf_map_update_elem(map,&key,&input,BPF_ANY),"current new private data");
  need(!bpf_map_lookup_elem(map,&key,&actual),"current transfer source");struct epoch_old returned;epoch_backward(&returned,&actual.new);need(returned.key==values[i]+1&&returned.private_word==next.private_word,"current data inverse");memset(&input,0,sizeof(input));input.old=returned;
  need(!bpf_map_update_elem(map,&key,&input,BPF_ANY),"stopped current-data return");need(call(p[0])==epoch_old_key(&returned),"returned native/JIT");need(!bpf_map_lookup_elem(map,&key,&actual),"returned bytes");need(!memcmp(&actual.old,&returned,sizeof(returned)),"returned current fields");
  printf("old_key=%08x transferred=%08x current_return=%08x current_private=%08x default=7\n",values[i],values[i],actual.old.key,actual.old.private_word);
 }
 bpf_object__close(object);puts("epoch-words: original verified/JIT readers at both offsets and current-data return match native bodies");return 0;
}
