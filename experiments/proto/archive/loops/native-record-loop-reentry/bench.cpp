#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <sched.h>
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <x86intrin.h>
extern "C" {
#include "shared.h"
}
constexpr unsigned repetitions = 128, trials = 21;
static volatile unsigned long sink;
static constexpr std::array<unsigned, 5> quanta = {0,1,4,16,40};
using Work = void (*)(void);
using Step = void (*)(Continuation *);
static constexpr std::array<Step,4> steps = {step1,step4,step16,step40};
static Data input(unsigned cohort, unsigned distribution, unsigned pattern) {
  Data result = {}; result.observed = ~0UL;
  std::array<unsigned,64> order;
  for (unsigned i=0;i<64;++i) order[i]=i;
  std::mt19937_64 random(0x72616e646f6d0701ULL+cohort);
  for (unsigned i=63;i;--i) std::swap(order[i],order[std::uniform_int_distribution<unsigned>(0,i)(random)]);
  for (unsigned i=0;i<256;++i) {
    unsigned base=order[i%64],target=base<57?0:1+base-57;
    if (distribution && (target==0 || target==7)) target=7-target;
    result.inputs[i]={cohort?112UL:0UL,base%4==0?0UL:base%4==1?1UL:base%4==2?~0UL:0x9e3779b97f4a7c15UL,target};
  }
  std::mt19937_64 walk(0x72616e646f6d0a01ULL);
  for(unsigned i=0;i<256;++i) {
    unsigned char choices[4]={0,1,static_cast<unsigned char>(i&1),static_cast<unsigned char>(walk()&1)};
    result.commands[i]=choices[pattern];
  }
  return result;
}
static Data oracle(Data value,unsigned visits,unsigned *final_index=nullptr) {
  unsigned index=0;value.result=0;value.observed=~0UL;
  for(unsigned cursor=0;cursor<visits;++cursor) {
    auto in=value.inputs[index];auto p=in.selector&7;auto n=in.count&127;auto x=in.seed^MIX(p);
    for(unsigned long j=0;j<n;++j) {x=x*1664525UL+1013904223UL;value.observed=x;}
    value.result+=x+TAG(p);index=(index+((value.commands[cursor]&1)?-1U:1U))&255;
  }
  if(final_index) *final_index=index;
  return value;
}
static void install(const Data &value) {memcpy(const_cast<Data *>(&data),&value,sizeof(value));}
static Data snapshot() {Data value;memcpy(&value,const_cast<const Data *>(&data),sizeof(value));return value;}
static bool unchanged(const Data &value,const Data &source) {
  return !memcmp(value.inputs,source.inputs,sizeof(value.inputs)) && !memcmp(value.commands,source.commands,sizeof(value.commands)) && value.records==source.records;
}
static void run(unsigned form) {
  switch(form) {case 0:run_full();break;case 1:run_step1();break;case 2:run_step4();break;case 3:run_step16();break;case 4:run_step40();break;default:abort();}
}
// The variant is selected once per batch; timed repetitions use direct calls.
#define BATCH(Q,NAME) __attribute__((noinline)) static unsigned long batch##Q() {unsigned long sum=0;for(unsigned i=0;i<repetitions;++i) {NAME();sum+=data.result;}return sum;}
BATCH(0,run_full) BATCH(1,run_step1) BATCH(4,run_step4) BATCH(16,run_step16) BATCH(40,run_step40)
using Batch=unsigned long (*)(void);
static constexpr std::array<Batch,5> batches={batch0,batch1,batch4,batch16,batch40};
struct Counter {uint64_t cycles,enabled,running;};
static Counter counter(int fd) {
  Counter value;
  if(read(fd,&value,sizeof(value))!=sizeof(value)) {perror("perf read");exit(3);}
  return value;
}
struct Sample {Counter begin,end;uint64_t ticks;};
static Sample measure(int fd,Batch batch) {
  auto begin=counter(fd);_mm_lfence();auto start=__rdtsc();
  if(batch) sink=batch();
  unsigned aux;auto finish=__rdtscp(&aux);_mm_lfence();
  auto end=counter(fd);return {begin,end,finish-start};
}
int main() {
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);
  if(sched_setaffinity(0,sizeof(cpus),&cpus)) {perror("affinity");return 2;}
  perf_event_attr attr={};attr.size=sizeof(attr);attr.type=PERF_TYPE_HARDWARE;attr.config=PERF_COUNT_HW_CPU_CYCLES;
  attr.exclude_hv=1;attr.exclude_kernel=1;attr.read_format=PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING;
  int fd=syscall(SYS_perf_event_open,&attr,0,-1,-1,0);
  if(fd<0) {perror("perf_event_open");return 2;}
  unsigned checks=0,boundaries=0,samples=0;
  for(unsigned c=0;c<2;++c) for(unsigned d=0;d<2;++d) for(unsigned pattern=0;pattern<4;++pattern) {
    Data source=input(c,d,pattern);
    for(unsigned n=0;n<256;++n) {
      source.records=n;auto expected=oracle(source,n);
      for(unsigned form=0;form<5;++form) {
        install(source);run(form);auto actual=snapshot();
        if(actual.result!=expected.result || actual.observed!=expected.observed || !unchanged(actual,source)) return 4;
        ++checks;
        printf("check cohort=%u distribution=%u pattern=%u records=%u quantum=%u matched=1 sum=%lu observed=%lu\n",c,d,pattern,n,quanta[form],actual.result,actual.observed);
        if(!form) continue;
        install(source);Continuation state={0,0,0,n};unsigned calls=0;
        while(state.cursor<state.end) {
          unsigned before=state.cursor;steps[form-1](&state);++calls;
          unsigned index;auto prefix=oracle(source,state.cursor,&index);auto step_result=snapshot();
          if(state.cursor!=std::min(n,before+quanta[form]) || state.index!=index || state.sum!=prefix.result || state.end!=n || step_result.observed!=prefix.observed || !unchanged(step_result,source)) return 5;
          ++boundaries;
        }
        if(calls!=(n+quanta[form]-1)/quanta[form]) return 6;
      }
    }
    for(unsigned n: {44U,128U,255U}) {
      source.records=n;auto expected=oracle(source,n);unsigned long total=expected.result*repetitions;
      install(source);for(auto batch:batches) sink=batch();
      for(unsigned t=0;t<trials;++t) {
        auto empty=measure(fd,nullptr);
        for(unsigned position=0;position<5;++position) {
          unsigned form=(t+position)%5;install(source);auto sample=measure(fd,batches[form]);auto actual=snapshot();
          if(sink!=total || actual.result!=expected.result || actual.observed!=expected.observed || !unchanged(actual,source)) return 7;
          ++samples;
          printf("sample cohort=%u distribution=%u pattern=%u records=%u quantum=%u trial=%u position=%u repetitions=%u cycles=%lu ticks=%lu empty_cycles=%lu empty_ticks=%lu enabled=%lu running=%lu empty_enabled=%lu empty_running=%lu matched=1\n",c,d,pattern,n,quanta[form],t,position,repetitions,
           sample.end.cycles-sample.begin.cycles,sample.ticks,empty.end.cycles-empty.begin.cycles,empty.ticks,
           sample.end.enabled-sample.begin.enabled,sample.end.running-sample.begin.running,
           empty.end.enabled-empty.begin.enabled,empty.end.running-empty.begin.running);
        }
      }
    }
  }
  close(fd);
  printf("correct=1 checks=%u boundary_checks=%u timing_samples=%u repetitions=%u trials=%u continuation_bytes=%zu\n",checks,boundaries,samples,repetitions,trials,sizeof(Continuation));
  return 0;
}
