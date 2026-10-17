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
extern "C" bool equality_native(const void *,const void *);
extern "C" bool equality_traced(const void *,const void *);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if((width!=1 && width!=8) || pointer || offset>INPUT_BYTES-width){observed->control[0]++;return 0;}
 memcpy(&value,observed->input+offset,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=width;observed->trace[n][2]=value;}
 else observed->control[0]++;
 return value;
}
static const char *tails[]={"","\n","\n\n","x","y","\r","\r\n","\na"};
struct Plan {unsigned id,length,start,left_tail,right_tail,byte,kind;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned length,unsigned start,unsigned lt,unsigned rt,unsigned byte=97,unsigned kind=0){out.push_back({unsigned(out.size()),length,start,lt,rt,byte,kind});};
 for(unsigned length:{0u,1u,7u,8u,9u,15u,16u,17u,31u,32u,33u,63u,64u,65u,127u,129u})
  for(unsigned start:{0u,3u})for(unsigned lt=0;lt<8;lt++)for(unsigned rt=0;rt<8;rt++)add(length,start,lt,rt);
 for(unsigned length:{257u,511u,513u,1023u,1025u,2047u})for(unsigned start:{0u,3u})for(unsigned lt:{0u,1u})for(unsigned rt:{0u,1u})add(length,start,lt,rt);
 for(unsigned byte=1;byte<256;byte++)for(unsigned lt:{0u,1u})add(17,7,lt,1,byte);
 for(unsigned length:{1u,17u,129u,1025u})for(unsigned kind:{1u,2u,3u})for(unsigned lt:{0u,1u,2u})add(length,3,lt,lt,97,kind);
 for(unsigned length:{0u,1u,17u,257u,2047u})for(unsigned lt:{0u,1u,2u})add(length,3,lt,lt,97,4);
 return out;
}
static void initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base+p.start;s.frame[1]=base+(p.kind==4?p.start:RIGHT_BASE+p.start);s.frame[5]=RESULT_SENTINEL;
 memset(s.input,0xa5,INPUT_BYTES);
 auto *left=s.input+p.start,*right=s.input+RIGHT_BASE+p.start;
 memset(left,p.byte,p.length);memset(right,p.byte,p.length);
 memcpy(left+p.length,tails[p.left_tail],strlen(tails[p.left_tail])+1);
 memcpy(right+p.length,tails[p.right_tail],strlen(tails[p.right_tail])+1);
 if(p.kind>=1 && p.kind<=3){unsigned at=p.kind==1?0:p.kind==2?p.length/2:p.length-1;right[at]=p.byte==255?254:p.byte+1;}
}
static U64 model(const Store &s,const Plan &p) {
 std::string left((const char *)s.input+p.start),right((const char *)s.input+(p.kind==4?p.start:RIGHT_BASE+p.start));
 // Equality or exactly one appended newline. Removing one newline from
 // each input would incorrectly reject two versus one trailing newlines.
 return left==right || left==right+"\n" || left+"\n"==right;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,prefix_length,start,left_tail,right_tail,byte,kind,result,traced_result,model,reads,errors,input_errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input);observed=&s;std::array<unsigned char,INPUT_BYTES> before;std::copy(std::begin(s.input),std::end(s.input),before.begin());
   const void *left=(void *)s.frame[0],*right=(void *)s.frame[1];U64 expected=model(s,p),result=equality_native(left,right),traced=equality_traced(left,right);
   unsigned changed=!std::equal(before.begin(),before.end(),std::begin(s.input));
   unsigned bad=result!=expected || traced!=result || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad+changed;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.length<<','<<p.start<<','<<p.left_tail<<','<<p.right_tail<<','<<p.byte<<','<<p.kind<<','<<result<<','<<traced<<','<<expected<<','<<s.control[1]<<','<<bad<<','<<changed<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,prefix_length,start,left_tail,right_tail,byte,kind,result,oracle,reads,calls,pending,phase1,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");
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
   unsigned calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,status=0;std::array<unsigned,1> phases={};
   while(!status && calls<32768) {
    status=enter();calls++;U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>1)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=!std::equal(before.begin(),before.end(),std::begin(s.input)),accessErrors=s.control[0];
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;
   s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<p.length<<','<<p.start<<','<<p.left_tail<<','<<p.right_tail<<','<<p.byte<<','<<p.kind<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<phases[0]<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted==2?0:5;
}
