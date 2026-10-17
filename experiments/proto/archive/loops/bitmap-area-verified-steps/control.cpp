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
extern "C" U64 bitmap_area_native(void *,U64,U64,U32,U64,U64);
extern "C" U64 bitmap_area_traced(void *,U64,U64,U32,U64,U64);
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
struct Plan {unsigned id,kind,pattern;U64 size,start,mask,offset;U32 nr;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned pattern,U64 size,U64 start,U32 nr,U64 mask,U64 offset){out.push_back({unsigned(out.size()),kind,pattern,size,start,mask,offset,nr});};
 for(U64 size:{0ULL,1ULL,63ULL,64ULL,65ULL,127ULL,128ULL,129ULL,255ULL,512ULL})for(unsigned pattern=0;pattern<6;pattern++)for(U64 start:{0ULL,size/2,size+1})for(U32 nr:{0u,1u,7u})add(0,pattern,size,start,nr,0,0);
 for(unsigned pattern:{0u,2u,3u,4u})for(U64 mask:{0ULL,1ULL,3ULL,7ULL,63ULL,127ULL})for(U64 offset:{0ULL,1ULL,63ULL,~0ULL,~0ULL-63})for(U32 nr:{1u,3u})add(1,pattern,129,7,nr,mask,offset);
 for(U64 size:{511ULL,1024ULL,4096ULL})for(unsigned pattern=0;pattern<6;pattern++)for(U32 nr:{1u,2u,31u,64u})for(U64 mask:{0ULL,63ULL})for(U64 offset:{0ULL,1ULL})add(2,pattern,size,0,nr,mask,offset);
 for(U64 size:{0ULL,1ULL,129ULL})for(unsigned pattern:{0u,1u})for(U32 nr:{0x80000000u,0xffffffffu})for(U64 mask:{0ULL,127ULL})for(U64 offset:{0ULL,~0ULL})add(3,pattern,size,0,nr,mask,offset);
 // Finite source-arithmetic diagnostics, all-zero bytes: these need not obey
 // a usable allocation alignment. They never walk an oversized bitmap.
 for(U64 mask:{0x7fffffffffffffffULL,~0ULL})for(U64 offset:{0ULL,1ULL,~0ULL-1})for(U64 start:{0ULL,64ULL})for(U32 nr:{0u,1u,7u})add(4,0,129,start,nr,mask,offset);
 return out;
}
static U64 initialize(Store &s,const Plan &p,U64 base) {
 if(p.size>MAX_BITS)std::abort();s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;
 s.frame[0]=base+BITMAP_OFFSET;s.frame[1]=p.size;s.frame[2]=p.start;s.frame[3]=p.nr;
 put(s,0,p.mask);put(s,8,p.offset);
 U64 words[MAX_BITS/64];for(auto &v:words)v=~0ULL;
 for(U64 i=0;i<p.size;i++) {
  bool occupied=false;
  switch(p.pattern) {
   case 1:occupied=true;break;case 2:occupied=i&1;break;
   case 3:occupied=(i%17)<9;break;case 4:occupied=i+1<p.size;break;
   case 5:occupied=((i*0x9e3779b97f4a7c15ULL+(i>>3))>>61)!=0;break;
  }
  if(!occupied)words[i/64]&=~(1ULL<<(i%64));
 }
 for(unsigned i=0;i<MAX_BITS/64;i++)put(s,BITMAP_OFFSET+i*8,words[i]);
 // An independent bit-by-bit model: no word masks, TZCNT or scan-loop state.
 auto first=[&](U64 from,U64 limit,bool set){for(U64 i=from;i<limit;i++)if(bool(words[i/64]&(1ULL<<(i%64)))==set)return i;return limit;};
 U64 start=p.start;
 for(unsigned attempts=0;attempts<10000;attempts++) {
  U64 zero=first(start,p.size,false),index=((zero+p.offset+p.mask)&~p.mask)-p.offset,end=index+p.nr;
  if(end>p.size)return end;
  U64 occupied=first(index,end,true);
  if(occupied==end)return index;
  start=occupied+1;
 }
 std::abort(); // A setup refusal, not a source work limit or returned answer.
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,pattern,size,start,nr,mask,offset,result,traced,expected,events,input_errors,errors");
  for(const auto &p:cases) {
   U64 ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   U64 original=bitmap_area_native((void *)s.frame[0],p.size,p.start,p.nr,p.mask,p.offset);unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;U64 traced=bitmap_area_traced((void *)s.frame[0],p.size,p.start,p.nr,p.mask,p.offset);inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=ref || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.pattern<<','<<p.size<<','<<p.start<<','<<p.nr<<','<<p.mask<<','<<p.offset<<','<<original<<','<<traced<<','<<ref<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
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
  std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=6;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0;
  for(const auto &p:cases) {
   U64 ref=initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];if(ref!=n.result)return 3;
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
