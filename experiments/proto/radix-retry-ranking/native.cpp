// SPDX-License-Identifier: GPL-2.0-only
// Private canonical-layout paths and synchronous writer schedules, not an RCU test.
#include <cstdint>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <vector>
struct root { uint32_t lock,flags; void *head; };
struct node { uint8_t shift,offset,count,nvalues; node *parent; root *array;
 uintptr_t private_list[2]; void *slots[64]; uint64_t marks[3]; };
static_assert(sizeof(root)==16 && offsetof(root,head)==8);
static_assert(sizeof(node)==576 && offsetof(node,slots)==40 && offsetof(node,shift)==0);
extern "C" void *saved_lookup(root*,uint64_t,node**,void***);
extern "C" void *observed_lookup(root*,uint64_t,node**,void***);
static void *tag(node *n){return (void*)((uintptr_t)n|2);}
static bool internal(void *n){return ((uintptr_t)n&3)==2;}
static node *untag(void *n){return (node*)((uintptr_t)n&~uintptr_t(3));}
static void *const retry=(void*)1026;
struct event { void *address,*value; bool operator==(const event&o)const{return address==o.address && value==o.value;} };
struct fixture { root r; node nodes[2][11]; uint64_t payload[2]; unsigned depth,remaining,final_kind; void **active_slot;
 std::vector<event> events;
 void reset(unsigned d,unsigned repeats,unsigned final) {
  memset(&r,0,sizeof(r));memset(nodes,0,sizeof(nodes));depth=d;remaining=repeats;final_kind=final;
  for(unsigned g=0;g<2;++g)for(unsigned i=0;i<d;++i) {
   nodes[g][i].shift=(d-i-1)*6;nodes[g][i].array=&r;
   nodes[g][i].parent=i?&nodes[g][i-1]:nullptr;
   nodes[g][i].slots[0]=i+1<d?tag(&nodes[g][i+1]):(void*)&payload[0];
  }
  r.head=tag(&nodes[0][0]);active_slot=&nodes[0][d-1].slots[0];events.clear();events.reserve(10000);
 }
 void publish_final() {if(final_kind==1)r.head=&payload[0];else if(final_kind==2)r.head=nullptr;}
};
static fixture f;
extern "C" void *observed_load(void *address) {
 if(address==f.active_slot && f.remaining) {
  unsigned g=f.active_slot==&f.nodes[0][f.depth-1].slots[0]?1:0;
  f.nodes[g][f.depth-1].slots[0]=&f.payload[0];
  f.r.head=tag(&f.nodes[g][0]); // Publish replacement before poisoning the old slot.
  if(--f.remaining==0)f.publish_final();
  *f.active_slot=retry;f.active_slot=&f.nodes[g][f.depth-1].slots[0];
 }
 void *value=*(void *volatile*)address;f.events.push_back({address,value});return value;
}
enum { START,DESCEND,FINISH,DONE,ABORT };
struct cursor { root *r;uint64_t index;void *n;node *parent;void **slot;void *answer;unsigned phase; };
static_assert(sizeof(cursor)==56);
static void action(cursor &c,node **outnode,void ***outslot,int wrong,unsigned &descents) {
 if(c.phase==START) {
  if(wrong!=2){c.parent=nullptr;c.slot=&c.r->head;}
  c.n=observed_load(&c.r->head);
  uint64_t maximum=internal(c.n)?(uint64_t(64)<<untag(c.n)->shift)-1:0;
  if(c.index>maximum){c.answer=nullptr;c.phase=DONE;return;}
  c.phase=internal(c.n)?DESCEND:FINISH;return;
 }
 if(c.phase==DESCEND) {
  if(wrong==1 && descents>=f.depth){c.phase=ABORT;return;}
  ++descents;c.parent=untag(c.n);unsigned offset=(c.index>>c.parent->shift)&63;
  c.slot=&c.parent->slots[offset];c.n=observed_load(c.slot);
  if(c.n==retry)c.phase=START;
  else c.phase=!c.parent->shift || !internal(c.n)?FINISH:DESCEND;
  return;
 }
 if(c.phase==FINISH) {
  if(outnode)*outnode=c.parent;if(outslot)*outslot=c.slot;
  c.answer=c.n;c.phase=DONE;
 }
}
static int value_id(void *p) {if(!p)return 0;if(p==&f.payload[0])return 1;if(p==&f.payload[1])return -1;return -2;}
static int parent_id(node *p) {if(!p)return 0;if((void*)p==&f.payload[1])return -1;
 for(unsigned g=0;g<2;++g)for(unsigned i=0;i<f.depth;++i)if(p==&f.nodes[g][i])return 1+g*11+i;return -2;}
