/* SPDX-License-Identifier: GPL-2.0-only */
/* Separate native guest: original canonical LRU IR, source list insertion.
 * Layouts below match canonical BTF inspected with pahole; assertions follow.
 */
#include <stdint.h>
#include <stdio.h>
#include <stddef.h>
struct list_head { struct list_head *next, *prev; };
struct bpf_lru_node { struct list_head list; uint16_t cpu; uint8_t type, ref, pending_free; };
struct bpf_lru_list {
  struct list_head lists[3]; unsigned counts[2]; struct list_head *next_inactive_rotation;
  unsigned lock __attribute__((aligned(64)));
};
_Static_assert(sizeof(struct bpf_lru_list)==128 && offsetof(struct bpf_lru_list,counts)==48 &&
               offsetof(struct bpf_lru_list,next_inactive_rotation)==56,"canonical LRU layout");
_Static_assert(sizeof(struct bpf_lru_node)==24 && offsetof(struct bpf_lru_node,type)==18 &&
               offsetof(struct bpf_lru_node,pending_free)==20,"canonical node layout");
extern void native_lru(struct bpf_lru_list *,struct bpf_lru_node *,struct list_head *,unsigned);
static void init(struct list_head *h) {h->next=h->prev=h;}
static void add(struct list_head *new,struct list_head *prev,struct list_head *next) {
  /* Linux __list_add store order, including the write through loaded next. */
  next->prev=new;new->next=next;new->prev=prev;prev->next=new;
}
int main(void) {
  for(unsigned mode=0;mode<2;mode++)for(unsigned input=0;input<64;input++) {
    struct list_head nodes[3];struct bpf_lru_list lru={};struct bpf_lru_node node={};
    for(unsigned i=0;i<3;i++){init(nodes+i);init(lru.lists+i);}
    add(nodes+1,nodes,nodes);
    node.type=input&1;node.ref=(input>>1)&1;node.pending_free=(input>>2)&1;node.cpu=(input>>3)&7;
    add(&node.list,lru.lists+node.type,lru.lists+node.type);
    lru.counts[node.type]=1;lru.next_inactive_rotation=input&8 && node.type==1?&node.list:lru.lists+1;
    if(mode==0)native_lru(&lru,&node,lru.lists+2,2);
    else add(nodes+2,nodes,nodes->next);
    struct list_head *known[]={nodes,nodes+1,nodes+2,lru.lists,lru.lists+1,lru.lists+2,&node.list};
    uint64_t state[24]={};unsigned at=0;
    for(unsigned i=0;i<7;i++) {
      struct list_head *edges[]={known[i]->next,known[i]->prev};
      for(unsigned e=0;e<2;e++) {
        uint64_t index=-1;for(unsigned j=0;j<7;j++)if(edges[e]==known[j])index=j;
        state[at++]=index;
      }
    }
    state[14]=lru.counts[0];state[15]=lru.counts[1];state[16]=-1;
    for(unsigned i=0;i<7;i++)if(lru.next_inactive_rotation==known[i])state[16]=i;
    state[17]=node.cpu;state[18]=node.type;state[19]=node.ref;state[20]=node.pending_free;
    printf("NATIVE_EFFECT case=%s input=%u state=",mode?"insertion":"lru",input);
    for(unsigned i=0;i<24;i++)printf("%s%llu",i?",":"",(unsigned long long)state[i]);
    puts("");
  }
  return 0;
}
