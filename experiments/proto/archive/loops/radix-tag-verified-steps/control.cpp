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
#include <cstdint>
#include <climits>
#include "fixture.h"
extern "C" int radix_tag_native(const void *,U64,U32);
extern "C" int radix_tag_traced(const void *,U64,U32);
static Store *observed;
static U64 normalize(U64 value){return value>=(U64)observed->input && value<(U64)observed->input+INPUT_BYTES?value-(U64)observed->input+ADDRESS_BASE:value;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if((width!=1 && width!=4 && width!=8) || offset>INPUT_BYTES-width){observed->control[0]++;return 0;}
 memcpy(&value,observed->input+offset,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=pointer?normalize(value):value;}
 else observed->control[0]++;
 return value;
}
struct Plan {unsigned id,height,tag,pattern;U64 key,index;};
static U64 maxIndex(unsigned height){return height==11?~0ULL:height?((1ULL<<(height*6))-1):0;}
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(unsigned height=0;height<=11;height++)for(unsigned tag=0;tag<3;tag++) {
  U64 maximum=maxIndex(height);
  for(U64 key:{0ULL,maximum,0x9249249249249249ULL&maximum,0x6db6db6db6db6db6ULL&maximum})
   for(unsigned pattern=0;pattern<8;pattern++) {
    if(pattern==6 && height==11)continue;
    U64 index=pattern==6?maximum+1:pattern==7?key^1:key;
    out.push_back({unsigned(out.size()),height,tag,pattern,key,index});
   }
 }
 for(unsigned height:{1u,2u,11u})for(unsigned tag=0;tag<3;tag++)for(U64 slot=0;slot<64;slot++)
  out.push_back({unsigned(out.size()),height,tag,1,slot,slot});
 return out;
}
static unsigned node(unsigned level){return NODE_BASE+level*NODE_STRIDE;}
static void initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base+ROOT;s.frame[1]=p.index;s.frame[2]=p.tag;s.frame[5]=RESULT_SENTINEL;
 put32(&s,ROOT+ROOT_FLAGS,p.pattern==0?0:1u<<(p.tag+25));
 U64 leaf=p.pattern==4?1:p.pattern==5?7:base+LEAF;
 put64(&s,ROOT+ROOT_HEAD,p.height?base+node(0)+2:leaf);
 for(unsigned level=0;level<p.height;level++) {
  unsigned shift=(p.height-level-1)*6,slot=(p.key>>shift)&63;
  s.input[node(level)]=shift;
  U64 next=level+1<p.height?base+node(level+1)+2:leaf;
  if((p.pattern==4 && !level) || (p.pattern==5 && level+1==p.height))next=RETRY_ENTRY;
  put64(&s,node(level)+NODE_SLOTS+slot*8,next);
  bool tagged=!((p.pattern==2 && !level) || (p.pattern==3 && level+1==p.height));
  put64(&s,node(level)+NODE_TAGS+p.tag*8,tagged?1ULL<<slot:0);
 }
}
static U64 model(const Plan &p) {
 if(p.pattern==0 || p.index>maxIndex(p.height))return 0;
 if(!p.height)return 1;
 if(p.pattern==2 || p.pattern==3 || p.pattern==7)return 0;
 return 1;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,height,tag,pattern,key,index,result,traced_result,model,reads,errors,input_errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input);observed=&s;std::array<unsigned char,INPUT_BYTES> before;std::copy(std::begin(s.input),std::end(s.input),before.begin());
   const void *input=(void *)s.frame[0];U64 expected=model(p),result=radix_tag_native(input,p.index,p.tag),traced=radix_tag_traced(input,p.index,p.tag);
   unsigned changed=!std::equal(before.begin(),before.end(),std::begin(s.input));
   unsigned bad=result!=expected || traced!=result || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad+changed;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.height<<','<<p.tag<<','<<p.pattern<<','<<p.key<<','<<p.index<<','<<result<<','<<traced<<','<<expected<<','<<s.control[1]<<','<<bad<<','<<changed<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,height,tag,pattern,key,index,result,oracle,reads,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  if(!q)return 5;
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return status;};
  for(const auto &p:cases) {
   initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];runErrors=0;
   std::array<unsigned char,INPUT_BYTES> before;std::copy(std::begin(s.input),std::end(s.input),before.begin());
   unsigned calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,status=0;
   while(!status && calls<32768) {
    status=enter();calls++;U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]!=1)prefixErrors++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=!std::equal(before.begin(),before.end(),std::begin(s.input)),accessErrors=s.control[0];
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;
   s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<p.height<<','<<p.tag<<','<<p.pattern<<','<<p.key<<','<<p.index<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted==2?0:5;
}
