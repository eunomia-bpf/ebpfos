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
extern "C" bool timer_native(void *);
extern "C" bool timer_traced(void *);
static Store *observed;
static U64 normalized(U64 value){return value?value-(U64)observed->input+ADDRESS_BASE:0;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if((width!=1 && width!=4 && width!=8) || offset>INPUT_BYTES-width){observed->control[12]++;return 0;}
 writer_before(observed,offset,width);memcpy(&value,observed->input+offset,width);
 U64 count=observed->control[13]++;
 if(count<TRACE_EVENTS){observed->trace[count][0]=offset;observed->trace[count][1]=(width<<1)|(pointer?512:0);observed->trace[count][2]=pointer?normalized(value):value;}
 else observed->control[12]++;
 return value;
}
struct Plan {unsigned id,kind,hold;};
static std::vector<Plan> plans(){std::vector<Plan> out;for(unsigned kind=0;kind<10;kind++)for(unsigned hold:{1u,17u,65u,257u})out.push_back({unsigned(out.size()),kind,hold});return out;}
static void initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base+TIMER_OFFSET;s.frame[3]=RESULT_SENTINEL;
 s.control[0]=p.kind;s.control[1]=p.hold;s.control[5]=base;
 put64(&s,TIMER_OFFSET+TIMER_BASE_OFFSET,base+BASE0_OFFSET);
 if(p.kind==1 || p.kind==4)s.input[TIMER_OFFSET+TIMER_STATE_OFFSET]=1;
 if(p.kind==2 || p.kind==5 || p.kind==6)put64(&s,BASE0_OFFSET+BASE_RUNNING_OFFSET,base+TIMER_OFFSET);
 if((p.kind>=3 && p.kind<=6) || p.kind==10)put32(&s,BASE0_OFFSET+BASE_SEQ_OFFSET,1);
 if(p.kind==8)put64(&s,BASE1_OFFSET+BASE_RUNNING_OFFSET,base+TIMER_OFFSET);
}
static std::array<unsigned char,INPUT_BYTES> image(Store &s) {
 std::array<unsigned char,INPUT_BYTES> bytes;memcpy(bytes.data(),s.input,INPUT_BYTES);
 for(unsigned offset:{TIMER_OFFSET+TIMER_BASE_OFFSET,BASE0_OFFSET+BASE_RUNNING_OFFSET,BASE1_OFFSET+BASE_RUNNING_OFFSET}){
  U64 value=0;memcpy(&value,s.input+offset,8);value=normalized(value);memcpy(bytes.data()+offset,&value,8);
 }return bytes;
}
static bool stable(Store &s) {
 U32 a=0,b=0;memcpy(&a,s.input+BASE0_OFFSET+BASE_SEQ_OFFSET,4);memcpy(&b,s.input+BASE1_OFFSET+BASE_SEQ_OFFSET,4);
 put32(&s,BASE0_OFFSET+BASE_SEQ_OFFSET,a&~1u);put32(&s,BASE1_OFFSET+BASE_SEQ_OFFSET,b&~1u);
 std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),s.input,INPUT_BYTES);
 bool result=timer_native(s.input+TIMER_OFFSET);
 if(memcmp(before.data(),s.input,INPUT_BYTES))std::abort();
 put32(&s,BASE0_OFFSET+BASE_SEQ_OFFSET,a);put32(&s,BASE1_OFFSET+BASE_SEQ_OFFSET,b);return result;
}
static bool stableModel(Store &s) {
 U64 base=0,running=0;memcpy(&base,s.input+TIMER_OFFSET+TIMER_BASE_OFFSET,8);
 memcpy(&running,(void *)(base+BASE_RUNNING_OFFSET),8);
 return s.input[TIMER_OFFSET+TIMER_STATE_OFFSET] || running==(U64)s.input+TIMER_OFFSET;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::array<unsigned char,INPUT_BYTES> final;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,hold,result,expected,reads,sequence_reads,base_reads,changed,initial_original,final_original,final_model,final_differs,errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input);observed=&s;bool first=stable(s);
   bool result=timer_traced(s.input+TIMER_OFFSET),expected=p.kind!=0 && p.kind!=3;
   auto final=image(s);bool last=stable(s),model=stableModel(s);
   unsigned bad=result!=expected || last!=model || s.control[12] || s.control[13]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[13];for(U64 i=0;i<s.control[13]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];
   for(unsigned value:final)oracle<<' '<<value;oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.hold<<','<<result<<','<<expected<<','<<s.control[13]<<','<<s.control[2]<<','<<s.control[3]<<','<<s.control[4]<<','<<first<<','<<last<<','<<model<<','<<(last!=result)<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;
  for(auto &v:o.final){unsigned value;if(!(oracle>>value) || value>255)return 3;v=value;}expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,reads,calls,pending,phase1,phase2,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 std::ofstream odd("/output/permanent-odd.csv");odd<<"quantum,groups,status,phase,sequence_reads,reads,result_untouched,errors\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(8<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return status;};
  for(const auto &p:cases) {
   initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];runErrors=0;
   unsigned calls=0,pending=0,prefixErrors=0,pendingResultErrors=0;std::array<unsigned,2> phases={};unsigned status=0;
   while(!status && calls<8192) {
    status=enter();calls++;U64 count=s.control[13];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[3]!=RESULT_SENTINEL;if(s.frame[2]<1 || s.frame[2]>2)prefixErrors++;else phases[s.frame[2]-1]++;}
   }
   U64 result=s.frame[3],events=s.control[13];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=memcmp(s.input,n.final.data(),INPUT_BYTES)!=0,accessErrors=s.control[12];
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;
   s.frame[2]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<'\n';
  }
  initialize(s,Plan{0,10,0},ADDRESS_BASE);runErrors=0;unsigned status=0;
  for(unsigned i=0;i<64;i++) {status=enter();if(status)break;}
  unsigned bad=status!=0 || s.frame[2]!=2 || s.frame[3]!=RESULT_SENTINEL || s.control[12] || runErrors || s.control[2]!=64*q+1 || s.control[13]!=64*q+2;
  errors+=bad;odd<<q<<",64,"<<status<<','<<s.frame[2]<<','<<s.control[2]<<','<<s.control[13]<<','<<(s.frame[3]==RESULT_SENTINEL)<<','<<bad<<'\n';odd.flush();
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
