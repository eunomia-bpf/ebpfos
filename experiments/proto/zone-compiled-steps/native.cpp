// SPDX-License-Identifier: GPL-2.0-only
// Native builds of saved LLVM bodies, private original-layout objects in KVM.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
extern "C" bool saved_zone_original(uint32_t,uint64_t,int32_t,uint32_t,uint64_t*);
extern "C" uint64_t saved_zone_1(uint64_t*);
extern "C" uint64_t saved_zone_4(uint64_t*);
extern "C" uint64_t saved_zone_16(uint64_t*);
using Fn=uint64_t(*)(uint64_t*);
struct Fixture {alignas(64) unsigned char zone[ZONE_BYTES];alignas(64) unsigned char nodes[11][4][LIST_BYTES];};
struct Read {uintptr_t address;uint64_t value,width;bool operator==(const Read &b)const{return address==b.address&&value==b.value&&width==b.width;}};
static std::vector<Read> trace;static uint64_t *mutateInput=nullptr;static Fixture *replacement=nullptr;static size_t mutateAt=0;static unsigned mutations=0;
static void put64(void *p,uint64_t x){memcpy(p,&x,8);}
static void init(Fixture &f,unsigned pattern) {
 memset(&f,0,sizeof(f));put64(f.zone+ZONE_HIGHATOMIC_OFFSET,5);
 for(unsigned c=0;c<3;++c)put64(f.zone+ZONE_RESERVE_OFFSET+8*c,64*c);
 for(unsigned o=0;o<11;++o) {
  auto *area=f.zone+ZONE_FREE_AREA_OFFSET+o*AREA_BYTES;put64(area+AREA_NR_FREE_OFFSET,pattern?1:0);
  for(unsigned mt=0;mt<4;++mt) {auto *head=area+mt*LIST_BYTES;put64(head,(uintptr_t)head);put64(head+8,(uintptr_t)head);}
 }
 if(pattern>=2) {
  const unsigned foundOrders[]={1,5,10};unsigned o=foundOrders[(pattern-2)/4],mt=(pattern-2)%4;
  auto *head=f.zone+ZONE_FREE_AREA_OFFSET+o*AREA_BYTES+mt*LIST_BYTES;auto *node=f.nodes[o][mt];
  put64(head,(uintptr_t)node);put64(head+8,(uintptr_t)node);put64(node,(uintptr_t)head);put64(node+8,(uintptr_t)head);
 }
}
static void replaceInputs(uint64_t *p) {p[0]=0;p[1]=0;p[2]=0;p[3]=0;p[4]=(uintptr_t)replacement->zone;p[5]=0;}
extern "C" void proto_before_read(void*,uint64_t) {if(mutateInput&&trace.size()==mutateAt){replaceInputs(mutateInput);mutateInput=nullptr;++mutations;}}
extern "C" void proto_read(void *p,uint64_t value,uint64_t width){trace.push_back({(uintptr_t)p,value,width});}
static bool oracle(unsigned pattern,unsigned order,uint64_t mark,unsigned cls,unsigned flags,int64_t pages) {
 int64_t unusable=(uint64_t(1)<<order)-1;if(!(flags&568))unusable+=5;
 int64_t min=mark;if(flags&568){if(flags&32){min-=min/2;if(flags&16)min-=min/4;}if(flags&8)min-=min/2;}
 if(pages-unusable<=min+64*cls)return false;if(!order)return true;
 if(pattern<2)return false;const unsigned foundOrders[]={1,5,10};unsigned found=foundOrders[(pattern-2)/4],mt=(pattern-2)%4;
 return order<=found&&(mt<3||(flags&520));
}
struct Result {uint64_t status=0,answer=0;unsigned calls=0,pending=0,outer=0,inner=0,relocation=0;size_t firstReads=0;bool done=false,invalid=false,null=false,canary=false,mutated=false;};
static Result run(const uint64_t *input,Fn fn,bool change=false,bool restart=false) {
 std::vector<uint64_t> state(STATE_SLOTS+1);std::copy(input,input+6,state.begin());state.back()=0xfeed0123456789abULL;Result r;
 while(!r.status&&r.calls<1000) {
  ++r.calls;r.status=fn(state.data());
  if(!r.status){++r.pending;r.outer+=state[6]==1;r.inner+=state[6]==2;
   if(r.pending==1){r.firstReads=trace.size();if(change){replaceInputs(state.data());r.mutated=true;}}
   auto *old=state.data();std::vector<uint64_t> moved(state);std::fill(state.begin(),state.end(),0);state.swap(moved);r.relocation+=state.data()==old;
   if(restart)state[6]=0;
  }
 }
 r.answer=state[7];r.canary=state.back()==0xfeed0123456789abULL;
 if(r.status==1) {auto before=state;size_t n=trace.size();r.done=fn(state.data())==1&&state==before&&trace.size()==n;state[6]=99;before=state;r.invalid=fn(state.data())==2&&state==before&&trace.size()==n;r.null=fn(nullptr)==2&&trace.size()==n;}
 return r;
}
int main() {
 Fixture f,other;init(other,0);replacement=&other;Fn fn[]={saved_zone_1,saved_zone_4,saved_zone_16};unsigned q[]={1,4,16};unsigned rows=0,errors=0;uint64_t pending=0;
 const unsigned flagsList[]={0,8,16,32,48,512,568};const unsigned orders[]={0,1,2,3,4,5,6,7,8,9,10,11,31};
 const int64_t pages[]={-1,128,4096,0};const uint64_t marks[]={0,128,128,0};
 printf("pattern,order,class,flags,pair,quantum,source,oracle,answer,status,calls,pending,outer_pending,inner_pending,source_reads,trace_equal,done_stable,invalid_stable,null_checked,canary_ok,relocation_errors,correct\n");
 for(unsigned pattern=0;pattern<14;++pattern)for(unsigned order:orders)for(unsigned cls=0;cls<3;++cls)for(unsigned flags:flagsList)for(unsigned pair=0;pair<4;++pair) {
  init(f,pattern);uint64_t input[]={order,marks[pair],cls,flags,(uintptr_t)f.zone,(uint64_t)pages[pair]};trace.clear();
  bool source=saved_zone_original(order,marks[pair],cls,flags,input+4);auto expectedTrace=trace;bool expected=oracle(pattern,order,marks[pair],cls,flags,pages[pair]);
  for(unsigned k=0;k<3;++k){trace.clear();auto r=run(input,fn[k]);bool equal=trace==expectedTrace;
   bool ok=r.status==1&&r.answer==source&&source==expected&&equal&&r.done&&r.invalid&&r.null&&r.canary&&!r.relocation;errors+=!ok;++rows;pending+=r.pending;
   printf("%u,%u,%u,%u,%u,%u,%d,%d,%llu,%llu,%u,%u,%u,%u,%zu,%d,%d,%d,%d,%d,%u,%d\n",pattern,order,cls,flags,pair,q[k],source,expected,(unsigned long long)r.answer,(unsigned long long)r.status,r.calls,r.pending,r.outer,r.inner,expectedTrace.size(),equal,r.done,r.invalid,r.null,r.canary,r.relocation,ok);
  }
 }
 FILE *out=fopen("/output/mutations.csv","w");if(!out)return 2;
 fprintf(out,"quantum,first_group_reads,source,answer,status,mutated,source_hook_mutations,trace_equal,pending,relocation_errors,wrong_status,wrong_answer,wrong_trace_equal,correct\n");
 for(unsigned k=0;k<3;++k) {
  init(f,10);uint64_t input[]={1,128,0,0,(uintptr_t)f.zone,4096};trace.clear();auto baseline=run(input,fn[k]);
  uint64_t captured[6];std::copy(input,input+6,captured);trace.clear();mutateInput=captured;mutateAt=baseline.firstReads;mutations=0;
  bool source=saved_zone_original(captured[0],captured[1],captured[2],captured[3],captured+4);auto expectedTrace=trace;unsigned nmut=mutations;mutateInput=nullptr;
  trace.clear();auto r=run(input,fn[k],true);bool equal=trace==expectedTrace;trace.clear();auto wrong=run(input,fn[k],true,true);bool wrongEqual=trace==expectedTrace;
  bool ok=baseline.pending>0&&source&&r.status==1&&r.answer==source&&equal&&r.mutated&&nmut==1&&!r.relocation&&wrong.status==1&&wrong.answer==0&&!wrongEqual;errors+=!ok;
  fprintf(out,"%u,%zu,%d,%llu,%llu,%d,%u,%d,%u,%u,%llu,%llu,%d,%d\n",q[k],baseline.firstReads,source,(unsigned long long)r.answer,(unsigned long long)r.status,r.mutated,nmut,equal,r.pending,r.relocation,(unsigned long long)wrong.status,(unsigned long long)wrong.answer,wrongEqual,ok);
 }
 fclose(out);fprintf(stderr,"rows=%u errors=%u pending=%llu state_slots=%u state_bytes=%u mutations=3\n",rows,errors,(unsigned long long)pending,STATE_SLOTS,STATE_SLOTS*8);return errors?1:0;
}
