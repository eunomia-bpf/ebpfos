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

 std::ifstream layoutFile("/layouts.txt");struct Layout {U64 variant,own,total,done,offset[2],bytes[2],phase[2];};std::vector<Layout> layouts;
 for(unsigned q:{101u,116u,201u,216u}){Layout l={};if(!(layoutFile>>l.variant>>l.own>>l.total>>l.done>>l.offset[0]>>l.bytes[0]>>l.phase[0]>>l.offset[1]>>l.bytes[1]>>l.phase[1]) || l.variant!=q || l.total>sizeof(Store::frame) || l.offset[1]+l.bytes[1]!=l.total || l.offset[0]!=l.own)return 3;layouts.push_back(l);}
 puts("trial,variant,id,child,requested_depth,actual_depth,caller_phase_before,caller_phase_failed,result_failed,status0,status1,status2,failed_reads,failed_calls,child_changes,input_changes,commit_errors,restored,final_status,final_result,oracle,reads,callee_calls,entries,errors,false_completion");
 std::ofstream admission("/output/admission.csv");admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";
 std::ofstream failures("/output/failures.csv");failures<<"trial,variant,id,child,attempt,status,caller_phase,caller_result,child_phase,reads,calls,child_changed,input_changed,errors\n";
 std::ofstream actual("/output/events.bin",std::ios::binary),callActual("/output/calls.bin",std::ios::binary),childCopies("/output/child-copies.bin",std::ios::binary);
 auto storage=std::make_unique<Store>(),snapshot=std::make_unique<Store>();Store &s=*storage;unsigned trial=0,restoredCount=0,falseCount=0;
 for(const auto &l:layouts) {
  auto q=l.variant;bool correct=q<200;std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();return 4;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  for(const auto &c:inputs) {for(unsigned child:{0u,1u}) {for(unsigned depth:{16u,32u}) {
   s={};s.frame[5]=0xdeadbeef;memcpy(s.input,c.list.c_str(),c.list.size()+1);memcpy(s.option,c.option.c_str(),c.option.size()+1);*snapshot=s;const auto &n=expected[c.id];unsigned key=0,entries=0,status=0,bad=0;observed.clear();nativeCalls.clear();U64 off=l.offset[child]/8,valid=0,caller=0,actualDepth=0;
   auto enter=[&](){s.control[1]=0;s.call_count=0;if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){bad++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){bad++;return 4u;}entries++;if(s.call_count>TRACE_CALLS || s.control[1]>TRACE_EVENTS){bad++;return 4u;}for(U64 i=0;i<s.call_count;i++)nativeCalls.insert(nativeCalls.end(),s.call_trace[i],s.call_trace[i]+4);for(U64 i=0;i<s.control[1];i++)observed.push_back(s.trace[i]);return test.retval;};
   bool paused=false;while(!status && entries<10000){status=enter();actualDepth=s.control[4+2*child];if(!status && s.frame[4]==l.phase[child] && s.frame[off+4]==1 && actualDepth>=depth){paused=true;break;}}
   if(!paused || s.frame[5]!=0xdeadbeef)return 5;valid=s.frame[off+4];caller=s.frame[4];U64 readsBefore=s.control[2],callsBefore=nativeCalls.size(),initBefore=s.control[7];
   if(observed.size()>n.events.size() || !std::equal(observed.begin(),observed.end(),n.events.begin()) || nativeCalls.size()>n.calls.size() || !std::equal(nativeCalls.begin(),nativeCalls.end(),n.calls.begin()))return 5;
   s.frame[off+4]=99;std::vector<unsigned char> childBefore(l.bytes[child]);memcpy(childBefore.data(),s.frame+off,childBefore.size());U64 h[3]={trial,l.bytes[child],4};childCopies.write((char *)h,sizeof(h));childCopies.write((char *)childBefore.data(),childBefore.size());unsigned statuses[3]={},childChanges=0,inputChanges=0,commitErrors=0;U64 failedReads=0,failedCalls=0,phaseFailed=0,resultFailed=0;
   for(unsigned attempt=0;attempt<3;attempt++) {
    statuses[attempt]=enter();unsigned changed=memcmp(childBefore.data(),s.frame+off,childBefore.size())!=0,inputChanged=memcmp(s.input,snapshot->input,sizeof(s.input))!=0 || memcmp(s.option,snapshot->option,sizeof(s.option))!=0;childChanges+=changed;inputChanges+=inputChanged;failedReads+=s.control[1];failedCalls+=s.call_count;
    unsigned committed=statuses[attempt]!=(correct?2u:1u) || s.frame[4]!=(correct?caller:l.done) || s.frame[5]!=(correct?0xdeadbeef:2);commitErrors+=committed;unsigned eventBad=committed+changed+inputChanged+(s.control[2]!=readsBefore)+(nativeCalls.size()!=callsBefore)+(s.control[7]!=initBefore)+(s.control[1]!=0)+(s.call_count!=0)+(s.control[0]!=0);bad+=eventBad;
    failures<<trial<<','<<q<<','<<c.id<<','<<child<<','<<attempt<<','<<statuses[attempt]<<','<<s.frame[4]<<','<<s.frame[5]<<','<<s.frame[off+4]<<','<<s.control[1]<<','<<s.call_count<<','<<changed<<','<<inputChanged<<','<<eventBad<<'\n';childCopies.write((char *)(s.frame+off),childBefore.size());
   }
   phaseFailed=s.frame[4];resultFailed=s.frame[5];status=statuses[2];
   if(correct){s.frame[off+4]=valid;status=0;while(!status && entries<10000)status=enter();bad+=(status!=1)+(s.frame[5]!=n.result)+(observed!=n.events)+(nativeCalls!=n.calls)+(s.control[2]!=observed.size());restoredCount++;}
   else {bad+=(status!=1)+(s.frame[5]!=2)+(s.frame[5]==n.result)+(s.frame[4]!=l.done);falseCount++;}
   bad+=s.control[0]+(memcmp(s.input,snapshot->input,sizeof(s.input))!=0)+(memcmp(s.option,snapshot->option,sizeof(s.option))!=0);errors+=bad;writeEvents(actual,trial,s.frame[5],observed);writeCalls(callActual,trial,nativeCalls);
   printf("%u,%llu,%u,%u,%u,%llu,%llu,%llu,%llu,%u,%u,%u,%llu,%llu,%u,%u,%u,%u,%u,%llu,%llu,%zu,%zu,%u,%u,%u\n",trial,q,c.id,child,depth,actualDepth,caller,phaseFailed,resultFailed,statuses[0],statuses[1],statuses[2],failedReads,failedCalls,childChanges,inputChanges,commitErrors,correct,status,s.frame[5],n.result,observed.size(),nativeCalls.size()/4,entries,bad,!correct);trial++;
  }}}
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"trials,restored_comparisons,expected_false_completions,failed_entries,errors\n"<<trial<<','<<restoredCount<<','<<falseCount<<','<<trial*3<<','<<errors<<'\n';return errors?6:0;
}
