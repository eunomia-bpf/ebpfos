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
extern "C" {U64 compare_native(U64,U64,U64,U64,U64);U64 compare_observed(U64,U64,U64,U64,U64);}
static const char *left_base,*right_base;static std::vector<U64> observed,nativeCalls;
extern "C" U64 native_read(U64 address,U64 role) {
 const char *base=role==1?left_base:right_base;U64 index=address-(U64)base;if((role!=1 && role!=2) || index>=INPUT_BYTES)__builtin_trap();unsigned value=*(const unsigned char *)address;observed.push_back((role<<32)|(index<<8)|value);return value;
}
extern "C" U64 native_call(U64 kind,U64 a,U64 b,U64 count) {
 U64 x=a-(U64)left_base,y=b-(U64)right_base;if(kind!=1 || x>=INPUT_BYTES || y>=INPUT_BYTES)__builtin_trap();nativeCalls.insert(nativeCalls.end(),{kind,x,y,count});return 1;
}
struct Oracle {U64 result;std::vector<U64> events,calls;};
static void writeCalls(std::ofstream &f,U64 id,const std::vector<U64> &calls){U64 h[2]={id,calls.size()/4};f.write((char *)h,sizeof(h));f.write((char *)calls.data(),calls.size()*8);}
static void writeEvents(std::ofstream &f,U64 id,U64 result,const std::vector<U64> &events){U64 h[3]={id,result,events.size()};f.write((char *)h,sizeof(h));f.write((char *)events.data(),events.size()*8);}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto inputs=cases();unsigned errors=0;libbpf_set_print(diagnostic);
 if(native) {
  puts("id,prefix,difference,count64,count32,result,signed_result,observed_result,reference,reads,callee_calls,input_errors,errors");std::ofstream callOracle("/output/oracle-calls.bin",std::ios::binary),oracle("/output/oracle.bin",std::ios::binary);
  for(const auto &c:inputs) {
   auto beforeLeft=c.left,beforeRight=c.right;left_base=c.left.c_str();right_base=c.right.c_str();observed.clear();nativeCalls.clear();U64 result=compare_native((U64)left_base,c.count,(U64)right_base,0,0),traced=compare_observed((U64)left_base,c.count,(U64)right_base,0,0),ref=reference(c);unsigned changed=beforeLeft!=c.left || beforeRight!=c.right;unsigned bad=result!=traced || result!=ref || changed || nativeCalls!=std::vector<U64>({1,0,0,uint32_t(c.count)});errors+=bad;writeEvents(oracle,c.id,result,observed);writeCalls(callOracle,c.id,nativeCalls);
   printf("%u,%u,%d,%llu,%u,%llu,%lld,%llu,%llu,%zu,%zu,%u,%u\n",c.id,c.prefix,c.difference,(U64)c.count,uint32_t(c.count),result,(long long)result,traced,ref,observed.size(),nativeCalls.size()/4,changed,bad);
  }return errors?3:0;
 }
 std::ifstream callOracle("/oracle-calls.bin",std::ios::binary),oracle("/oracle.bin",std::ios::binary);std::vector<Oracle> expected;for(const auto &c:inputs){U64 h[3];if(!oracle.read((char *)h,sizeof(h)) || h[0]!=c.id || h[2]>1000000)return 3;Oracle n={h[1],std::vector<U64>(h[2]),{}};if(!oracle.read((char *)n.events.data(),h[2]*8) || n.result!=reference(c))return 3;U64 ch[2];if(!callOracle.read((char *)ch,sizeof(ch)) || ch[0]!=c.id || ch[1]!=1)return 3;n.calls.resize(ch[1]*4);if(!callOracle.read((char *)n.calls.data(),n.calls.size()*8))return 3;expected.push_back(std::move(n));}char extra;if(oracle.read(&extra,1) || callOracle.read(&extra,1))return 3;
 struct Layout {U64 variant,own,total,done,offset,bytes,phase;};std::vector<Layout> layouts;std::ifstream layoutFile("/layouts.txt");for(unsigned q:{101u,116u,201u,216u}){Layout l={};if(!(layoutFile>>l.variant>>l.own>>l.total>>l.done>>l.offset>>l.bytes>>l.phase) || l.variant!=q || l.total>sizeof(Store::frame) || l.offset!=l.own || l.offset+l.bytes!=l.total)return 3;layouts.push_back(l);}
 puts("variant,id,prefix,count64,count32,result,signed_result,oracle,child_word,low_word_equal,full_word_equal,reads,callee_calls,entries,pending,child_steps,child_pending,initializations,pending_result_errors,trace_errors,input_errors,result_errors,child_result_errors,done_errors,invalid_errors,test_run_errors,expected_mismatch");
 std::ofstream admission("/output/admission.csv");admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";std::ofstream actual("/output/events.bin",std::ios::binary),callActual("/output/calls.bin",std::ios::binary);auto storage=std::make_unique<Store>(),snapshot=std::make_unique<Store>();Store &s=*storage;unsigned comparisons=0,expectedMismatches=0;
 for(const auto &l:layouts) {
  auto q=l.variant;bool correct=q<200;std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();return 4;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  for(const auto &c:inputs) {
   s={};s.frame[2]=c.count;s.frame[5]=0xdeadbeef;memcpy(s.input,c.left.c_str(),c.left.size()+1);memcpy(s.option,c.right.c_str(),c.right.size()+1);*snapshot=s;const auto &n=expected[c.id];unsigned key=0,entries=0,status=0,pending=0,runErrors=0,pendingErrors=0,traceErrors=0;observed.clear();nativeCalls.clear();
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}entries++;return test.retval;};
   while(!status && entries<10000){s.control[1]=0;s.call_count=0;status=enter();if(s.control[1]>TRACE_EVENTS || s.call_count>TRACE_CALLS){traceErrors++;break;}for(U64 i=0;i<s.call_count;i++)nativeCalls.insert(nativeCalls.end(),s.call_trace[i],s.call_trace[i]+4);for(U64 i=0;i<s.control[1];i++)observed.push_back(s.trace[i]);if(!status){pending++;pendingErrors+=s.frame[5]!=0xdeadbeef || s.frame[4]!=l.phase;}}
   U64 result=s.frame[5],child=s.frame[l.offset/8+5],wanted=correct?n.result:U64(uint32_t(n.result));unsigned full=result==n.result,low=uint32_t(result)==uint32_t(n.result),expectedMismatch=!correct && !full;expectedMismatches+=expectedMismatch;unsigned resultErrors=status!=1 || result!=wanted || !low,childErrors=child!=U64(uint32_t(n.result)) || s.frame[l.offset/8+4]!=2 || s.frame[4]!=l.done;traceErrors+=observed!=n.events || nativeCalls!=n.calls || s.control[2]!=observed.size() || s.control[3]!=s.control[4]+1 || s.control[7]!=1;unsigned inputErrors=memcmp(s.input,snapshot->input,sizeof(s.input))!=0 || memcmp(s.option,snapshot->option,sizeof(s.option))!=0 || s.frame[2]!=c.count;writeEvents(actual,c.id,result,observed);writeCalls(callActual,c.id,nativeCalls);
   s.control[1]=0;s.call_count=0;*snapshot=s;unsigned done=enter()!=1 || memcmp(&s,snapshot.get(),sizeof(s));s.frame[4]=99;*snapshot=s;unsigned invalid=enter()!=2 || memcmp(&s,snapshot.get(),sizeof(s));errors+=pendingErrors+traceErrors+inputErrors+resultErrors+childErrors+done+invalid+runErrors+s.control[0];comparisons++;
   printf("%llu,%u,%u,%llu,%u,%llu,%lld,%llu,%llu,%u,%u,%zu,%zu,%u,%u,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",q,c.id,c.prefix,(U64)c.count,uint32_t(c.count),result,(long long)result,n.result,child,low,full,observed.size(),nativeCalls.size()/4,entries,pending,s.control[3],s.control[4],s.control[7],pendingErrors,traceErrors,inputErrors,resultErrors,childErrors,done,invalid,runErrors,expectedMismatch);
  }bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"comparisons,correct_comparisons,expected_full_word_mismatches,errors\n"<<comparisons<<','<<inputs.size()*2<<','<<expectedMismatches<<','<<errors<<'\n';return errors?6:0;
}
