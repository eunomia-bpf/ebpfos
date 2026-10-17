// SPDX-License-Identifier: GPL-2.0-only
// Original saved caller/callee versus LLVM inlining and actual loop cuts.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <vector>
using U=uint64_t;
extern "C" {
 uint32_t defrag_mode=0;
 U __cpu_online_mask=0,__per_cpu_offset[8]={};
 bool saved_pgdat_original(uint32_t,int32_t,U*);
 U saved_pgdat_1(U*);U saved_pgdat_4(U*);U saved_pgdat_16(U*);
}
struct Fixture {alignas(64) unsigned char zones[3][ZONE_BYTES];alignas(64) unsigned char nodes[3][11][4][LIST_BYTES];alignas(64) int8_t cpu[3][8][16];};
static void put(void *p,U value){memcpy(p,&value,8);}
struct Read {U address,value,width;bool operator==(const Read &r)const{return address==r.address&&value==r.value&&width==r.width;}};
static std::vector<Read> reads;
extern "C" void proto_before_read(void*,U){}
extern "C" void proto_read(void *p,U v,U w){reads.push_back({reinterpret_cast<U>(p),v,w});}
static void init(Fixture &f,unsigned profile){
 memset(&f,0,sizeof(f));
 for(unsigned z=0;z<3;z++){
  auto *zone=f.zones[z];put(zone+ZONE_BOOST,0);put(zone+16,128);put(zone+ZONE_HIGHATOMIC,5);
  for(unsigned c=0;c<3;c++)put(zone+ZONE_RESERVE+8*c,64*c);
  // Profiles select population and whether success is early, late or absent.
  unsigned population=profile==0?0:profile==1?1:profile==2?2:profile==3?4:7;
  put(zone+ZONE_MANAGED,(population&(1U<<z))?1024:0);
  int64_t free=profile==4?0:profile==5?(z==0?4096:0):profile==6?(z==1?4096:0):profile==7?(z==2?4096:0):profile==8?150:profile==9?-1:4096;
  put(zone+ZONE_VMSTAT,U(free));put(zone+ZONE_VMSTAT+8,profile==8?512:0);
  put(zone+ZONE_DRIFT,profile>=8?512:0);put(zone+ZONE_PERCPU,reinterpret_cast<U>(f.cpu[z]));
  for(unsigned cpu=0;cpu<8;cpu++){f.cpu[z][cpu][0]=profile==8?20:profile==9?-2:0;f.cpu[z][cpu][1]=-3;}
  unsigned found=profile==7?10:profile==6?5:profile==5?1:10;
  for(unsigned order=0;order<11;order++){
   auto *area=zone+ZONE_AREA+order*AREA_BYTES;put(area+AREA_NR,order==found?1:0);
   for(unsigned mt=0;mt<4;mt++){auto *head=area+mt*LIST_BYTES;put(head,reinterpret_cast<U>(head));put(head+8,reinterpret_cast<U>(head));}
  }
  auto *head=zone+ZONE_AREA+found*AREA_BYTES;auto *node=f.nodes[z][found][0];put(head,reinterpret_cast<U>(node));put(head+8,reinterpret_cast<U>(node));put(node,reinterpret_cast<U>(head));put(node+8,reinterpret_cast<U>(head));
 }
}
static bool reference(unsigned profile,unsigned order,int cls,unsigned defrag,U mask){
 if(cls<0)return true;unsigned population=profile==0?0:profile==1?1:profile==2?2:profile==3?4:7;bool populated=false;
 for(int z=0;z<=cls;z++)if(population&(1U<<z)){
  populated=true;int64_t free=profile==4?0:profile==5?(z==0?4096:0):profile==6?(z==1?4096:0):profile==7?(z==2?4096:0):profile==8?150:profile==9?-1:4096;
  bool blocks=order&&defrag;free=blocks?(profile==8?512:0):free;
  if(profile>=8&&std::max<int64_t>(free,0)<512)for(unsigned cpu=0;cpu<8;cpu++)if(mask&(U(1)<<cpu))free+=blocks?-3:profile==8?20:-2;
  free=std::max<int64_t>(free,0);int64_t usable=free-int64_t((U(1)<<order)-1)-5;
  unsigned found=profile==7?10:profile==6?5:profile==5?1:10;
  if(usable>128+64*cls && (!order||order<=found))return true;
 }
 return !populated;
}
struct Guarded {U before=0x1234;std::array<U,STATE_SLOTS> state{};U after=0x5678;};
int main(){
 Fixture f;unsigned errors=0,cases=0;U allpending=0;
 for(unsigned cpu=0;cpu<8;cpu++)__per_cpu_offset[cpu]=cpu*16;
 std::printf("profile,order,class,defrag,mask,quantum,source,reference,answer,correct,trace_equal,first_status,calls,pending,caller_pending,callee_pending,relocation_errors,done_stable,invalid_stable,null_checked,canary_ok,pending_as_false_wrong,source_reads\n");
 const unsigned orders[]={0,1,2,5,10,11,31};const U masks[]={0,1,0x55,0xff};
 for(unsigned profile=0;profile<10;profile++)for(unsigned order:orders)for(int cls:{-1,0,1,2})for(unsigned defrag:{0,1})for(U mask:masks){
  init(f,profile);defrag_mode=defrag;__cpu_online_mask=mask;U zone=reinterpret_cast<U>(f.zones);reads.clear();bool original=saved_pgdat_original(order,cls,&zone);auto expected=reads;bool model=reference(profile,order,cls,defrag,mask);
  for(unsigned q:{1,4,16}){
   auto step=q==1?saved_pgdat_1:q==4?saved_pgdat_4:saved_pgdat_16;auto record=std::make_unique<Guarded>();record->state[0]=order;record->state[1]=uint32_t(cls);record->state[2]=zone;
   reads.clear();U status=0,first=99,pending=0,callerPending=0,calleePending=0;unsigned calls=0,reloc=0;bool canary=true;
   while(status==0&&calls<1000){status=step(record->state.data());calls++;if(calls==1)first=status;canary&=record->before==0x1234&&record->after==0x5678;
    if(status==0){pending++;U phase=record->state[3];if(phase==CALLEE_PHASE_A||phase==CALLEE_PHASE_B)calleePending++;else callerPending++;
     auto fresh=std::make_unique<Guarded>(*record);reloc+=fresh.get()==record.get();record.swap(fresh);
    }
   }
   bool trace=reads==expected;U answer=record->state[4];bool correct=status==1&&answer==original&&original==model&&trace;auto doneCopy=*record;size_t readCount=reads.size();bool done=step(record->state.data())==1&&memcmp(&doneCopy,record.get(),sizeof(doneCopy))==0&&reads.size()==readCount;
   record->state[3]=99;auto invalidCopy=*record;bool invalid=step(record->state.data())==2&&memcmp(&invalidCopy,record.get(),sizeof(invalidCopy))==0&&reads.size()==readCount;bool null=step(nullptr)==2&&reads.size()==readCount;
   bool wrong=first==0 && original;errors+=!correct||!done||!invalid||!null||!canary||reloc;cases++;allpending+=pending;
   std::printf("%u,%u,%d,%u,%llu,%u,%u,%u,%llu,%u,%u,%llu,%u,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%zu\n",profile,order,cls,defrag,(unsigned long long)mask,q,original,model,(unsigned long long)answer,correct,trace,(unsigned long long)first,calls,(unsigned long long)pending,(unsigned long long)callerPending,(unsigned long long)calleePending,reloc,done,invalid,null,canary,wrong,expected.size());
  }
 }
 std::fprintf(stderr,"cases=%u errors=%u pending=%llu state_slots=%u\n",cases,errors,(unsigned long long)allpending,STATE_SLOTS);return errors?1:0;
}
