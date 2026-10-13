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
#include "fixture.h"
extern "C" void *filesystem_lookup_native(const char *,unsigned);
extern "C" void *filesystem_lookup_traced(const char *,unsigned);
extern "C" { void *fixture_filesystems; }
static Store *observed;
static U64 normalize(U64 address) {
 if(address==(U64)&fixture_filesystems)return ADDRESS_BASE+HEAD_OFFSET;
 return address?address-(U64)observed->input+ADDRESS_BASE:0;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address==(U64)&fixture_filesystems?HEAD_OFFSET:address-(U64)observed->input,value=0;
 if(offset>sizeof(observed->input)-width || (width!=1 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=pointer?normalize(value):value;}
 else observed->control[0]++;
 return value;
}
struct Plan { unsigned id,kind,length;std::vector<std::string> names;std::string query;int alias;bool nullQuery; };
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,std::vector<std::string> names,std::string query,unsigned length,int alias=-1,bool nullQuery=false){
  if(names.size()>256 || (nullQuery && length && !names.empty()))std::abort();
  out.push_back({unsigned(out.size()),kind,length,std::move(names),std::move(query),alias,nullQuery});
 };
 for(unsigned count:{0u,1u,2u,8u,32u,128u,256u}) {
  std::vector<std::string> names;for(unsigned i=0;i<count;i++)names.push_back("fs-"+std::to_string(i));
  for(unsigned index:{0u,count/2,count?count-1:0u,count}) {
   std::string query=index==count?"fs-absent":names[index];
   add(0,names,query,query.size());
   if(index<count)add(1,names,query,query.size(),index);
  }
  add(2,names,"fs-",3);add(2,names,"",0);add(2,names,"",0,-1,true);
 }
 std::vector<std::string> names={"","a","aa","a","ab","ramfs","tmpfs"};
 for(unsigned variant=0;variant<3;variant++) {
  if(variant)std::reverse(names.begin(),names.end());
  for(auto query:{"","a","aa","ab","ramfs","tmpfs","ram","ramfsx","z"})
   for(unsigned length:{0u,1u,unsigned(strlen(query))})add(3,names,query,length);
 }
 for(unsigned byte=1;byte<256;byte++) {
  std::string key="v";key+=char(byte);key+='x';
  add(4,{"v",key,key+"-suffix",key},key,3);
 }
 for(unsigned length:{63u,255u,1023u,2047u}) {
  std::string prefix(length,'x');
  add(5,{prefix+"a",prefix+"b",prefix+"b"},prefix+"b",length+1);
  add(5,{prefix+"a",prefix+"b"},prefix,length);
 }
 for(unsigned length:{0u,1u,2u,3u,4u,5u}) {
  add(6,{std::string("ab\0X",4),std::string("ab\0\0",4),"ab",std::string("ab\0X",4)},std::string("ab\0Y",4),length);
 }
 add(7,{},"",0xffffffffu,-1,true);
 add(7,{"a","b","c"},"z",0xffffffffu);
 return out;
}
static std::string visible(const std::string &s,unsigned limit) {return s.substr(0,s.find(char(0))).substr(0,limit);}
struct Answer { U64 result,slotValue;int selected;unsigned queryOffset; };
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;s.frame[1]=p.length;
 unsigned cursor=TEXT_OFFSET;std::vector<unsigned> text;
 for(unsigned i=0;i<p.names.size();i++) {
  unsigned extent=std::max<unsigned>(p.names[i].size()+1,p.length<4096?p.length+1:1);
  if(cursor+extent>=QUERY_OFFSET)std::abort();text.push_back(cursor);
  U64 pointer=base+cursor;memcpy((char *)s.input+TABLE_OFFSET+i*ROW_BYTES,&pointer,8);
  U64 next=i+1<p.names.size()?base+TABLE_OFFSET+(i+1)*ROW_BYTES:0;
  memcpy((char *)s.input+TABLE_OFFSET+i*ROW_BYTES+NEXT_OFFSET,&next,8);
  memcpy((char *)s.input+cursor,p.names[i].c_str(),p.names[i].size()+1);cursor+=extent;
 }
 U64 head=p.names.empty()?0:base+TABLE_OFFSET;memcpy((char *)s.input+HEAD_OFFSET,&head,8);
 memcpy((char *)s.input+QUERY_OFFSET,p.query.c_str(),p.query.size()+1);
 unsigned queryOffset=p.alias>=0?text[p.alias]:QUERY_OFFSET;s.frame[0]=p.nullQuery?0:base+queryOffset;
 int selected=-1;const auto &query=p.alias>=0?p.names[p.alias]:p.query;
 for(unsigned i=0;i<p.names.size();i++) {
  if(visible(p.names[i],p.length)==visible(query,p.length)) {
   if(p.length>=4096)std::abort();
   if(((unsigned char *)s.input)[text[i]+p.length]==0){selected=i;break;}
  }
 }
 unsigned slot=selected==0 || p.names.empty()?HEAD_OFFSET:TABLE_OFFSET+(selected<0?p.names.size()-1:selected-1)*ROW_BYTES+NEXT_OFFSET;
 return {base+slot,selected<0?0:base+TABLE_OFFSET+selected*ROW_BYTES,selected,queryOffset};
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,nodes,length,query_bytes,alias,null_query,selected,result,traced,expected,slot_value,events,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);observed=&s;
   memcpy(&fixture_filesystems,(char *)s.input+HEAD_OFFSET,8);void *beforeHead=fixture_filesystems;
   const char *query=(const char *)s.frame[0];U64 original=normalize((U64)filesystem_lookup_native(query,p.length));
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input) || fixture_filesystems!=beforeHead;
   U64 traced=normalize((U64)filesystem_lookup_traced(query,p.length));inputErrors+=!std::equal(before.begin(),before.end(),s.input) || fixture_filesystems!=beforeHead;
   U64 expected=ref.result-(U64)s.input+ADDRESS_BASE,slot=original-ADDRESS_BASE,value=0;
   if(slot<=sizeof(s.input)-8)memcpy(&value,(char *)s.input+slot,8);else inputErrors++;
   unsigned bad=original!=expected || traced!=original || normalize(value)!=normalize(ref.slotValue) || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.names.size()<<','<<p.length<<','<<p.query.size()<<','<<p.alias<<','<<p.nullQuery<<','<<ref.selected<<','<<original<<','<<traced<<','<<expected<<','<<normalize(value)<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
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
  std::vector<char> log(8<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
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
    else {prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;}
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;
   U64 slotValue=0;if(result-ADDRESS_BASE<=sizeof(s.input)-8)memcpy(&slotValue,(char *)s.input+(result-ADDRESS_BASE),8);else resultErrors++;
   resultErrors+=slotValue!=ref.slotValue;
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
