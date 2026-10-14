// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <array>
#include <vector>
#include <fstream>
#include <iostream>
#include <cstring>
#include <cstdlib>
#include <cstdarg>
#include "fixture.h"
extern "C" bool pid_lookup_native(void *,unsigned);
extern "C" bool pid_lookup_traced(void *,unsigned);
alignas(64) unsigned char pid_lookup_input[INPUT_BYTES];
static Store s;
static U64 norm(U64 v){return v?v-(U64)pid_lookup_input+ADDRESS_BASE:0;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 off=address-(U64)pid_lookup_input,value=0;
 if((width!=4 && width!=8) || off>INPUT_BYTES-width){s.control[9]++;return 0;}
 writer_before(pid_lookup_input,s.control,off,width);memcpy(&value,pid_lookup_input+off,width);
 U64 n=s.control[10]++;if(n<TRACE_EVENTS){s.trace[n][0]=off;s.trace[n][1]=(width<<1)|(pointer?512:0);s.trace[n][2]=pointer?norm(value):value;}else s.control[9]++;
 return value;
}
struct Plan {unsigned id,kind,odd,retries;U32 initial,pid;bool null_list;};
static std::vector<Plan> plans(){
 std::vector<Plan> out;
 for(U32 pid:{0u,1u,63u,64u,16383u,16384u,0x3fffffu,0x400000u,0x1fc0403fu,0x3fffffc0u,0x3fffffffu})
  for(unsigned kind=0;kind<8;kind++)for(unsigned odd:{0u,1u,17u})for(unsigned retries:{0u,1u,7u})for(U32 initial:{0u,0xfffffffeu})out.push_back({unsigned(out.size()),kind,odd,retries,initial,pid,false});
 for(U32 pid:{0u,0x3fffffffu,0x40000000u,0x80000000u,0xffffffffu})for(bool null_list:{false,true})out.push_back({unsigned(out.size()),0,17,7,0xfffffffeu,pid,null_list});
 return out;
}
static void initialize(const Plan &p,U64 base){
 s={};memset(s.input,0x5a,INPUT_BYTES);s.frame[5]=RESULT_SENTINEL;s.frame[0]=p.null_list?0:base+LIST_OFFSET;s.frame[1]=p.pid;
 s.control[0]=p.kind;s.control[1]=p.odd;s.control[2]=p.retries;s.control[7]=base;s.control[8]=p.initial;s.control[11]=p.pid;
 put32(s.input,LIST_OFFSET,p.initial);
 memset(s.input+LIST_OFFSET+UPPER_FIELD,0,2048);memset(s.input+UPPER0_OFFSET,0,2048);memset(s.input+UPPER1_OFFSET,0,2048);
 apply_topology(s.input,s.control,false);
}
static U64 original(){
 std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),pid_lookup_input,INPUT_BYTES);
 U32 seq;memcpy(&seq,pid_lookup_input+LIST_OFFSET,4);put32(pid_lookup_input,LIST_OFFSET,seq&~1u);
 U64 result=pid_lookup_native((void *)s.frame[0],(U32)s.frame[1]);
 put32(pid_lookup_input,LIST_OFFSET,seq);
 if(memcmp(before.data(),pid_lookup_input,INPUT_BYTES))std::abort();return result;
}
using Trace=std::vector<U64>;
static Trace model(const Plan &p){
 Trace t;if(p.null_list || p.pid>=0x40000000u)return t;
 auto add=[&](U64 off,U64 width,U64 v,bool ptr=false){t.insert(t.end(),{off,(width<<1)|(ptr?512ULL:0ULL),v});};
 for(unsigned a=0;a<=p.retries;a++){
  U32 seq=p.initial+2*a;for(unsigned poll=0;poll<=p.odd;poll++)add(LIST_OFFSET,4,poll<p.odd?seq|1:seq);
  bool last=a==p.retries,upper=true,lower=true,bit=false;
  switch(p.kind){case 0:break;case 1:bit=true;break;case 2:bit=true;upper=!last;break;case 3:bit=true;lower=!last;break;case 4:upper=last;bit=true;break;case 5:lower=last;bit=true;break;case 6:bit=!last;break;case 7:bit=last;break;default:upper=false;break;}
  unsigned up=last?UPPER1_OFFSET:UPPER0_OFFSET,lo=last?LOWER1_OFFSET:LOWER0_OFFSET;
  add(upper_slot(p.pid),8,upper?ADDRESS_BASE+up:0,true);
  if(upper){add(lower_slot(p.pid,up),8,lower?ADDRESS_BASE+lo:0,true);if(lower){U64 v=0xa55aa55aa55aa55aULL,mask=1ULL<<(p.pid&63);v=bit?v|mask:v&~mask;add(bit_word(p.pid,lo),8,v);}}
  add(LIST_OFFSET,4,U32(seq+(last?0:2)));
 }return t;
}
static U64 expected_result(const Plan &p){return !p.null_list && p.pid<0x40000000u && (p.kind==1 || p.kind==4 || p.kind==5 || p.kind==7);}
static void normalize(unsigned char *data,U32 pid){
 for(unsigned off:{upper_slot(pid),lower_slot(pid,UPPER0_OFFSET),lower_slot(pid,UPPER1_OFFSET)}){U64 v;memcpy(&v,data+off,8);put64(data,off,norm(v));}
}
struct Oracle {U64 result;Trace trace;std::array<unsigned char,INPUT_BYTES> final;std::array<U64,12> control;};
static int diagnostic(libbpf_print_level,const char *f,va_list a){return vfprintf(stderr,f,a);}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0;libbpf_set_print(diagnostic);
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,kind,odd,retries,initial_sequence,pid,null_list,result,expected,reads,initial_original,final_original,changed_result,errors");for(const auto &p:cases){initialize(p,(U64)pid_lookup_input);memcpy(pid_lookup_input,s.input,INPUT_BYTES);U64 first=original(),result=pid_lookup_traced((void *)s.frame[0],(U32)s.frame[1]),last=original(),expected=expected_result(p);auto trace=model(p);unsigned bad=result!=expected || result!=last || trace.size()!=s.control[10]*3 || trace.size()>TRACE_EVENTS*3 || s.control[9];if(!bad)bad=!std::equal(trace.begin(),trace.end(),(U64 *)s.trace);errors+=bad;
  std::array<unsigned char,INPUT_BYTES> final;memcpy(final.data(),pid_lookup_input,INPUT_BYTES);normalize(final.data(),p.pid);
  oracle<<p.id<<' '<<result<<' '<<s.control[10];for(U64 i=0;i<s.control[10]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];for(unsigned v:final)oracle<<' '<<v;for(unsigned i=0;i<12;i++)oracle<<' '<<(i==7?ADDRESS_BASE:s.control[i]);oracle<<'\n';
  std::cout<<p.id<<','<<p.kind<<','<<p.odd<<','<<p.retries<<','<<p.initial<<','<<p.pid<<','<<p.null_list<<','<<result<<','<<expected<<','<<s.control[10]<<','<<first<<','<<last<<','<<(first!=last)<<','<<bad<<'\n';}return errors?3:0;}
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;U64 n;Oracle o={};if(!(oracle>>id>>o.result>>n) || id!=p.id || n>TRACE_EVENTS)return 3;o.trace.resize(n*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;for(auto &v:o.final){unsigned byte;if(!(oracle>>byte) || byte>255)return 3;v=byte;}for(auto &v:o.control)if(!(oracle>>v))return 3;if(o.trace!=model(p))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 puts("variant,id,result,oracle,reads,calls,pending,phase1,phase2,trace_errors,input_errors,control_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");std::ofstream records("/output/records.bin",std::ios::binary);std::ofstream admission("/output/admission.csv");admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";std::ofstream odd("/output/permanent-odd.csv");odd<<"variant,entries,status,phase,reads,result_untouched,errors\n";
 for(unsigned q:{0u,1u,2u}){std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}if(!q)return 7;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}bpf_test_run_opts t={};t.sz=sizeof(t);if(bpf_prog_test_run_opts(fd,&t) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return t.retval;};
  for(const auto &p:cases){initialize(p,ADDRESS_BASE);const auto &n=expected[p.id];runErrors=0;unsigned status=0,calls=0,pending=0,traceErrors=0,pendingErrors=0;std::array<unsigned,2> phases={};while(!status && calls<8192){status=enter();calls++;U64 header[4]={q,p.id,calls,status};records.write((const char *)header,sizeof(header));records.write((const char *)s.frame,sizeof(s.frame));records.write((const char *)s.control,sizeof(s.control));U64 count=s.control[10];if(count>n.trace.size()/3 || count>TRACE_EVENTS)traceErrors++;else traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);if(!status){pending++;pendingErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)traceErrors++;else phases[s.frame[4]-1]++;}}
   U64 result=s.frame[5],reads=s.control[10];unsigned resultErrors=status!=1 || result!=n.result,inputErrors=memcmp(s.input,n.final.data(),INPUT_BYTES)!=0,controlErrors=memcmp(s.control,n.control.data(),12*sizeof(U64))!=0;traceErrors+=reads!=n.trace.size()/3;if(reads==n.trace.size()/3)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);unsigned accessErrors=s.control[9];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;errors+=traceErrors+inputErrors+controlErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<reads<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<traceErrors<<','<<inputErrors<<','<<controlErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingErrors<<'\n';}
  initialize(Plan{0,9,0,0,0,0,false},ADDRESS_BASE);runErrors=0;unsigned status=0;for(unsigned i=0;i<64;i++){status=enter();if(status)break;}unsigned bad=status!=0 || s.frame[4]!=2 || s.frame[5]!=RESULT_SENTINEL || s.control[9] || runErrors || s.control[10]!=65;errors+=bad;odd<<q<<",64,"<<status<<','<<s.frame[4]<<','<<s.control[10]<<','<<(s.frame[5]==RESULT_SENTINEL)<<','<<bad<<'\n';odd.flush();bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<executed<<','<<errors<<'\n';return errors?6:0;
}
