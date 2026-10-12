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
extern "C" U32 constant_lookup_native(void *,const char *,int);
extern "C" U32 constant_lookup_traced(void *,const char *,int);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if(offset>sizeof(observed->input)-width || (width!=1 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=pointer && value?value-(U64)observed->input+ADDRESS_BASE:value;}
 else observed->control[0]++;
 return value;
}
struct Row { std::string key;int value; };
struct Plan { unsigned id,kind,variant,visible;std::vector<Row> rows;std::string query;int fallback; };
static std::string terminated(const std::string &s) {return s.substr(0,s.find(char(0)));}
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned variant,std::vector<Row> rows,unsigned visible,std::string query,int fallback) {
  if(visible>rows.size() || rows.size()>128)std::abort();
  out.push_back({unsigned(out.size()),kind,variant,visible,std::move(rows),std::move(query),fallback});
 };
 std::vector<Row> booleans={{"0",0},{"1",1},{"false",0},{"no",0},{"true",1},{"yes",1}};
 std::vector<std::string> queries={"","0","1","false","no","true","yes","False","True","yesx","y","2",std::string("yes\0tail",8)};
 for(int fallback:{0,1,-1,-2,2147483647,(-2147483647-1)})for(unsigned visible=0;visible<=6;visible++)for(auto query:queries)add(0,visible,booleans,visible,query,fallback);
 for(unsigned variant=0;variant<4;variant++) {
  std::vector<Row> rows={{"",(-2147483647-1)},{"a",-1},{"aa",2147483647},{"a",17},{"b",-2},{std::string("a\0suffix",8),31}};
  if(variant&1)std::reverse(rows.begin(),rows.end());if(variant&2)std::rotate(rows.begin(),rows.begin()+2,rows.end());
  for(auto query:{"","a","aa","aaa","b","c"})add(1,variant,rows,rows.size(),query,-77);
 }
 for(unsigned byte=1;byte<256;byte++) {
  std::string key="prefix";key+=char(byte);key+="end";
  std::vector<Row> rows={{"prefix",-3},{key,int(0x80000000u+byte)},{key,77},{"prefix-long",9}};
  add(2,byte,rows,rows.size(),key,-123);std::string different=key;different[6]=char(byte==255?1:byte+1);
  add(2,byte,rows,rows.size(),different,(-2147483647-1));
 }
 for(unsigned count:{1u,2u,8u,32u,128u})for(unsigned length:{0u,1u,7u,63u}) {
  std::vector<Row> rows;for(unsigned i=0;i<count;i++)rows.push_back({std::string(length,'x')+std::to_string(i),int(i)-int(count)});
  for(unsigned index:{0u,count/2,count-1,count})add(3,count,rows,count,index==count?std::string(length,'x')+"absent":rows[index].key,-1);
 }
 for(unsigned length:{255u,1023u,2047u}) {
  std::vector<Row> rows={{std::string(length,'x')+"a",-17},{std::string(length,'x')+"b",2147483647},{std::string(length,'x')+"b",-19}};
  for(auto suffix:{"a","b","c",""})add(4,length,rows,rows.size(),std::string(length,'x')+suffix,-23);
 }
 return out;
}
struct Answer {U32 result;int selected;std::vector<unsigned> strings;};
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;
 s.frame[0]=base+TABLE_OFFSET;s.frame[1]=base+QUERY_OFFSET;s.frame[2]=(U32)p.fallback;
 unsigned cursor=TEXT_OFFSET;Answer a={(U32)p.fallback,-1,{}};
 for(unsigned i=0;i<p.rows.size();i++) {
  const auto &row=p.rows[i];if(cursor+row.key.size()+1>=QUERY_OFFSET)std::abort();
  a.strings.push_back(cursor);U64 pointer=base+cursor;memcpy((char *)s.input+TABLE_OFFSET+i*ROW_BYTES,&pointer,8);
  memcpy((char *)s.input+TABLE_OFFSET+i*ROW_BYTES+8,&row.value,4);
  memcpy((char *)s.input+cursor,row.key.c_str(),row.key.size()+1);cursor+=row.key.size()+1;
 }
 U64 zero=0;memcpy((char *)s.input+TABLE_OFFSET+p.visible*ROW_BYTES,&zero,8);
 if(QUERY_OFFSET+p.query.size()+1>sizeof(s.input))std::abort();memcpy((char *)s.input+QUERY_OFFSET,p.query.c_str(),p.query.size()+1);
 // Independent first exact key selection, with C-string termination accounted for.
 std::string query=terminated(p.query);
 for(unsigned i=0;i<p.visible;i++)if(terminated(p.rows[i].key)==query){a.result=(U32)p.rows[i].value;a.selected=i;break;}
 return a;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,variant,rows,visible,query_bytes,fallback,selected,result,traced,expected,events,row_backedges,string_backedges,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   U32 original=constant_lookup_native((char *)s.input+TABLE_OFFSET,(char *)s.input+QUERY_OFFSET,p.fallback);unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;U32 traced=constant_lookup_traced((char *)s.input+TABLE_OFFSET,(char *)s.input+QUERY_OFFSET,p.fallback);inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   unsigned rowEdges=0,stringEdges=0;int row=-1;unsigned reads=0;
   for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++) {
    auto &event=s.trace[i];
    if(event[1]==528){
     if(event[0]<TABLE_OFFSET || (event[0]-TABLE_OFFSET)%ROW_BYTES)inputErrors++;
     else {row=(event[0]-TABLE_OFFSET)/ROW_BYTES;rowEdges+=row>0 && event[2]!=0;}
     reads++;
    }else if(event[1]==2) {
     if(i+1>=s.control[1] || s.trace[i+1][1]!=2)inputErrors++;
     else {auto &right=s.trace[++i];
      inputErrors+=event[0]<QUERY_OFFSET || row<0 || (unsigned)row>=ref.strings.size() || right[0]<ref.strings[row];
      stringEdges+=event[2]==right[2] && event[2]!=0;
     }
    }else if(event[1]==8)inputErrors+=ref.selected<0 || event[0]!=(U64)(TABLE_OFFSET+ref.selected*ROW_BYTES+8) || event[2]!=ref.result;
    else inputErrors++;
   }
   unsigned expectedRows=ref.selected<0?p.visible+1:ref.selected+1;
   bool bad=original!=ref.result || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS || reads!=expectedRows;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.variant<<','<<p.rows.size()<<','<<p.visible<<','<<p.query.size()<<','<<(U32)p.fallback<<','<<ref.selected<<','<<original<<','<<traced<<','<<ref.result<<','<<s.control[1]<<','<<rowEdges<<','<<stringEdges<<','<<inputErrors<<','<<bad<<'\n';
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
