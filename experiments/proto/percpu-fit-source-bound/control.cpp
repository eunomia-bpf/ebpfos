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
#include <set>
#include <tuple>
#include "fixture.h"
extern "C" void region_native(void *,int,int,int *,int *);
extern "C" void region_traced(void *,int,int,int *,int *);
static Store *observed;
static void event(U64 offset,U64 flags,U64 value) {
 U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=flags;observed->trace[n][2]=value;}else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 base=(U64)observed->input,offset=address-base,value=0;
 if(offset>sizeof(observed->input)-8 || (offset&3) || (width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);event(offset,(width<<1)|(pointer?512:0),pointer?value-base+ADDRESS_BASE:value);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value) {
 U64 offset=address-(U64)observed->input;
 if(width!=4 || (offset!=OFF_OFFSET && offset!=BITS_OFFSET)){observed->control[0]++;return;}
 U32 word=value;memcpy((void *)address,&word,4);event(offset,(width<<1)|256,value);
}
struct Plan {unsigned id,blocks,start,within,pattern,request,alignment;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 std::set<std::tuple<unsigned,unsigned,unsigned,unsigned,unsigned,unsigned>> seen;
 auto add=[&](unsigned blocks,unsigned start,unsigned within,unsigned pattern,unsigned request,unsigned alignment) {
  if(seen.emplace(blocks,start,within,pattern,request,alignment).second)out.push_back({unsigned(out.size()),blocks,start,within,pattern,request,alignment});
 };
 for(unsigned blocks:{1u,2u,8u,32u,128u,512u}) {
  std::vector<unsigned> starts={0,blocks/2,blocks-1,blocks};std::sort(starts.begin(),starts.end());starts.erase(std::unique(starts.begin(),starts.end()),starts.end());
  for(unsigned start:starts)for(unsigned within:{0u,17u,511u,1023u})if(start<blocks || !within)for(unsigned pattern=0;pattern<8;pattern++)
   for(auto pair:{std::pair<unsigned,unsigned>{1,1},{17,4},{1025,64},{8192,1024}})add(blocks,start,within,pattern,pair.first,pair.second);
 }
 for(unsigned pattern:{2u,3u,4u,7u})for(unsigned request:{1u,2u,3u,7u,8u,17u,19u,20u,31u,32u,33u,63u,64u,65u,1023u,1024u,1025u,8191u,8192u})
  for(unsigned alignment:{1u,2u,4u,16u,64u,256u,1024u})add(8,0,0,pattern,request,alignment);
 return out;
}
struct Answer {U32 offset,bits;unsigned exit,discarded;};
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[2]=p.request;s.frame[3]=p.alignment;s.frame[5]=~0ULL;s.input[PAGES_OFFSET/4]=p.blocks;s.input[OFF_OFFSET/4]=p.start*1024+p.within;s.input[BITS_OFFSET/4]=0xf1234567;
 U64 ptr=base+BLOCKS_OFFSET;memcpy((char *)s.input+PTR_OFFSET,&ptr,8);
 std::vector<unsigned char> free(p.blocks*1024,0);
 std::vector<unsigned> hintStart(p.blocks),hintLength(p.blocks),scanStart(p.blocks),scanLength(p.blocks),leftFree(p.blocks),rightFree(p.blocks),firstFree(p.blocks);
 for(unsigned block=0;block<p.blocks;block++) {
  auto fill=[&](unsigned start,unsigned length){std::fill(free.begin()+block*1024+start,free.begin()+block*1024+start+length,1);};
  switch(p.pattern) {
   case 0:break;
   case 1:fill(0,1024);break;
   case 2:fill(5,2);fill(13,19);break;
   case 3:if(!(block%2))fill(996,28);else {fill(0,3);fill(400,128);}break;
   case 4:if(block==0)fill(996,28);else if(block+1==p.blocks)fill(0,17);else fill(0,1024);break;
   case 5:if(block+1==p.blocks)fill(470,33);break;
   case 6:if(block%2)fill(0,17);else fill(0,1024);break;
   case 7:fill(17,7);fill(333,63);fill(1000,24);break;
  }
  unsigned left=0,right=0,first=1024;
  while(left<1024 && free[block*1024+left])left++;
  while(right<1024 && free[(block+1)*1024-1-right])right++;
  for(unsigned bit=0;bit<1024;) {
   if(!free[block*1024+bit]){bit++;continue;}
   unsigned start=bit;first=std::min(first,start);while(bit<1024 && free[block*1024+bit])bit++;
   if(bit-start>hintLength[block]){hintStart[block]=start;hintLength[block]=bit-start;}
  }
  for(unsigned bit=0;bit<hintStart[block];) {
   if(!free[block*1024+bit]){bit++;continue;}
   unsigned start=bit;while(bit<hintStart[block] && free[block*1024+bit])bit++;
   if(bit-start>scanLength[block]){scanStart[block]=start;scanLength[block]=bit-start;}
  }
  leftFree[block]=left;rightFree[block]=right;firstFree[block]=first;
  unsigned word=(BLOCKS_OFFSET+block*32)/4;
  s.input[word]=scanLength[block];s.input[word+1]=scanStart[block];
  s.input[word+2]=hintLength[block];s.input[word+3]=hintStart[block];s.input[word+4]=left;s.input[word+5]=right;s.input[word+6]=first;s.input[word+7]=1024;
 }
 // Compute a search window from bitmap-derived intervals, using division
 // for alignment rather than copying the source's bit-mask arithmetic.
 auto aligned=[&](unsigned value){return ((value+p.alignment-1)/p.alignment)*p.alignment;};
 U32 offset=s.input[OFF_OFFSET/4],bits=0;unsigned local=p.within,discarded=0;
 for(unsigned block=p.start;block<p.blocks;block++,local=0) {
  if(bits) {
   bits+=leftFree[block];
   if(bits>=p.request)return {offset,bits,4,discarded};
   if(leftFree[block]==1024)continue;
   discarded++;
  }
  unsigned start=hintStart[block],length=hintLength[block];
  unsigned padding=aligned(start)-start;
  if(length && start>=local && length>=padding+p.request) {
   bool skip=scanLength[block] && start>scanStart[block] && p.request>scanLength[block];
   unsigned begin=skip?scanStart[block]+scanLength[block]:firstFree[block];
   return {block*1024+begin,aligned(start)+p.request-begin,skip?2u:1u,discarded};
  }
  unsigned begin=aligned(1024-rightFree[block]);offset=block*1024+begin;bits=1024-begin;
  if(bits>=p.request)return {offset,bits,3,discarded};
 }return {p.blocks*1024,bits,p.start==p.blocks?5u:0u,discarded};
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U32 offset,bits;U64 events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,blocks,start,within,pattern,request,alignment,offset,bits,traced_offset,traced_bits,expected_offset,expected_bits,exit_kind,discarded,events,writes,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<U32> expected(s.input,s.input+INPUT_WORDS);expected[OFF_OFFSET/4]=ref.offset;expected[BITS_OFFSET/4]=ref.bits;
   region_native(s.input,p.request,p.alignment,(int *)&s.input[OFF_OFFSET/4],(int *)&s.input[BITS_OFFSET/4]);Answer original={s.input[OFF_OFFSET/4],s.input[BITS_OFFSET/4],0,0};
   unsigned inputErrors=!std::equal(expected.begin(),expected.end(),s.input);
   initialize(s,p,(U64)s.input);observed=&s;region_traced(s.input,p.request,p.alignment,(int *)&s.input[OFF_OFFSET/4],(int *)&s.input[BITS_OFFSET/4]);
   inputErrors+=!std::equal(expected.begin(),expected.end(),s.input);unsigned writes=0;
   for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)writes+=bool(s.trace[i][1]&256);
   bool bad=original.offset!=ref.offset || original.bits!=ref.bits || s.input[OFF_OFFSET/4]!=original.offset || s.input[BITS_OFFSET/4]!=original.bits || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original.offset<<' '<<original.bits<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.blocks<<','<<p.start<<','<<p.within<<','<<p.pattern<<','<<p.request<<','<<p.alignment<<','<<original.offset<<','<<original.bits<<','<<s.input[OFF_OFFSET/4]<<','<<s.input[BITS_OFFSET/4]<<','<<ref.offset<<','<<ref.bits<<','<<ref.exit<<','<<ref.discarded<<','<<s.control[1]<<','<<writes<<','<<inputErrors<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.offset>>o.bits>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("variant,id,offset,bits,events,writes,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");
 std::ofstream admission("/output/admission.csv");admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned v:{0u,512u,2512u,1512u,1032u,1008u,1u,16u}) {
  std::vector<char> log(1<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;
  std::string path="/"+std::to_string(v)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(v)+"-verifier.log")<<log.data();
  if(rc){admission<<v<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<v<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  unsigned capacity=(v==1 || v==16)?0:v%1000;
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0;
  for(const auto &p:cases) {
   if(capacity && p.blocks>capacity)continue;
   Answer ref=initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];if(ref.offset!=n.offset || ref.bits!=n.bits)return 3;
   std::vector<U32> image(s.input,s.input+INPUT_WORDS);image[OFF_OFFSET/4]=ref.offset;image[BITS_OFFSET/4]=ref.bits;
   unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0;
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<8192) {
    status=enter();U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=~0ULL;if(s.frame[4]!=1)prefixErrors++;}
   }
   unsigned resultErrors=status!=1 || s.frame[4]!=2 || s.frame[5]!=0 || s.input[OFF_OFFSET/4]!=ref.offset || s.input[BITS_OFFSET/4]!=ref.bits;
   unsigned traceErrors=prefixErrors+(s.control[1]!=n.events);
   if(s.control[1]<=TRACE_EVENTS && s.control[1]==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=!std::equal(image.begin(),image.end(),s.input),accessErrors=s.control[0],writes=0;U64 events=s.control[1];
   for(U64 i=0;i<events && i<TRACE_EVENTS;i++)writes+=bool(s.trace[i][1]&256);
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<v<<','<<p.id<<','<<ref.offset<<','<<ref.bits<<','<<events<<','<<writes<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