static int slot_id(void **p) {if(!p)return 0;if((void*)p==&f.payload[1])return -1;if(p==&f.r.head)return 1;
 for(unsigned g=0;g<2;++g)for(unsigned i=0;i<f.depth;++i)for(unsigned j=0;j<64;++j)
  if(p==&f.nodes[g][i].slots[j])return 2+g*704+i*64+j;return -2;}
struct result {int answer,parent,slot,status;unsigned calls,pending,descents,publish_bad;std::vector<event> events;};
static result stepped(unsigned depth,unsigned repeats,unsigned final,uint64_t index,unsigned mask,unsigned budget,int wrong) {
 f.reset(depth,repeats,final);cursor c={&f.r,index,nullptr,nullptr,&f.r.head,nullptr,START};
 node *parent=(node*)&f.payload[1];void **slot=(void**)&f.payload[1];unsigned calls=0,pending=0,descents=0,publish_bad=0;
 while(c.phase!=DONE && c.phase!=ABORT && calls<200000) {
  ++calls;for(unsigned n=0;n<budget && c.phase!=DONE && c.phase!=ABORT;++n)action(c,mask&1?&parent:nullptr,mask&2?&slot:nullptr,wrong,descents);
  if(c.phase!=DONE && c.phase!=ABORT) {
   ++pending;if(parent!=(node*)&f.payload[1] || slot!=(void**)&f.payload[1])++publish_bad;
   cursor next=c;memset(&c,0,sizeof(c));c=next;
  }
 }
 return {value_id(c.answer),parent_id(parent),slot_id(slot),c.phase==DONE?0:c.phase==ABORT?1:2,calls,pending,descents,publish_bad,f.events};
}
int main() {
 unsigned rows=0,bad=0,cap_bad=0,reset_bad=0,stable_bad=0;unsigned long long total_pending=0;
 printf("depth,retries,final_kind,index,output_mask,budget,answer,parent,slot,calls,pending,descents,events,trace_match,output_match,publish_bad,cap_status,cap_diff,missing_reset_diff,stable_match\n");
 for(unsigned depth:{1,2,3,6,11})for(unsigned final:{0,1,2})for(unsigned repeats:{0,1,5,65,257})
 for(uint64_t index:{uint64_t(0),uint64_t(1),uint64_t(63),uint64_t(64),UINT64_MAX})for(unsigned mask=0;mask<4;++mask) {
  f.reset(depth,repeats,final);node *parent=(node*)&f.payload[1];void **slot=(void**)&f.payload[1];
  void *answer=observed_lookup(&f.r,index,mask&1?&parent:nullptr,mask&2?&slot:nullptr);
  result want={value_id(answer),parent_id(parent),slot_id(slot),0,0,0,0,0,f.events};
  // Original uninstrumented IR on the final stable layout, with fresh outputs.
  node *sp=(node*)&f.payload[1];void **ss=(void**)&f.payload[1];
  void *sa=saved_lookup(&f.r,index,mask&1?&sp:nullptr,mask&2?&ss:nullptr);
  bool stable=value_id(sa)==want.answer && parent_id(sp)==want.parent && slot_id(ss)==want.slot;
  stable_bad+=!stable;
  for(unsigned budget:{1,4,16}) {
   auto got=stepped(depth,repeats,final,index,mask,budget,0);
   bool trace=got.events==want.events,out=got.answer==want.answer && got.parent==want.parent && got.slot==want.slot && got.status==0;
   auto cap=stepped(depth,repeats,final,index,mask,budget,1),reset=stepped(depth,repeats,final,index,mask,budget,2);
   bool cd=cap.status!=0 || cap.answer!=want.answer || cap.parent!=want.parent || cap.slot!=want.slot;
   bool rd=reset.status!=0 || reset.answer!=want.answer || reset.parent!=want.parent || reset.slot!=want.slot;
   bad+=!trace || !out || got.publish_bad;cap_bad+=cd;reset_bad+=rd;total_pending+=got.pending;++rows;
   printf("%u,%u,%u,%llu,%u,%u,%d,%d,%d,%u,%u,%u,%zu,%d,%d,%u,%d,%d,%d,%d\n",depth,repeats,final,(unsigned long long)index,mask,budget,got.answer,got.parent,got.slot,got.calls,got.pending,got.descents,got.events.size(),trace,out,got.publish_bad,cap.status,cd,rd,stable);
  }
 }
 fprintf(stderr,"rows=%u bad=%u cap_bad=%u missing_reset_bad=%u stable_bad=%u pending=%llu cursor_bytes=%zu\n",rows,bad,cap_bad,reset_bad,stable_bad,total_pending,sizeof(cursor));
 return bad || stable_bad?1:0;
}
