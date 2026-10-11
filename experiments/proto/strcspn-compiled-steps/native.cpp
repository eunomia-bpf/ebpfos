// SPDX-License-Identifier: GPL-2.0-only
#include <array>
#include <algorithm>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>
#include <utility>
extern "C" uint64_t saved_strcspn_original(uint64_t*);
extern "C" uint64_t saved_strcspn_1(uint64_t*);
extern "C" uint64_t saved_strcspn_4(uint64_t*);
extern "C" uint64_t saved_strcspn_16(uint64_t*);
static std::vector<std::pair<uintptr_t,uint64_t>> reads;
static char *mutationTarget=nullptr;static size_t mutationAfter=0;
extern "C" void proto_read(void *p,uint64_t byte){reads.emplace_back((uintptr_t)p,byte);if(mutationTarget&&reads.size()==mutationAfter)*mutationTarget='d';}
static unsigned oracle(const std::string &s,const std::string &r) {
 bool set[256]={};for(unsigned char b:r)set[b]=true;
 unsigned i=0;while(i<s.size()&&!set[(unsigned char)s[i]])++i;return i;
}
int main() {
 std::vector<std::string> inputs={""};
 for(unsigned len=1,power=3;len<=3;++len,power*=3)for(unsigned code=0;code<power;++code) {
  unsigned x=code;std::string s;for(unsigned j=0;j<len;++j){s.push_back('a'+x%3);x/=3;}inputs.push_back(s);
 }
 inputs.push_back(std::string(17,'d'));inputs.push_back(std::string(65,'d'));inputs.push_back(std::string(257,'d'));
 inputs.push_back(std::string(256,'d')+'a');inputs.push_back(std::string(1,(char)0x80)+std::string(1,(char)0xff)+'a');inputs.push_back(std::string(64,'a')+'b');
 using Fn=uint64_t(*)(uint64_t*);Fn functions[]={saved_strcspn_1,saved_strcspn_4,saved_strcspn_16};unsigned quanta[]={1,4,16};
 unsigned errors=0,rows=0,cycles=0;uint64_t totalpending=0,totalreads=0;
 printf("s,r,quantum,s_len,r_len,oracle,original,answer,status,calls,pending,outer_pending,inner_pending,reads,trace_equal,done_stable,invalid_stable,wrong_cycle,canary_ok,relocation_errors,correct\n");
 for(unsigned i=0;i<inputs.size();++i)for(unsigned j=0;j<inputs.size();++j) {
  uint64_t tail[]={(uintptr_t)inputs[i].c_str(),(uintptr_t)inputs[j].c_str()};reads.clear();auto original=saved_strcspn_original(tail);auto expectedReads=reads;auto want=oracle(inputs[i],inputs[j]);
  for(unsigned q=0;q<3;++q) {
   // 64 slots exceed the emitted record; end canary detects overrun.
   std::vector<uint64_t> state(65);state[0]=tail[0];state[1]=tail[1];state[64]=0xfeed0123456789abULL;
   unsigned calls=0,pending=0,outer=0,inner=0,relocationErrors=0;uint64_t status=0;reads.clear();
   while(status==0&&calls<200000) {
    ++calls;status=functions[q](state.data());
    if(!status) {++pending;outer+=state[2]==1;inner+=state[2]==2;
     auto *oldAddress=state.data();std::vector<uint64_t> moved(state);
     std::fill(state.begin(),state.end(),0);state.swap(moved);relocationErrors+=state.data()==oldAddress;}
   }
   bool equal=reads==expectedReads;auto count=reads.size();bool canary=state[64]==0xfeed0123456789abULL;
   auto before=state;reads.clear();auto repeated=functions[q](state.data());bool stable=repeated==1&&state==before&&reads.empty();
   state[2]=99;before=state;reads.clear();auto invalid=functions[q](state.data());bool invalidStable=invalid==2&&state==before&&reads.empty();
   std::array<uint64_t,65> wrong={};wrong[0]=tail[0];wrong[1]=tail[1];reads.clear();auto first=functions[q](wrong.data());bool cycle=false;
   if(first==0) {wrong[2]=0;auto snapshot=wrong;auto second=functions[q](wrong.data());wrong[2]=0;cycle=second==0&&snapshot==wrong;}
   bool ok=status==1&&state[3]==want&&original==want&&equal&&stable&&invalidStable&&canary&&relocationErrors==0;
   errors+=!ok;cycles+=cycle;++rows;totalpending+=pending;totalreads+=count;
   printf("%u,%u,%u,%zu,%zu,%u,%llu,%llu,%llu,%u,%u,%u,%u,%zu,%d,%d,%d,%d,%d,%u,%d\n",i,j,quanta[q],inputs[i].size(),inputs[j].size(),want,(unsigned long long)original,(unsigned long long)state[3],(unsigned long long)status,calls,pending,outer,inner,count,equal,stable,invalidStable,cycle,canary,relocationErrors,ok);
  }
 }
 FILE *mutations=fopen("/output/mutations.csv","w");if(!mutations)return 2;
 fprintf(mutations,"kind,quantum,first_reads,source_answer,cut_answer,fresh_answer,trace_equal,null_status,correct\n");
 unsigned mutationErrors=0;
 for(unsigned q=0;q<3;++q) {
  std::string input(257,'d');input+='z';std::string reject(64,'a');reject+='z';
  std::array<uint64_t,65> state={};state[0]=(uintptr_t)input.c_str();state[1]=(uintptr_t)reject.c_str();
  reads.clear();auto first=functions[q](state.data());auto prefix=reads;auto frozen=state;auto nreads=reads.size();
  reject[0]='d';uint64_t status=first;unsigned calls=0;while(!status&&calls++<200000)status=functions[q](state.data());
  auto steppedReads=reads;auto answer=state[3];
  reject[0]='a';reads.clear();mutationTarget=reject.data();mutationAfter=nreads;
  uint64_t tail[]={(uintptr_t)input.c_str(),(uintptr_t)reject.c_str()};auto source=saved_strcspn_original(tail);mutationTarget=nullptr;
  bool equal=reads==steppedReads;frozen[2]=0;reads.clear();auto fresh=functions[q](frozen.data());auto nullStatus=functions[q](nullptr);
  bool correct=first==0&&status==1&&source==257&&answer==source&&equal&&fresh==1&&frozen[3]==0&&nullStatus==2;
  mutationErrors+=!correct;fprintf(mutations,"reject_first_byte,%u,%zu,%llu,%llu,%llu,%d,%llu,%d\n",quanta[q],nreads,(unsigned long long)source,(unsigned long long)answer,(unsigned long long)frozen[3],equal,(unsigned long long)nullStatus,correct);
  // Change the argument cells after the cut while both old/new strings live.
  reject[0]='a';state.fill(0);state[0]=tail[0];state[1]=tail[1];reads.clear();first=functions[q](state.data());
  std::string newInput="aa",newReject="d";state[0]=(uintptr_t)newInput.c_str();state[1]=(uintptr_t)newReject.c_str();
  status=first;calls=0;while(!status&&calls++<200000)status=functions[q](state.data());auto oldTrace=reads;answer=state[3];
  reads.clear();source=saved_strcspn_original(tail);equal=reads==oldTrace;correct=first==0&&status==1&&answer==source&&source==257&&equal;
  mutationErrors+=!correct;fprintf(mutations,"argument_cells,%u,0,%llu,%llu,0,%d,%llu,%d\n",quanta[q],(unsigned long long)source,(unsigned long long)answer,equal,(unsigned long long)nullStatus,correct);
 }
 fclose(mutations);errors+=mutationErrors;
 fprintf(stderr,"rows=%u errors=%u wrong_cycles=%u pending=%llu reads=%llu strings=%zu mutations=6 mutation_errors=%u\n",rows,errors,cycles,(unsigned long long)totalpending,(unsigned long long)totalreads,inputs.size(),mutationErrors);return errors?1:0;
}
