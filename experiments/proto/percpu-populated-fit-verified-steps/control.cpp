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
#include "fixture.h"
extern "C" int find_fit_native(void *,int,U64,bool);
extern "C" int find_fit_traced(void *,int,U64,bool);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 base=(U64)observed->input,offset=address-base,value=0;
 if(offset>sizeof(observed->input)-8 || (offset&3) || (width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=pointer?value-base+ADDRESS_BASE:value;}
 else observed->control[0]++;
 return value;
}
struct Plan {unsigned id,blocks,pattern,pop_pattern,request,alignment,pop_only;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(unsigned blocks:{1u,2u,8u,65u,128u,512u})for(unsigned pattern=0;pattern<8;pattern++)for(unsigned pop=0;pop<7;pop++)
  for(auto pair:{std::pair<unsigned,unsigned>{1,1},{17,4},{1025,64},{8192,1024}})for(unsigned only=0;only<2;only++)
   out.push_back({unsigned(out.size()),blocks,pattern,pop,pair.first,pair.second,only});
 return out;
}
struct Metadata {unsigned scan,scan_start,contig,start,left,right,first,size;};
static Metadata describe(const std::vector<unsigned char> &free,unsigned begin,unsigned length) {
 Metadata m={0,0,0,0,0,0,length,length};
 while(m.left<length && free[begin+m.left])m.left++;
 while(m.right<length && free[begin+length-1-m.right])m.right++;
 for(unsigned bit=0;bit<length;) {
  if(!free[begin+bit]){bit++;continue;}
  unsigned start=bit;m.first=std::min(m.first,start);while(bit<length && free[begin+bit])bit++;
  if(bit-start>m.contig){m.start=start;m.contig=bit-start;}
 }
 for(unsigned bit=0;bit<m.start;) {
  if(!free[begin+bit]){bit++;continue;}
  unsigned start=bit;while(bit<m.start && free[begin+bit])bit++;
  if(bit-start>m.scan){m.scan_start=start;m.scan=bit-start;}
 }return m;
}
static unsigned hintStart(const Metadata &m,unsigned request) {
 return m.scan && m.start>m.scan_start && request>m.scan?m.scan_start+m.scan:m.first;
}
struct Window {unsigned offset,bits;};
static Window fitWindow(const std::vector<Metadata> &blocks,unsigned cursor,unsigned request,unsigned alignment) {
 auto aligned=[&](unsigned value){return ((value+alignment-1)/alignment)*alignment;};
 Window candidate={cursor,0};unsigned local=cursor%1024;
 for(unsigned i=cursor/1024;i<blocks.size();i++,local=0) {
  const auto &m=blocks[i];
  if(candidate.bits) {
   candidate.bits+=m.left;
   if(candidate.bits>=request)return candidate;
   if(m.left==1024)continue;
  }
  unsigned rounded=aligned(m.start);
  if(m.contig && m.start>=local && m.contig>=rounded-m.start+request) {
   unsigned begin=hintStart(m,request);return {i*1024+begin,rounded+request-begin};
  }
  unsigned begin=aligned(1024-m.right);candidate={i*1024+begin,1024-begin};
  if(candidate.bits>=request)return candidate;
 }return {unsigned(blocks.size())*1024,candidate.bits};
}
struct Answer {int result;unsigned rejected,outer_edges,windows,reason;};
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[1]=p.pop_only;s.frame[2]=p.request;s.frame[3]=p.alignment;s.frame[5]=RESULT_SENTINEL;s.input[PAGES_OFFSET/4]=p.blocks;
 U64 ptr=base+BLOCKS_OFFSET;memcpy((char *)s.input+PTR_OFFSET,&ptr,8);
 std::vector<unsigned char> free(p.blocks*1024,0),populated(p.blocks,0);std::vector<Metadata> blocks;
 for(unsigned i=0;i<p.blocks;i++) {
  auto fill=[&](unsigned start,unsigned length){std::fill(free.begin()+i*1024+start,free.begin()+i*1024+start+length,1);};
  switch(p.pattern) {
   case 0:break;
   case 1:fill(0,1024);break;
   case 2:fill(5,2);fill(13,19);break;
   case 3:if(!(i%2))fill(996,28);else {fill(0,3);fill(400,128);}break;
   case 4:if(i==0)fill(996,28);else if(i+1==p.blocks)fill(0,17);else fill(0,1024);break;
   case 5:if(i+1==p.blocks)fill(470,33);break;
   case 6:if(i%2)fill(0,17);else fill(0,1024);break;
   case 7:fill(17,7);fill(333,63);fill(1000,24);break;
  }
  bool resident=p.pop_pattern==0 || (p.pop_pattern==2 && !(i%2)) || (p.pop_pattern==3 && i>=63) || (p.pop_pattern==4 && (i==61 || i>=64)) || (p.pop_pattern==5 && i+1<p.blocks) || (p.pop_pattern==6 && i>0);
  populated[i]=resident;
 }
 auto write=[&](unsigned offset,const Metadata &m) {
  U32 values[]={m.scan,m.scan_start,m.contig,m.start,m.left,m.right,m.first,m.size};memcpy((char *)s.input+offset,values,sizeof(values));
 };
 for(unsigned i=0;i<p.blocks;i++){auto m=describe(free,i*1024,1024);blocks.push_back(m);write(BLOCKS_OFFSET+i*32,m);}
 Metadata global=describe(free,0,free.size());write(MD_OFFSET,global);
 for(unsigned word=0;word<(p.blocks+63)/64;word++) {
  U64 value=0;
  for(unsigned bit=0;bit<64;bit++){unsigned page=word*64+bit;if(page<p.blocks && populated[page])value|=1ULL<<bit;}
  memcpy((char *)s.input+POP_OFFSET+word*8,&value,8);
 }
 unsigned rounded=((global.start+p.alignment-1)/p.alignment)*p.alignment;
 if(global.contig<rounded-global.start+p.request)return {-1,0,0,0,0};
 unsigned cursor=hintStart(global,p.request),rejected=0,outer=0,windows=0;
 for (;;) {
  Window w=fitWindow(blocks,cursor,p.request,p.alignment);
  if(w.offset>=p.blocks*1024)return {-1,rejected,outer,windows,1};
  windows++;if(rejected)outer++;
  if(!p.pop_only)return {int(w.offset),rejected,outer,windows,2};
  unsigned begin=w.offset/1024,end=(w.offset+w.bits+1023)/1024,firstHole=begin;
  while(firstHole<end && populated[firstHole])firstHole++;
  if(firstHole==end)return {int(w.offset),rejected,outer,windows,3};
  unsigned next=firstHole+1;while(next<end && !populated[next])next++;
  // Match the source's bounded page window, not a search over later pages.
  cursor=next*1024;rejected++;
 }
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {int result;U64 reads;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,blocks,pattern,pop_pattern,request,alignment,pop_only,result,traced,expected,rejected,outer_edges,windows,reason,reads,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   int original=find_fit_native(s.input,p.request,p.alignment,p.pop_only);
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;int traced=find_fit_traced(s.input,p.request,p.alignment,p.pop_only);inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=ref.result || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.blocks<<','<<p.pattern<<','<<p.pop_pattern<<','<<p.request<<','<<p.alignment<<','<<p.pop_only<<','<<original<<','<<traced<<','<<ref.result<<','<<ref.rejected<<','<<ref.outer_edges<<','<<ref.windows<<','<<ref.reason<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;
  o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,reads,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1,phase2,phase3,phase4,phase5,phase6,phase7,phase8");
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
   std::vector<U32> before(s.input,s.input+INPUT_WORDS);unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0;std::array<unsigned,8> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<8192) {
    status=enter();U64 count=s.control[1];
    if(count>n.reads || count>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],reads=s.control[1];unsigned resultErrors=status!=1 || result!=(U64)(long long)n.result,traceErrors=prefixErrors+(reads!=n.reads);
   if(reads<=TRACE_EVENTS && reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input),accessErrors=s.control[0];
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<(U64)(long long)n.result<<','<<reads<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;
   for(unsigned value:phases)std::cout<<','<<value;
   std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
