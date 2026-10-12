// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <memory>
#include <cstdarg>
#include "fixture.h"
#include "cases.h"
extern "C" {bool option_native(const char *,const char *);bool option_observed(const char *,const char *);}
static const char *list_base,*option_base;static std::vector<U64> observed,nativeCalls;
extern "C" U64 native_read(U64 address,U64 role) {
 const char *base=(role==0 || role==2)?option_base:list_base;U64 index=address-(U64)base;if(role>3 || index>=INPUT_BYTES)__builtin_trap();unsigned value=*(const unsigned char *)address;observed.push_back((role<<32)|(index<<8)|value);return value;
}
extern "C" U64 native_call(U64 kind,U64 a,U64 b,U64 count) {
 U64 x=a-(U64)(kind?list_base:option_base),y=kind?b-(U64)option_base:0;if(kind>1 || x>=INPUT_BYTES || y>=INPUT_BYTES)__builtin_trap();nativeCalls.insert(nativeCalls.end(),{kind,x,y,count});return 1;
}
struct Oracle {U64 result;std::vector<U64> events,calls;};
static void writeCalls(std::ofstream &f,U64 id,const std::vector<U64> &calls){U64 h[2]={id,calls.size()/4};f.write((char *)h,sizeof(h));f.write((char *)calls.data(),calls.size()*8);}
static void writeEvents(std::ofstream &f,U64 id,U64 result,const std::vector<U64> &events){U64 h[3]={id,result,events.size()};f.write((char *)h,sizeof(h));f.write((char *)events.data(),events.size()*8);}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto inputs=cases();unsigned errors=0;libbpf_set_print(diagnostic);
 if(native) {
  puts("id,list_bytes,option_bytes,null_option,result,observed_result,reference,reads,length_reads,compare_list_reads,compare_option_reads,control_reads,input_errors,errors,callee_calls");std::ofstream callOracle("/output/oracle-calls.bin",std::ios::binary);std::ofstream oracle("/output/oracle.bin",std::ios::binary);
  for(const auto &c:inputs) {
   auto beforeList=c.list,beforeOption=c.option;list_base=c.list.c_str();option_base=c.null_option?nullptr:c.option.c_str();observed.clear();nativeCalls.clear();bool result=option_native(list_base,option_base),traced=option_observed(list_base,option_base),ref=reference(c);unsigned inputErrors=beforeList!=c.list || beforeOption!=c.option;unsigned counts[4]={};for(auto e:observed)counts[e>>32]++;
   bool bad=result!=traced || result!=ref || inputErrors || counts[0]!=(c.list.c_str()[0]?visible(c.option).size()+1:0) || counts[1]!=counts[2];errors+=bad;writeEvents(oracle,c.id,result,observed);writeCalls(callOracle,c.id,nativeCalls);
   printf("%u,%zu,%zu,%u,%u,%u,%u,%zu,%u,%u,%u,%u,%u,%u,%zu\n",c.id,c.list.size(),c.option.size(),c.null_option,result,traced,ref,observed.size(),counts[0],counts[1],counts[2],counts[3],inputErrors,bad,nativeCalls.size()/4);
  }return errors?3:0;
 }
 std::ifstream callOracle("/oracle-calls.bin",std::ios::binary);std::ifstream oracle("/oracle.bin",std::ios::binary);std::vector<Oracle> expected;for(const auto &c:inputs){U64 h[3];if(!oracle.read((char *)h,sizeof(h)) || h[0]!=c.id || h[1]>1 || h[2]>1000000)return 3;Oracle n={h[1],std::vector<U64>(h[2]),{}};if(!oracle.read((char *)n.events.data(),h[2]*8) || n.result!=reference(c))return 3;U64 ch[2];if(!callOracle.read((char *)ch,sizeof(ch)) || ch[0]!=c.id || ch[1]>16384)return 3;n.calls.resize(ch[1]*4);if(!callOracle.read((char *)n.calls.data(),n.calls.size()*8))return 3;expected.push_back(std::move(n));}char extra;if(oracle.read(&extra,1))return 3;
 puts("variant,id,list_bytes,option_bytes,null_option,result,oracle,reads,length_reads,compare_list_reads,compare_option_reads,control_reads,calls,pending,pending_result_errors,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors,callee_calls,callee_call_errors,child0_calls,child0_pending,child1_calls,child1_pending,child_initializations");std::ofstream admission("/output/admission.csv");admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";std::ofstream callActual("/output/calls.bin",std::ios::binary);std::ofstream actual("/output/events.bin",std::ios::binary);auto storage=std::make_unique<Store>();auto snapshot=std::make_unique<Store>();Store &s=*storage;
 for(unsigned q:{1u,101u,116u}) {
  std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  for(const auto &c:inputs) {
   s={};s.frame[3]=c.null_option;s.frame[5]=0xdeadbeef;memcpy(s.input,c.list.c_str(),c.list.size()+1);memcpy(s.option,c.option.c_str(),c.option.size()+1);*snapshot=s;const auto &n=expected[c.id];unsigned key=0,calls=0,pending=0,status=0,runErrors=0,pendingErrors=0,traceErrors=0;observed.clear();nativeCalls.clear();
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return test.retval;};
   while(!status && calls<100000) {
    s.control[1]=0;s.call_count=0;std::fill(std::begin(s.trace),std::end(s.trace),0);status=enter();if(s.call_count>TRACE_CALLS){traceErrors++;break;}for(U64 i=0;i<s.call_count;i++)nativeCalls.insert(nativeCalls.end(),s.call_trace[i],s.call_trace[i]+4);if(s.control[1]>TRACE_EVENTS){traceErrors++;break;}for(U64 i=0;i<s.control[1];i++)observed.push_back(s.trace[i]);if(!status){pending++;pendingErrors+=s.frame[5]!=0xdeadbeef;}
   }
   U64 result=s.frame[5],faults=s.control[0];unsigned counts[4]={};for(auto e:observed){if((e>>32)>3){traceErrors++;continue;}counts[e>>32]++;}traceErrors+=observed!=n.events || s.control[2]!=observed.size();unsigned inputErrors=memcmp(s.input,snapshot->input,sizeof(s.input))!=0 || memcmp(s.option,snapshot->option,sizeof(s.option))!=0,resultErrors=status!=1 || result!=n.result;writeEvents(actual,c.id,result,observed);writeCalls(callActual,c.id,nativeCalls);unsigned callErrors=nativeCalls!=n.calls;
   s.control[1]=0;s.call_count=0;std::fill(std::begin(s.trace),std::end(s.trace),0);*snapshot=s;unsigned done=enter()!=1 || memcmp(&s,snapshot.get(),sizeof(s));s.frame[4]=99;*snapshot=s;unsigned invalid=enter()!=2 || memcmp(&s,snapshot.get(),sizeof(s));errors+=callErrors+pendingErrors+traceErrors+inputErrors+resultErrors+faults+done+invalid+runErrors;
   printf("%u,%u,%zu,%zu,%u,%llu,%llu,%zu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%u,%u,%u",q,c.id,c.list.size(),c.option.size(),c.null_option,result,n.result,observed.size(),counts[0],counts[1],counts[2],counts[3],calls,pending,pendingErrors,traceErrors,inputErrors,resultErrors,faults,done,invalid,runErrors);
   printf(",%zu,%u,%llu,%llu,%llu,%llu,%llu\n",nativeCalls.size()/4,callErrors,s.control[3],s.control[4],s.control[5],s.control[6],s.control[7]);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<inputs.size()*3<<','<<errors<<'\n';return errors?6:0;
}
