// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <cstdarg>
#include <fstream>
#include <memory>
#include <array>
#include "cases.h"
extern "C" U64 strcspn_native(const char *,const char *);
extern "C" U64 strcspn_observed(const char *,const char *);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 role){
 U64 base=(U64)(role?observed->reject:observed->input),off=address-base;
 if(role>1 || off>=(role?REJECT_BYTES:INPUT_BYTES))__builtin_trap();U64 value=*(const unsigned char *)address;
 U64 n=observed->control[1]++;if(n>=TRACE_EVENTS)__builtin_trap();observed->trace[n]=(role<<32)|(off<<8)|value;return value;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
static void words(std::ofstream &out,const U64 *data,size_t n){out.write((const char *)data,n*8);}
struct Oracle {U64 result;std::vector<U64> events;};
int main(int argc,char **argv){
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 LiteralData literals{};std::ifstream literalFile("/literals.bin",std::ios::binary);if(!literalFile.read((char *)&literals,sizeof(literals)) || literals.magic!=LITERAL_MAGIC || literals.count!=2)return 3;
 auto inputs=cases(literals);auto storage=std::make_unique<Store>(),snapshot=std::make_unique<Store>();auto &s=*storage;unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);
 if(native){
  std::ofstream oracle("/output/oracle.bin",std::ios::binary),data("/output/inputs.bin",std::ios::binary);
  puts("id,literal,name,input_bytes,result,traced,expected,reads,input_reads,reject_reads,input_errors,errors");
  for(auto &c:inputs){
   initialize(s,c,literals,(U64)s.input,(U64)s.reject);*snapshot=s;U64 ref=reference(c,literals);
   U64 original=strcspn_native((const char *)s.input,(const char *)s.reject);unsigned changed=memcmp(s.input,snapshot->input,sizeof(s.input)) || memcmp(s.reject,snapshot->reject,sizeof(s.reject));
   observed=&s;U64 traced=strcspn_observed((const char *)s.input,(const char *)s.reject);changed+=memcmp(s.input,snapshot->input,sizeof(s.input)) || memcmp(s.reject,snapshot->reject,sizeof(s.reject));
   U64 counts[2]={};for(U64 i=0;i<s.control[1];i++)counts[s.trace[i]>>32]++;
   bool bad=original!=ref || traced!=original || changed || s.control[0];errors+=bad;
   U64 header[3]={c.id,original,s.control[1]};words(oracle,header,3);words(oracle,s.trace,s.control[1]);U64 desc[4]={c.id,c.literal,c.bytes.size(),ref};words(data,desc,4);data.write((char *)s.input,sizeof(s.input));data.write((char *)s.reject,sizeof(s.reject));
   printf("%u,%u,%s,%zu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u\n",c.id,c.literal,c.name.c_str(),c.bytes.size(),original,traced,ref,s.control[1],counts[0],counts[1],changed,bad);
  }return errors?4:0;
 }
 std::ifstream oracle("/oracle.bin",std::ios::binary);std::vector<Oracle> expected;
 for(auto &c:inputs){U64 h[3];if(!oracle.read((char *)h,sizeof(h)) || h[0]!=c.id || h[2]>TRACE_EVENTS)return 3;Oracle o={h[1],std::vector<U64>(h[2])};if(!oracle.read((char *)o.events.data(),h[2]*8) || o.result!=reference(c,literals))return 3;expected.push_back(std::move(o));}char extra;if(oracle.read(&extra,1))return 3;
 std::ofstream admission("/output/admission.csv"),events("/output/events.bin",std::ios::binary),pendingFile("/output/pending.bin",std::ios::binary);admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";
 puts("variant,id,literal,result,oracle,reads,input_reads,reject_reads,calls,pending,phase1,phase2,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");
 for(unsigned q=0;q<4;q++){
  std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=6;
  std::string path="/"+std::to_string(q)+".o";auto *object=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(object);if(q)return 5;continue;}if(!q)return 6;admitted++;
  auto *program=bpf_object__next_program(object,nullptr);int fd=bpf_program__fd(program),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info{};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 5;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  for(auto &c:inputs){
   if(q>=2 && c.literal!=q-2)continue;initialize(s,c,literals,ADDRESS_BASE,REJECT_BASE);*snapshot=s;const auto &n=expected[c.id];std::vector<U64> wanted;for(auto e:n.events)if(q==1 || !(e>>32))wanted.push_back(e);
   unsigned key=0,calls=0,pending=0,status=0,runErrors=0,traceErrors=0,inputErrors=0,pendingErrors=0;std::array<unsigned,2> phases{};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}bpf_test_run_opts test{};test.sz=sizeof(test);if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return test.retval;};
   while(!status && calls<65536){
    status=enter();U64 count=s.control[1];if(count>wanted.size() || count>TRACE_EVENTS)traceErrors++;else traceErrors+=!std::equal(wanted.begin(),wanted.begin()+count,s.trace);
    inputErrors+=memcmp(s.input,snapshot->input,sizeof(s.input)) || memcmp(s.reject,snapshot->reject,sizeof(s.reject));
    if(!status){pending++;pendingErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)traceErrors++;else phases[s.frame[4]-1]++;U64 h[5]={q,c.id,pending,s.frame[4],count};words(pendingFile,h,5);words(pendingFile,s.frame,FRAME_WORDS);words(pendingFile,s.control,4);}
   }
   U64 result=s.frame[5],count=s.control[1];unsigned resultErrors=status!=1 || result!=n.result;traceErrors+=count!=wanted.size();if(count<=TRACE_EVENTS && count==wanted.size())traceErrors+=!std::equal(wanted.begin(),wanted.end(),s.trace);else traceErrors++;
   U64 counts[2]={};for(U64 i=0;i<count && i<TRACE_EVENTS;i++)if((s.trace[i]>>32)<2)counts[s.trace[i]>>32]++;else traceErrors++;
   U64 h[4]={q,c.id,result,count};words(events,h,4);words(events,s.trace,std::min<U64>(count,TRACE_EVENTS));
   U64 faults=s.control[0];Store complete=s;unsigned done=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidError=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+faults+done+invalidError+runErrors+pendingErrors;executed++;
   printf("%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%llu,%u,%u,%u,%u\n",q,c.id,c.literal,result,n.result,count,counts[0],counts[1],calls,pending,phases[0],phases[1],traceErrors,inputErrors,resultErrors,faults,done,invalidError,runErrors,pendingErrors);
  }bpf_object__close(object);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?7:0;
}
