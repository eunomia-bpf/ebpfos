// SPDX-License-Identifier: GPL-2.0-only
// Run the saved LLVM bodies on private objects with their emitted layouts.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
extern "C" bool saved_hrtimer_original(uint64_t*);
extern "C" uint64_t saved_hrtimer_1(uint64_t*);
extern "C" uint64_t saved_hrtimer_4(uint64_t*);
extern "C" uint64_t saved_hrtimer_16(uint64_t*);
using Fn=uint64_t(*)(uint64_t*);
struct Fixture {
 alignas(64) unsigned char timer[TIMER_BYTES]={};
 alignas(64) unsigned char base[2][BASE_BYTES]={};
 unsigned kind=0,hold=0,sequenceReads=0,baseReads=0,changed=0;
};
struct Read {uintptr_t address;uint64_t value,width;bool operator==(const Read &b)const{return address==b.address&&value==b.value&&width==b.width;}};
static Fixture *current=nullptr;static std::vector<Read> trace;
static void put64(void *p,uint64_t value){memcpy(p,&value,8);}static void put32(void *p,uint32_t value){memcpy(p,&value,4);}
static void init(Fixture &f,unsigned kind,unsigned hold) {
 memset(f.timer,0,sizeof(f.timer));memset(f.base,0,sizeof(f.base));f.kind=kind;f.hold=hold;f.sequenceReads=f.baseReads=f.changed=0;current=&f;trace.clear();
 put64(f.timer+TIMER_BASE_OFFSET,(uintptr_t)f.base[0]);
 if(kind==1||kind==4)f.timer[TIMER_STATE_OFFSET]=1;
 if(kind==2||kind==5||kind==6)put64(f.base[0]+BASE_RUNNING_OFFSET,(uintptr_t)f.timer);
 if(kind>=3&&kind<=6||kind==10)put32(f.base[0]+BASE_SEQ_OFFSET,1);
 if(kind==8)put64(f.base[1]+BASE_RUNNING_OFFSET,(uintptr_t)f.timer);
}
extern "C" void proto_before_read(void *p,uint64_t width) {
 auto &f=*current;
 if(p==f.timer+TIMER_BASE_OFFSET&&width==64) {
  ++f.baseReads;if(f.kind==8&&f.baseReads==2&&!f.changed){put64(f.timer+TIMER_BASE_OFFSET,(uintptr_t)f.base[1]);f.changed=1;}
 }
 if(p==f.base[0]+BASE_SEQ_OFFSET&&width==32) {
  ++f.sequenceReads;
  if(f.kind==6&&!f.changed){put64(f.timer+TIMER_BASE_OFFSET,(uintptr_t)f.base[1]);f.changed=1;}
  if(f.kind>=3&&f.kind<=6&&f.sequenceReads==f.hold+1)put32(f.base[0]+BASE_SEQ_OFFSET,2);
  if(f.kind==7&&f.sequenceReads==2&&!f.changed){put32(f.base[0]+BASE_SEQ_OFFSET,2);put64(f.base[0]+BASE_RUNNING_OFFSET,(uintptr_t)f.timer);f.changed=1;}
 }
 if(p==f.timer+TIMER_STATE_OFFSET&&f.kind==9&&!f.changed) {put32(f.base[0]+BASE_SEQ_OFFSET,2);f.timer[TIMER_STATE_OFFSET]=1;f.changed=1;}
}
extern "C" void proto_read(void *p,uint64_t value,uint64_t width){trace.push_back({(uintptr_t)p,value,width});}
struct Result {uint64_t status=0,answer=0;unsigned calls=0,pending=0,outer=0,inner=0,relocationErrors=0;bool stable=false,invalid=false,null=false,canary=true;};
static Result run(Fixture &f,Fn fn,bool restart=false) {
 std::vector<uint64_t> state(STATE_SLOTS+1);state[0]=(uintptr_t)f.timer;state.back()=0xfeed0123456789abULL;Result r;
 while(!r.status&&r.calls<10000) {
  ++r.calls;r.status=fn(state.data());
  if(!r.status){++r.pending;r.outer+=state[2]==1;r.inner+=state[2]==2;
   auto *old=state.data();std::vector<uint64_t> moved(state);std::fill(state.begin(),state.end(),0);state.swap(moved);r.relocationErrors+=state.data()==old;
   if(restart)state[2]=0;
  }
 }
 r.answer=state[3];r.canary=state.back()==0xfeed0123456789abULL;
 if(r.status==1) {
  auto before=state;auto reads=trace.size();r.stable=fn(state.data())==1&&state==before&&trace.size()==reads;
  state[2]=99;before=state;reads=trace.size();r.invalid=fn(state.data())==2&&state==before&&trace.size()==reads;
  r.null=fn(nullptr)==2&&trace.size()==reads;
 }
 return r;
}
int main() {
 Fn functions[]={saved_hrtimer_1,saved_hrtimer_4,saved_hrtimer_16};unsigned quanta[]={1,4,16};Fixture f;
 unsigned errors=0,rows=0;uint64_t pending=0;unsigned pendingTrue=0,wrongAnswer=0,wrongTrace=0;
 printf("kind,hold,quantum,expected,source,answer,status,calls,pending,outer_pending,inner_pending,source_reads,trace_equal,done_stable,invalid_stable,null_checked,canary_ok,relocation_errors,wrong_status,wrong_calls,wrong_answer,wrong_trace_equal,correct\n");
 for(unsigned kind=0;kind<10;++kind)for(unsigned hold:{1,17,65,257}) {
  init(f,kind,hold);uint64_t tail[]={(uintptr_t)f.timer};bool source=saved_hrtimer_original(tail);auto expectedTrace=trace;bool expected=kind!=0&&kind!=3;
  for(unsigned q=0;q<3;++q) {
   init(f,kind,hold);auto result=run(f,functions[q]);bool equal=trace==expectedTrace;
   init(f,kind,hold);auto wrong=run(f,functions[q],true);bool wrongEqual=trace==expectedTrace;
   bool ok=result.status==1&&result.answer==source&&source==expected&&equal&&result.stable&&result.invalid&&result.null&&result.canary&&!result.relocationErrors;
   errors+=!ok;++rows;pending+=result.pending;pendingTrue+=result.pending>0&&result.answer==1;wrongAnswer+=wrong.status==1&&wrong.answer!=source;wrongTrace+=!wrongEqual;
   printf("%u,%u,%u,%d,%d,%llu,%llu,%u,%u,%u,%u,%zu,%d,%d,%d,%d,%d,%u,%llu,%u,%llu,%d,%d\n",kind,hold,quanta[q],expected,source,(unsigned long long)result.answer,(unsigned long long)result.status,result.calls,result.pending,result.outer,result.inner,expectedTrace.size(),equal,result.stable,result.invalid,result.null,result.canary,result.relocationErrors,(unsigned long long)wrong.status,wrong.calls,(unsigned long long)wrong.answer,wrongEqual,ok);
  }
 }
 FILE *open=fopen("/output/permanent-odd.csv","w");if(!open)return 2;
 fprintf(open,"quantum,groups,status,phase,sequence_reads,source_reads,answer_untouched,correct\n");
 for(unsigned q=0;q<3;++q) {
  init(f,10,0);std::vector<uint64_t> state(STATE_SLOTS);state[0]=(uintptr_t)f.timer;state[3]=0xabcdef0123456789ULL;uint64_t status=0;
  for(unsigned n=0;n<64;++n){status=functions[q](state.data());if(status)break;}
  bool ok=status==0&&state[2]==2&&state[3]==0xabcdef0123456789ULL;errors+=!ok;
  fprintf(open,"%u,64,%llu,%llu,%u,%zu,%d,%d\n",quanta[q],(unsigned long long)status,(unsigned long long)state[2],f.sequenceReads,trace.size(),state[3]==0xabcdef0123456789ULL,ok);
 }
 fclose(open);fprintf(stderr,"rows=%u errors=%u pending=%llu pending_true=%u wrong_answers=%u wrong_traces=%u state_slots=%u state_bytes=%u permanent_odd=3\n",rows,errors,(unsigned long long)pending,pendingTrue,wrongAnswer,wrongTrace,STATE_SLOTS,STATE_SLOTS*8);return errors?1:0;
}
