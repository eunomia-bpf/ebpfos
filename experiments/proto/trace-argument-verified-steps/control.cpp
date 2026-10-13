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
extern "C" U32 trace_arg_native(void *,void *);
extern "C" U32 trace_arg_traced(void *,void *);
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
struct Plan {unsigned id,kind,position,text,mode,byte;U32 a,b;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned position,unsigned text,unsigned mode,unsigned byte,U32 a,U32 b){out.push_back({unsigned(out.size()),kind,position,text,mode,byte,a,b});};
 add(0,0,0,0,65,0,0);
 for(U32 n:{1u,2u,3u,8u,16u,32u,64u,128u})for(unsigned pos:{0u,n/2,n-1})for(unsigned len:{0u,1u,7u,31u})for(unsigned kind=0;kind<6;kind++)add(kind,pos,len,0,65,n,n);
 for(U32 a:{0u,1u,2u,7u,128u,0xfffffffeu,0xffffffffu})for(U32 b:{0u,1u,2u,7u,128u,0xfffffffeu,0xffffffffu})if(a!=b)add(6,0,0,0,65,a,b);
 for(unsigned byte=1;byte<256;byte++){add(0,0,1,0,byte,1,1);add(3,0,1,0,byte,1,1);}
 for(unsigned len:{63u,127u,511u,1023u,2047u})for(U32 n:{1u,3u})for(unsigned kind:{0u,3u})add(kind,n-1,len,0,128,n,n);
 for(unsigned mode=1;mode<=3;mode++)for(U32 n:{1u,8u,128u})add(0,0,31,mode,255,n,n);
 return out;
}
static U32 initialize(Store &s,const Plan &p,U64 base) {
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;
 s.frame[0]=base+A_OFFSET;s.frame[1]=base+(p.mode==1?A_OFFSET:B_OFFSET);
 put(s,A_OFFSET+COUNT_OFFSET,p.a,4);put(s,B_OFFSET+COUNT_OFFSET,p.b,4);
 if(p.a!=p.b)return std::min(p.a,p.b)+1;
 if(p.a>128)std::abort();
 std::string good(p.text,char(p.byte)),bad=good;
 // Embedded NUL must hide later bytes, and an empty name is a real string.
 if(p.kind==5){good=std::string("a\0x",3);bad=std::string("a\0y",3);}
 else if(bad.empty())bad="x";else bad.back()=char(p.byte==255?1:p.byte+1);
 memcpy((char *)s.input+A_TEXT,good.c_str(),good.size()+1);
 memcpy((char *)s.input+B_TEXT,good.c_str(),good.size()+1);
 memcpy((char *)s.input+BAD_TEXT,bad.c_str(),bad.size()+1);
 U32 result=0;
 auto visible=[](const std::string &v){auto n=v.find('\0');return v.substr(0,n);};
 for(unsigned i=0;i<p.a;i++) {
  U64 atype=p.mode==3?0:base+TYPE_OBJECTS+(i%4)*8,btype=atype;
  U32 acount=i%2?0xffffffffu:0,bcount=acount;
  U64 aname=base+A_TEXT,bname=base+(p.mode==2?A_TEXT:B_TEXT);
  bool chosen=i==p.position || (i>p.position && (p.kind==1 || p.kind==2 || p.kind==3 || p.kind==4));
  if(chosen && (p.kind==1 || p.kind==4))btype=atype?0:base+TYPE_OBJECTS;
  if(chosen && (p.kind==2 || p.kind==4))bcount=acount^0x80000000u;
  if(p.kind==5 || (chosen && (p.kind==3 || p.kind==4)))bname=base+BAD_TEXT;
  // Poison names only when an earlier source field guarantees the exit.
  if(chosen && (p.kind==1 || p.kind==2 || p.kind==4))aname=bname=0;
  unsigned ao=A_OFFSET+ARGS_OFFSET+i*ARG_BYTES,bo=B_OFFSET+ARGS_OFFSET+i*ARG_BYTES;
  put(s,ao+TYPE_OFFSET,atype);put(s,bo+TYPE_OFFSET,btype);
  put(s,ao+ELEMENT_COUNT_OFFSET,acount,4);put(s,bo+ELEMENT_COUNT_OFFSET,bcount,4);
  put(s,ao+NAME_OFFSET,aname);put(s,bo+NAME_OFFSET,bname);
  bool difference=atype!=btype || acount!=bcount || (bname==base+BAD_TEXT && visible(good)!=visible(bad));
  if(!result && difference && p.mode!=1)result=i+1;
 }
 return result;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,position,text,mode,byte,a_count,b_count,result,traced,expected,events,input_errors,errors");
  for(const auto &p:cases) {
   U32 ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   U32 original=trace_arg_native((void *)s.frame[0],(void *)s.frame[1]);unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;U32 traced=trace_arg_traced((void *)s.frame[0],(void *)s.frame[1]);inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=ref || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.position<<','<<p.text<<','<<p.mode<<','<<p.byte<<','<<p.a<<','<<p.b<<','<<original<<','<<traced<<','<<ref<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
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
   U32 ref=initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];if(ref!=n.result)return 3;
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
