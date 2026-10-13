// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include <algorithm>
#include <iostream>
#include <array>
#include <string>
#include <set>
#include <charconv>
#include "fixture.h"
extern "C" U32 idle_deepest_native(void *,void *,U64);
extern "C" U32 idle_deepest_traced(void *,void *,U64);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if(offset>sizeof(observed->input)-width || (width!=1 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=pointer && value?value-(U64)observed->input+ADDRESS_BASE:value;}
 else observed->control[0]++;
 return value;
}
static void put(Store &s,unsigned offset,U64 value,unsigned width=8){memcpy((char *)s.input+offset,&value,width);}
struct Plan {unsigned id,kind,pattern,mode,position,bit;int count;U64 limit,disable;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned pattern,unsigned mode,unsigned position,unsigned bit,int count,U64 limit,U64 disable){out.push_back({unsigned(out.size()),kind,pattern,mode,position,bit,count,limit,disable});};
 for(int count=0;count<=10;count++)for(unsigned pattern=0;pattern<8;pattern++)for(U64 limit:{0ULL,1ULL,5ULL,10ULL,63ULL,0x7fffffffffffffffULL,0x8000000000000000ULL,~0ULL})for(unsigned mode=0;mode<4;mode++)add(0,pattern,mode,0,0,count,limit,0);
 for(unsigned position=1;position<10;position++)for(unsigned bit=0;bit<32;bit++)for(U64 limit:{10ULL,~0ULL})add(1,0,0,position,bit,10,limit,0);
 for(unsigned position=1;position<10;position++)for(U64 disable:{0ULL,1ULL,2ULL,0x100000000ULL,0x8000000000000000ULL,~0ULL})for(U64 limit:{1ULL,63ULL,~0ULL})add(2,0,0,position,0,10,limit,disable);
 for(int count:{-1,(-2147483647-1),(-2147483647)})for(U64 limit:{0ULL,63ULL,~0ULL})add(3,0,0,0,0,count,limit,0);
 return out;
}
struct Answer {U32 result;U64 selected_latency;unsigned visits,ties,eligible;};
static Answer initialize(Store &s,const Plan &p,U64 base) {
 if(p.count>10)std::abort();s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;
 s.frame[0]=base+DRIVER_OFFSET;s.frame[1]=base+DEVICE_OFFSET;s.frame[2]=p.limit;
 put(s,DRIVER_OFFSET+STATE_COUNT_OFFSET,(U32)p.count,4);
 std::vector<std::pair<U64,unsigned>> candidates;
 const U64 mixed[]={~0ULL,5,9,3,9,12,8,12,11,13};
 const U64 edges[]={~0ULL,1,2,~0ULL,~0ULL-1,0x8000000000000000ULL,0x7fffffffffffffffULL,0x8000000000000000ULL,0,63};
 for(unsigned i=0;i<10;i++) {
  U64 latency=i,disabled=0;U32 flags=(0xaaaaaaaau^(p.id<<3))&~TIMER_STOP;
  switch(p.pattern) {
   case 1:latency=10-i;break;case 2:latency=7;break;case 3:latency=mixed[i];break;case 4:latency=0;break;
   case 5:latency=edges[i];break;case 6:latency=0ULL-i;break;case 7:latency=1ULL<<((i*7)%64);break;
  }
  if(i==0)latency=~0ULL; // Index zero must never participate in the scan.
  if(p.mode==1 && (i&1))disabled=0x100000000ULL;
  if(p.mode==2 && !(i&1))flags|=TIMER_STOP;
  if(p.mode==3){if(i%3==1)disabled=0x8000000000000000ULL;if(i%3==2)flags|=TIMER_STOP;}
  if(p.kind==1 && i==p.position)flags=1u<<p.bit;
  if(p.kind==2 && i==p.position)disabled=p.disable;
  put(s,DRIVER_OFFSET+STATES_OFFSET+i*STATE_BYTES+LATENCY_OFFSET,latency);
  put(s,DRIVER_OFFSET+STATES_OFFSET+i*STATE_BYTES+FLAGS_OFFSET,flags,4);
  put(s,DEVICE_OFFSET+USAGE_OFFSET+i*USAGE_BYTES,disabled);
  if(i>0 && int(i)<p.count && !disabled && latency>0 && latency<=p.limit && !(flags&TIMER_STOP))candidates.push_back({latency,i});
 }
 // Independent selection: rank all eligible candidates by decreasing latency,
 // then increasing index. This does not reproduce the source's running maximum.
 std::sort(candidates.begin(),candidates.end(),[](auto a,auto b){return a.first!=b.first?a.first>b.first:a.second<b.second;});
 Answer a={0,0,p.count>1?unsigned(p.count-1):0,0,unsigned(candidates.size())};
 if(!candidates.empty()){a.result=candidates[0].second;a.selected_latency=candidates[0].first;for(auto v:candidates)a.ties+=v.first==a.selected_latency;}
 return a;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,pattern,mode,position,bit,count,limit,disable,result,traced,expected,selected_latency,visits,eligible,ties,events,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   U32 original=idle_deepest_native((void *)s.frame[0],(void *)s.frame[1],p.limit);unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;U32 traced=idle_deepest_traced((void *)s.frame[0],(void *)s.frame[1],p.limit);inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   std::vector<unsigned> visits;
   for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(s.trace[i][0]>=DEVICE_OFFSET+USAGE_OFFSET) {
    auto &event=s.trace[i];inputErrors+=event[1]!=16 || (event[0]-DEVICE_OFFSET-USAGE_OFFSET)%USAGE_BYTES;
    visits.push_back((event[0]-DEVICE_OFFSET-USAGE_OFFSET)/USAGE_BYTES);
   }
   std::vector<unsigned> expectedVisits;for(unsigned i=1;i<=ref.visits;i++)expectedVisits.push_back(i);
   bool bad=original!=ref.result || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS || visits!=expectedVisits;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.pattern<<','<<p.mode<<','<<p.position<<','<<p.bit<<','<<p.count<<','<<p.limit<<','<<p.disable<<','<<original<<','<<traced<<','<<ref.result<<','<<ref.selected_latency<<','<<ref.visits<<','<<ref.eligible<<','<<ref.ties<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,events,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1,phase2,phase3,phase4,phase5,phase6,phase7,phase8");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(1<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0;
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];if(ref.result!=n.result)return 3;
   Store initial=s;unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,inputErrors=0;std::array<unsigned,8> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<65536) {
    status=enter();U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;
    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;
   unsigned accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;
   for(unsigned value:phases)std::cout<<','<<value;
   std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
