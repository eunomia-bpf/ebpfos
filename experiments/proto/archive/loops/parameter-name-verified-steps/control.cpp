// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <array>
#include <vector>
#include <fstream>
#include <iostream>
#include <cstring>
#include <algorithm>
#include <cstdarg>
#include "fixture.h"
extern "C" bool parameter_name_native(const char *,const char *);
extern "C" bool parameter_name_traced(const char *,const char *);
static Store s;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer){U64 off=address-(U64)s.input,value=0;if(width!=1 || pointer || off>=INPUT_BYTES){s.control[0]++;return 0;}value=s.input[off];U64 n=s.control[1]++;if(n<TRACE_EVENTS){s.trace[n][0]=off;s.trace[n][1]=2;s.trace[n][2]=value;}else s.control[0]++;return value;}
struct Plan {unsigned id,length,kind;};
static std::vector<Plan> plans(){std::vector<Plan> p;for(unsigned length:{0u,1u,2u,7u,31u,64u,257u,1023u,4095u})for(unsigned kind=0;kind<10;kind++)p.push_back({unsigned(p.size()),length,kind});return p;}
static void initialize(const Plan &p,U64 base){s={};s.frame[1]=base;s.frame[2]=base+STRING_BYTES;s.frame[5]=RESULT_SENTINEL;auto *a=s.input,*b=a+STRING_BYTES;static const unsigned char pattern[]={'a','-','_',0x80,0xff,'Z'};memset(s.input,0x5b,INPUT_BYTES);for(unsigned i=0;i<p.length;i++)a[i]=pattern[i%6];a[p.length]=0;memcpy(b,a,p.length+1);
 if(p.kind==1)for(unsigned i=0;i<p.length;i++){if(b[i]=='-')b[i]='_';}
 if(p.kind==2)for(unsigned i=0;i<p.length;i++){if(b[i]=='_')b[i]='-';}
 if(p.kind==3)b[0]='X';
 if(p.kind==4)b[p.length/2]='Y';
 if(p.kind==5)b[p.length?p.length-1:0]='Q';
 if(p.kind==6)b[p.length/2]=0;
 if(p.kind==7){b[p.length]='!';b[p.length+1]=0;}
 if(p.kind==8)a[p.length/2]=0;
 if(p.kind==9)b[p.length/2]^=0x40;
}
using Trace=std::vector<U64>;
static bool model(Trace &trace,unsigned &length,unsigned &matched){length=0;matched=0;auto add=[&](unsigned off){trace.insert(trace.end(),{off,2,s.input[off]});};while(s.input[length]){add(length);length++;}add(length);auto normal=[](unsigned char c){return c=='-'?'_':c;};for(unsigned i=0;i<=length;i++){add(i);add(STRING_BYTES+i);if(normal(s.input[i])!=normal(s.input[STRING_BYTES+i]))return false;matched++;}return true;}
static int diagnostic(libbpf_print_level,const char *f,va_list a){return vfprintf(stderr,f,a);}
struct Oracle {U64 result,reads;Trace trace;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;libbpf_set_print(diagnostic);auto cases=plans();unsigned errors=0,executed=0;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,length,kind,actual_length,matched_bytes,result,original,expected,reads,errors");for(const auto &p:cases){initialize(p,(U64)s.input);Trace trace;unsigned length,matched;bool expected=model(trace,length,matched);std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),s.input,INPUT_BYTES);bool original=parameter_name_native((char *)s.input,(char *)s.input+STRING_BYTES),result=parameter_name_traced((char *)s.input,(char *)s.input+STRING_BYTES);unsigned bad=result!=expected || original!=expected || memcmp(before.data(),s.input,INPUT_BYTES) || s.control[0] || s.control[1]*3!=trace.size() || s.control[1]>TRACE_EVENTS;if(!bad)bad=!std::equal(trace.begin(),trace.end(),(U64 *)s.trace);errors+=bad;oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';std::cout<<p.id<<','<<p.length<<','<<p.kind<<','<<length<<','<<matched<<','<<result<<','<<original<<','<<expected<<','<<s.control[1]<<','<<bad<<'\n';}return errors?3:0;}
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;initialize(p,ADDRESS_BASE);Trace trace;unsigned length,matched;bool modelResult=model(trace,length,matched);if(trace!=o.trace || modelResult!=o.result)return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,reads,calls,pending,phase1,phase2,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}if(!q)return 7;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts t={};t.sz=sizeof(t);t.data_in=packet;t.data_size_in=sizeof(packet);t.repeat=1;if(bpf_prog_test_run_opts(fd,&t) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return t.retval;};
  for(const auto &p:cases){const auto &n=expected[p.id];initialize(p,ADDRESS_BASE);std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),s.input,INPUT_BYTES);runErrors=0;unsigned status=0,calls=0,pending=0,traceErrors=0,pendingErrors=0;std::array<unsigned,2> phases={};while(!status && calls<32768){status=enter();calls++;U64 count=s.control[1];if(count>n.reads || count>TRACE_EVENTS)traceErrors++;else traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);if(!status){pending++;pendingErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)traceErrors++;else phases[s.frame[4]-1]++;}}
   U64 result=s.frame[5],reads=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,inputErrors=memcmp(before.data(),s.input,INPUT_BYTES)!=0;traceErrors+=reads!=n.reads;if(reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);unsigned accessErrors=s.control[0];static Store complete,invalid;complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;s.frame[4]=99;invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<reads<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingErrors<<'\n';}
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<executed<<','<<errors<<'\n';return errors?6:0;
}
