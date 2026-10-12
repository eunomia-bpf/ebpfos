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
extern "C" U32 proc_name_native(void *);
extern "C" U32 proc_name_traced(void *);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if(offset>sizeof(observed->input)-width || (width!=1 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=pointer && value?value-(U64)observed->input+ADDRESS_BASE:value;}
 else observed->control[0]++;
 return value;
}
struct Plan {unsigned id,kind,variant,position,byte,declared;std::string text;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned variant,unsigned position,unsigned byte,unsigned declared,std::string text){out.push_back({unsigned(out.size()),kind,variant,position,byte,declared,std::move(text)});};
 std::vector<std::string> basics={"","0","00","01","0001","1","9","10","123","123x","4294967278","4294967279","4294967280","4294967289","4294967295","4294967296","999999999","1000000000","9999999999","10000000000","+1","-1"," 1","1 ","12/3",std::string("1\0" "7",3),std::string("\0" "7",2)};
 for(unsigned i=0;i<basics.size();i++) {
  auto &text=basics[i];std::set<unsigned> lengths={0,1,2,unsigned(text.size()),unsigned(text.size()+1)};
  for(unsigned length:lengths)add(0,i,0,0,length,text);
 }
 for(unsigned position=0;position<11;position++)for(unsigned byte=0;byte<256;byte++) {
  std::string text="123456789123";text[position]=byte;add(1,0,position,byte,text.size(),text);
 }
 for(unsigned prefix=429496726;prefix<=429496730;prefix++)for(unsigned last=0;last<10;last++) {
  std::string text=std::to_string((U64)prefix*10+last);add(2,prefix,9,last,text.size(),text);
 }
 for(unsigned length:{1u,2u,9u,10u,11u,12u,63u,255u,1024u,4095u})for(unsigned byte:{48u,49u,57u})add(3,length,0,byte,length,std::string(length,char(byte)));
 for(unsigned declared:{0x7fffffffu,0x80000000u,0x80000001u,0xfffffffeu,0xffffffffu})for(std::string text:{"12x","0x"})add(4,0,0,0,declared,text);
 add(4,1,0,0,0x80000000u,std::string(4095,'0')+"x");
 return out;
}
struct Answer {U32 result;unsigned reason,visits,backedges;std::vector<unsigned> bytes;};
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};std::fill((unsigned char *)s.input,(unsigned char *)s.input+sizeof(s.input),'_');s.frame[5]=RESULT_SENTINEL;
 s.input[QSTR_OFFSET/4]=0x71627384u^p.id;s.input[QSTR_OFFSET/4+1]=p.declared;U64 pointer=base+TEXT_OFFSET;memcpy((char *)s.input+QSTR_OFFSET+8,&pointer,8);
 memcpy((char *)s.input+TEXT_OFFSET,p.text.data(),p.text.size());
 Answer a={~0u,0,0,0,{}};const auto *bytes=(const unsigned char *)s.input+TEXT_OFFSET;
 auto positive=[](U32 value){return value && !(value&0x80000000u);};
 U32 remaining=p.declared;
 if(positive(remaining) && remaining>1){a.bytes.push_back(0);if(bytes[0]=='0')return a;}
 // Rank the decimal prefix as a string rather than reproducing the source's
 // multiplying unsigned accumulator. Count decrements use its LLVM i32 wrap.
 std::string prefix;
 for(unsigned i=0;;i++) {
  if(i>=sizeof(s.input)-TEXT_OFFSET)std::abort();
  unsigned byte=bytes[i];a.bytes.push_back(i);a.visits++;
  if(byte<'0' || byte>'9'){a.reason=1;return a;}
  if(prefix.size()>9 || (prefix.size()==9 && prefix>="429496728")){a.reason=2;return a;}
  if(!prefix.empty() || byte!='0')prefix+=char(byte);remaining--;
  if(!positive(remaining)) {
   if(prefix.empty())prefix="0";
   unsigned value=0;auto parsed=std::from_chars(prefix.data(),prefix.data()+prefix.size(),value);
   if(parsed.ec!=std::errc() || parsed.ptr!=prefix.data()+prefix.size())std::abort();
   a.result=value;a.reason=3;return a;
  }
  a.backedges++;
 }
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,variant,position,byte,declared,text_bytes,result,traced,expected,reason,visits,backedges,events,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   U32 original=proc_name_native((char *)s.input+QSTR_OFFSET);unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;U32 traced=proc_name_traced((char *)s.input+QSTR_OFFSET);inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   std::vector<unsigned> bytes;
   for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(s.trace[i][1]==2){inputErrors+=s.trace[i][0]<TEXT_OFFSET;bytes.push_back(s.trace[i][0]-TEXT_OFFSET);}
   bool bad=original!=ref.result || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS || bytes!=ref.bytes;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.variant<<','<<p.position<<','<<p.byte<<','<<p.declared<<','<<p.text.size()<<','<<original<<','<<traced<<','<<ref.result<<','<<ref.reason<<','<<ref.visits<<','<<ref.backedges<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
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
