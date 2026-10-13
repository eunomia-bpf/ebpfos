// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include <iostream>
#include "cases.h"
extern "C" bool equal_native(void *,void *);
extern "C" bool equal_traced(void *,void *);
static Store *observed;
static std::vector<U64> observedTrace;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 base=(U64)observed->input,offset=address-base,value=0;
 if(width!=8 || offset>sizeof(observed->input)-8){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,8);U64 count=observed->control[1]++;
 (void)count;observedTrace.push_back(offset);observedTrace.push_back(pointer);observedTrace.push_back(pointer && value ? value-base+ADDRESS_BASE : value);return value;
}

static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,reads;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,left_bits,right_bits,left_nodes,right_nodes,left_count,right_count,left_flags,right_flags,left_null,right_null,alias,result,traced_result,expected,reads,input_errors,errors");
  for(const auto &p:cases) {
   U64 base=(U64)s.input;initialize(s,p,base);U64 ref=expected(p);std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   U64 original=equal_native((void *)s.frame[0],(void *)s.frame[1]);
   observed=&s;observedTrace.clear();U64 traced=equal_traced((void *)s.frame[0],(void *)s.frame[1]);
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=ref || traced!=original || inputErrors || s.control[0];errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(auto value:observedTrace)oracle<<' '<<value;oracle<<'\n';
   const auto &a=p.left;const auto &b=p.alias?p.left:p.right;
   std::cout<<p.id<<','<<p.kind<<','<<a.bits<<','<<b.bits<<','<<a.values.size()<<','<<b.values.size()<<','<<a.count<<','<<b.count<<','<<a.flags<<','<<b.flags<<','<<a.absent<<','<<b.absent<<','<<p.alias<<','<<original<<','<<traced<<','<<ref<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';

  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> oracleCases;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>16384)return 3;
  o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;oracleCases.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,reads,calls,pending,phase1_pending,phase2_pending,phase3_pending,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=6;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();if(!q)return 5;
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
   if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0;U64 base=ADDRESS_BASE;
  for(const auto &p:cases) {
   initialize(s,p,base);U64 ref=expected(p);if(ref!=oracleCases[p.id].result)return 3;std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   unsigned calls=0,pending=0,status=0,runErrors=0,phase1=0,phase2=0,phase3=0,pendingResultErrors=0,prefixErrors=0;observedTrace.clear();
   auto clearTrace=[&](){s.control[1]=0;memset(s.trace,0,sizeof(s.trace));};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned rv=run();if(rv==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return rv;};
   while(!status && calls<32768) {
    clearTrace();status=enter();
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]==1)phase1++;else if(s.frame[4]==2)phase2++;else if(s.frame[4]==3)phase3++;else runErrors++;}
    if(s.control[1]>TRACE_EVENTS){runErrors++;break;}
    observedTrace.insert(observedTrace.end(),(U64 *)s.trace,(U64 *)s.trace+s.control[1]*3);
    const auto &oracle=oracleCases[p.id];
    if(observedTrace.size()>oracle.trace.size())prefixErrors++;
    else prefixErrors+=!std::equal(observedTrace.begin(),observedTrace.end(),oracle.trace.begin());
    prefixErrors+=!std::equal(before.begin(),before.end(),s.input);
   }
   U64 result=s.frame[5],reads=observedTrace.size()/3,readErrors=s.control[0];auto &n=oracleCases[p.id];
   unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(reads!=n.reads),inputErrors=!std::equal(before.begin(),before.end(),s.input);
   traceErrors+=observedTrace!=n.trace;
   clearTrace();
   Store completed=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=resultErrors+traceErrors+inputErrors+readErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<reads<<','<<calls<<','<<pending<<','<<phase1<<','<<phase2<<','<<phase3<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<readErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<'\n';

  }bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
