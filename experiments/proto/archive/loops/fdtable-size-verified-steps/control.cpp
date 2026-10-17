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
extern "C" U32 fdtable_native(U32,void *,void *);
extern "C" U32 fdtable_traced(U32,void *,void *);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if(offset>sizeof(observed->input)-width || (width!=1 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=pointer && value?value-(U64)observed->input+ADDRESS_BASE:value;}
 else observed->control[0]++;
 return value;
}
struct Plan {unsigned id,kind,size,pattern,hole,from,to;std::vector<unsigned> bits;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned size,unsigned pattern,std::vector<unsigned> bits) {
  unsigned last=0;for(unsigned bit:bits)if(bit<size)last=std::max(last,bit);
  unsigned lower=last?last-1:0;
  for(unsigned h=0;h<7;h++) {
   unsigned from=0,to=~0u;
   if(h==2)from=last;
   if(h==3)from=last+1;
   if(h==4)to=lower;
   if(h==5){from=lower;to=last;}
   if(h==6){from=last+1;to=lower;}
   out.push_back({unsigned(out.size()),kind,size,pattern,h,from,to,bits});
  }
 };
 for(unsigned size:{0u,1u,2u,63u,64u,65u,127u,128u,129u,1024u,8192u,65535u,65536u}) {
  add(0,size,0,{});
  add(0,size,1,{0});
  if(size)add(0,size,2,{size-1});
  if(size>1)add(0,size,3,{0,size/2,size-1});
  // Stored bits past the logical end must be masked, including the tail word.
  add(0,size,4,{size,size+1});
  if(size)add(0,size,5,{0,size,size+1});
 }
 for(unsigned bit=0;bit<129;bit++)add(1,129,bit,{bit});
 // Force both calls to traverse several words; the second answer differs.
 for(unsigned size:{1024u,8192u,65536u})add(2,size,0,{0,63,64,127,128,size-257});
 return out;
}
struct Answer {U32 result;unsigned first,last,second,reason,back1,back2;};
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=p.size;s.frame[1]=p.hole?base+HOLE_OFFSET:0;s.frame[5]=RESULT_SENTINEL;
 s.input[HOLE_OFFSET/4]=p.from;s.input[HOLE_OFFSET/4+1]=p.to;
 for(unsigned bit:p.bits) {
  unsigned byte=BITMAP_OFFSET+bit/8;if(byte>=sizeof(s.input))std::abort();
  ((unsigned char *)s.input)[byte]|=1u<<(bit%8);
 }
 auto find=[&](unsigned limit) {
  // Independent bit-by-bit model; no use of the source word masks or BSR.
  for(unsigned bit=limit;bit;--bit) {
   unsigned index=bit-1;
   if(((unsigned char *)s.input)[BITMAP_OFFSET+index/8]&(1u<<(index%8)))return index;
  }
  return limit;
 };
 auto backedges=[](unsigned limit,unsigned result) {
  if(!limit)return 0u;
  unsigned first=(limit-1)/64;
  return result==limit?first:first-result/64;
 };
 Answer a={64,find(p.size),0,~0u,0,0,0};a.last=a.first;a.back1=backedges(p.size,a.first);
 if(a.first==p.size){a.reason=0;return a;}
 if(p.hole && p.to>=a.first && p.from<=a.first) {
  a.second=find(p.from);a.last=a.second;a.back2=backedges(p.from,a.second);
  if(a.second==p.from){a.reason=1;return a;}
  a.reason=2;
 }else a.reason=3;
 a.result=(a.last/64+1)*64;return a;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,size,pattern,hole,from,to,result,traced,expected,reason,first,second,back1,back2,events,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   U32 original=fdtable_native(p.size,(char *)s.input+BITMAP_OFFSET,p.hole?(char *)s.input+HOLE_OFFSET:nullptr);unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;U32 traced=fdtable_traced(p.size,(char *)s.input+BITMAP_OFFSET,p.hole?(char *)s.input+HOLE_OFFSET:nullptr);inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=ref.result || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.size<<','<<p.pattern<<','<<p.hole<<','<<p.from<<','<<p.to<<','<<original<<','<<traced<<','<<ref.result<<','<<ref.reason<<','<<ref.first<<','<<ref.second<<','<<ref.back1<<','<<ref.back2<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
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
   while(!status && calls<8192) {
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
   unsigned accessErrors=s.control[0];
   if(q==1)traceErrors+=phases[0]!=ref.back1 || phases[1]!=ref.back2;
   if(q)traceErrors+=pending!=(ref.back1+ref.back2)/q;
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;
   for(unsigned value:phases)std::cout<<','<<value;
   std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
