// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <sstream>
#include <cstdarg>
#include "fixture.h"
extern "C" U64 sequence_native(void *);
extern "C" U64 sequence_traced(void *);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 base=(U64)observed->input,offset=address-base,value=0;
 if(offset+width>sizeof(observed->input) || (width!=1 && width!=4 && width!=8)){observed->control[9]++;return 0;}
 producer_event(observed,offset,width);memcpy(&value,(void *)address,width);
 U64 count=observed->control[10]++;if(count<TRACE_EVENTS){observed->trace[count][0]=offset;observed->trace[count][1]=(width<<1)|pointer;observed->trace[count][2]=pointer ? value-base : value;}return value;
}
struct Plan {unsigned id;U64 seq,distance,failures,kind,state,lost,advance,scenario;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](U64 seq,U64 distance,U64 failures,U64 kind,U64 state,U64 lost,U64 advance,U64 scenario){out.push_back({unsigned(out.size()),seq,distance,failures,kind,state,lost,advance,scenario});};
 for(U64 seq:{0ULL,1ULL,3ULL,4ULL,7ULL,128ULL,~0ULL-8,~0ULL})for(U64 distance:{0ULL,1ULL,3ULL})for(U64 state:{2ULL,3ULL})for(U64 lost:{0ULL,1ULL})add(seq,distance,0,0,state,lost,17,0);
 for(U64 seq:{1ULL,4ULL,7ULL})for(U64 failures:{1ULL,2ULL,16ULL,64ULL})for(U64 kind:{0ULL,1ULL,2ULL,3ULL,4ULL})add(seq,3,failures,kind,2,0,17,0);
 add(0,0,0,0,0,0,0,1);for(U64 distance:{0ULL,1ULL,3ULL})add(0,distance,0,0,0,0,0,2);
 return out;
}
static void initialize(Store &s,const Plan &p,bool pointers) {
 s={};s.input[0]=2;s.control[0]=p.seq;s.control[1]=p.distance;s.control[2]=p.failures;s.control[3]=p.kind;s.control[4]=p.state;s.control[5]=p.lost;s.control[6]=p.advance;s.control[11]=p.scenario;s.control[12]=p.failures?4:0;
 if(pointers){s.frame[1]=(U64)s.input;s.input[1]=(U64)(s.input+6);s.input[2]=(U64)(s.input+18);}
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,attempts,reads,input[INPUT_WORDS];std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,sequence,distance,failures,kind,final_state,lost_data,late_head_increment,scenario,result,expected,attempts,reads,original_checked,original_result,errors");
  Store s;
  for(const auto &p:cases) {
   U64 original=0;bool originalChecked=p.failures==0;
   if(originalChecked){initialize(s,p,true);producer_event(&s,40,8);original=sequence_native(s.input);}
   initialize(s,p,true);observed=&s;U64 result=sequence_traced(s.input),expected=expected_result(&s);
   bool bad=result!=expected || (originalChecked && original!=result) || s.control[9] || s.control[10]>TRACE_EVENTS || s.control[7]!=p.failures+1;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[7]<<' '<<s.control[10];
   for(unsigned n=0;n<INPUT_WORDS;n++)oracle<<' '<<(n==1 || n==2 ? s.input[n]-(U64)s.input : s.input[n]);
   for(U64 n=0;n<s.control[10]*3 && n<TRACE_EVENTS*3;n++)oracle<<' '<<((U64 *)s.trace)[n];oracle<<'\n';
   printf("%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%llu,%u\n",p.id,p.seq,p.distance,p.failures,p.kind,p.state,p.lost,p.advance,p.scenario,result,expected,s.control[7],s.control[10],originalChecked,original,bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.attempts>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;
  for(auto &value:o.input)if(!(oracle>>value))return 3;o.trace.resize(o.reads*3);for(auto &value:o.trace)if(!(oracle>>value))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,sequence,failures,kind,result,oracle,attempts,reads,calls,pending,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 Store s;
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();if(!q)return 5;
  for(const auto &p:cases) {
   initialize(s,p,false);unsigned key=0,calls=0,pending=0,status=0,runErrors=0;
   auto run=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 3u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 3u;}calls++;return test.retval;};
   while(!status && calls<4096){status=run();if(!status)pending++;}
   U64 result=s.frame[5],reads=s.control[10],attempts=s.control[7],readErrors=s.control[9];auto &n=expected[p.id];
   unsigned resultErrors=status!=1 || result!=n.result || attempts!=n.attempts,traceErrors=reads!=n.reads,inputErrors=0;
   if(reads<=TRACE_EVENTS && reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   for(unsigned i=0;i<INPUT_WORDS;i++){U64 value=i==1 || i==2 ? s.input[i]-s.frame[1] : s.input[i];inputErrors+=value!=n.input[i];}
   Store completed=s;unsigned doneErrors=run()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned again=run();invalid.frame[1]=s.frame[1];invalid.input[1]=s.input[1];invalid.input[2]=s.input[2];unsigned invalidErrors=again!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=resultErrors+traceErrors+inputErrors+readErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%u,%llu,%u,%u,%u\n",q,p.id,p.seq,p.failures,p.kind,result,n.result,attempts,reads,calls,pending,traceErrors,inputErrors,resultErrors,readErrors,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
