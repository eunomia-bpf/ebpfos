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
extern "C" int frequency_native(void *,U32,U32,U32,U32);
extern "C" int frequency_traced(void *,U32,U32,U32,U32);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if(offset>sizeof(observed->input)-width || (width!=1 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 normalized=value;
 if(pointer==1 && value)normalized=value-(U64)observed->input+ADDRESS_BASE;
 if(pointer==2 && (value&~3ULL))normalized=((value&~3ULL)-(U64)observed->input+ADDRESS_BASE)|(value&3);
 U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer<<9);observed->trace[n][2]=normalized;}
 else observed->control[0]++;
 return value;
}
struct Plan {unsigned id,count,profile,target,range,relation;};
static std::vector<Plan> plans(){std::vector<Plan> out;
 for(unsigned count:{0u,1u,2u,7u,17u,63u,257u})for(unsigned profile=0;profile<6;profile++)for(unsigned target=0;target<6;target++)for(unsigned range=0;range<3;range++)for(unsigned relation=0;relation<3;relation++)out.push_back({unsigned(out.size()),count,profile,target,range,relation});
 return out;
}
static U64 initialize(Store &s,const Plan &p,U64 base){
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;s.frame[0]=base+POLICY_OFFSET;
 static const U32 targets[6]={0,250,500,750,1000,0x80000000u};
 U32 target=targets[p.target],minimum=p.range==1?300:0,maximum=p.range==1?800:p.range==2?400:0xfffffffdu;
 s.frame[1]=target;s.frame[2]=minimum;s.frame[3]=maximum|((U64)p.relation<<32);
 U64 pointer=base+TABLE_OFFSET;memcpy((unsigned char *)s.input+POLICY_OFFSET+POLICY_TABLE_OFFSET,&pointer,8);
 auto *words=s.input+TABLE_OFFSET/4;
 for(unsigned i=0;i<p.count;i++){
  U32 f=0;
  switch(p.profile){
   case 0:f=100+100*(i%11);break;
   case 1:f=1100-100*(i%11);break;
   case 2:f=(i%3==0)?0xffffffffu:(i%2)?400:600;break;
   case 3:f=(i%5==0)?0xffffffffu:(i%2)?200:900;break;
   case 4:f=(i%2)?0x7fffffffu:0x80000001u;break;
   case 5:f=0xffffffffu;break;
  }
  words[3*i]=0x10203040u+i;words[3*i+1]=0x88776655u-i;words[3*i+2]=f;
 }
 words[3*p.count]=0xdeadbeefu;words[3*p.count+1]=0xfeedabadu;words[3*p.count+2]=0xfffffffeu;
 // Source must never examine this exact match beyond its sentinel.
 words[3*(p.count+1)+2]=target;
 U32 bestIndex=~0u,fallbackIndex=~0u,best=p.relation==1?0:~0u,fallback=p.relation==1?~0u:0;
 unsigned i=0;
 for(;i<p.count;i++){
  U32 f=words[3*i+2];if(f==~0u || f<minimum || f>maximum)continue;
  if(f==target){bestIndex=i;break;}
  if(p.relation==1){
   if(f<target){if(f>=best){best=f;bestIndex=i;}}
   else if(f<=fallback){fallback=f;fallbackIndex=i;}
  }else if(p.relation==0){
   if(f>target){if(f<=best){best=f;bestIndex=i;}}
   else if(f>=fallback){fallback=f;fallbackIndex=i;}
  }else{
   U32 difference=f-target;if(difference&0x80000000u)difference=0u-difference;
   if(difference<best || (difference==best && f>words[3*bestIndex+2])){best=difference;bestIndex=i;}
  }
 }
 return bestIndex>i?(fallbackIndex>i?0:fallbackIndex):bestIndex;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);alignas(64) static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,rows,profile,target,range,relation,result,traced,expected,events,input_errors,errors");
  for(const auto &p:cases) {
   U64 ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   U64 original=(U64)frequency_native((void *)s.frame[0],(U32)s.frame[1],(U32)s.frame[2],(U32)s.frame[3],(U32)(s.frame[3]>>32));unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;U64 traced=(U64)frequency_traced((void *)s.frame[0],(U32)s.frame[1],(U32)s.frame[2],(U32)s.frame[3],(U32)(s.frame[3]>>32));inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=ref || traced!=original || inputErrors || s.control[0] || s.control[2] || s.control[1]>TRACE_EVENTS;errors+=bad;
   auto normalized=[](U64 v){return v;};
   oracle<<p.id<<' '<<normalized(original)<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.count<<','<<p.profile<<','<<p.target<<','<<p.range<<','<<p.relation<<','<<original<<','<<traced<<','<<ref<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n' ;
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
   unsigned accessErrors=s.control[0]+s.control[2];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;
   for(unsigned value:phases)std::cout<<','<<value;
   std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
