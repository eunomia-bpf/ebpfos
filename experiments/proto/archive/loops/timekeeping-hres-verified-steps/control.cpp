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
extern "C" int hres_native();
extern "C" int hres_traced();
extern "C" { alignas(64) unsigned char hres_input[INPUT_BYTES]; }
static Store s;
static U64 norm(U64 v){return v?v-(U64)hres_input+ADDRESS_BASE:0;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 off=address-(U64)hres_input,value=0;
 if((width!=4 && width!=8) || off>INPUT_BYTES-width){s.control[9]++;return 0;}
 writer_before(hres_input,s.control,off,width);memcpy(&value,hres_input+off,width);
 U64 n=s.control[10]++;if(n<TRACE_EVENTS){s.trace[n][0]=off;s.trace[n][1]=(width<<1)|(pointer?512:0);s.trace[n][2]=pointer?norm(value):value;}else s.control[9]++;
 return value;
}
struct Plan {unsigned id,kind,odd,retries;U64 flags0,flags1;U32 initial;};
static std::vector<Plan> plans(){std::vector<Plan> out;for(unsigned kind=0;kind<5;kind++)for(unsigned odd:{0u,1u,17u,65u})for(unsigned retries:{0u,1u,7u})for(U32 initial:{0u,0xfffffffeu}){U64 f0=(kind==0 || kind==3)?0xffffffffffffffffULL:0xffffffffffffffdfULL,f1=(kind==2 || kind==3)?0x8000000000000020ULL:0x8000000000000000ULL;out.push_back({unsigned(out.size()),kind,odd,retries,f0,f1,initial});}return out;}
static void initialize(const Plan &p,U64 base){s={};s.frame[5]=RESULT_SENTINEL;s.control[0]=p.kind;s.control[1]=p.odd;s.control[2]=p.retries;s.control[7]=base;s.control[8]=p.initial;put32(s.input,TK_OFFSET,p.initial);put64(s.input,TK_OFFSET+TK_POINTER_OFFSET,base+CLOCK0_OFFSET);put64(s.input,CLOCK0_OFFSET+CLOCK_FLAGS_OFFSET,p.flags0);put64(s.input,CLOCK1_OFFSET+CLOCK_FLAGS_OFFSET,p.flags1);}
static U64 original(){std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),hres_input,INPUT_BYTES);U32 seq;memcpy(&seq,hres_input+TK_OFFSET,4);put32(hres_input,TK_OFFSET,seq&~1u);U64 pointer,flags;memcpy(&pointer,hres_input+TK_OFFSET+TK_POINTER_OFFSET,8);memcpy(&flags,(void *)(pointer+CLOCK_FLAGS_OFFSET),8);int result=hres_native();put32(hres_input,TK_OFFSET,seq);if(result!=int(flags&32) || memcmp(before.data(),hres_input,INPUT_BYTES))std::abort();return result;}
using Trace=std::vector<U64>;
static Trace model(const Plan &p){Trace t;auto add=[&](U64 off,U64 width,U64 v,bool ptr=false){t.insert(t.end(),{off,(width<<1)|(ptr?512ULL:0ULL),v});};for(unsigned a=0;a<=p.retries;a++){U32 seq=p.initial+2*a;for(unsigned poll=0;poll<=p.odd;poll++)add(TK_OFFSET,4,poll<p.odd?seq|1:seq);bool last=a==p.retries,switchClock=p.kind>=2 && last;add(TK_OFFSET+TK_POINTER_OFFSET,8,ADDRESS_BASE+(switchClock?CLOCK1_OFFSET:CLOCK0_OFFSET),true);add((switchClock?CLOCK1_OFFSET:CLOCK0_OFFSET)+CLOCK_FLAGS_OFFSET,8,switchClock?p.flags1:p.flags0);add(TK_OFFSET,4,U32(seq+(last?0:2)));}return t;}
struct Oracle {U64 result;Trace trace;std::array<unsigned char,INPUT_BYTES> final;std::array<U64,11> control;};
static int diagnostic(libbpf_print_level,const char *f,va_list a){return vfprintf(stderr,f,a);}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0;libbpf_set_print(diagnostic);
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,kind,odd,retries,initial_sequence,result,expected,reads,initial_original,final_original,changed_result,errors");for(const auto &p:cases){initialize(p,(U64)hres_input);memcpy(hres_input,s.input,INPUT_BYTES);U64 first=original(),result=hres_traced(),last=original(),expected=(p.kind>=2?p.flags1:p.flags0)&32;auto trace=model(p);unsigned bad=result!=expected || result!=last || trace.size()!=s.control[10]*3 || trace.size()>TRACE_EVENTS*3 || s.control[9];if(!bad)bad=!std::equal(trace.begin(),trace.end(),(U64 *)s.trace);errors+=bad;
  std::array<unsigned char,INPUT_BYTES> final;memcpy(final.data(),hres_input,INPUT_BYTES);U64 ptr;memcpy(&ptr,final.data()+TK_OFFSET+TK_POINTER_OFFSET,8);put64(final.data(),TK_OFFSET+TK_POINTER_OFFSET,norm(ptr));
  oracle<<p.id<<' '<<result<<' '<<s.control[10];for(U64 i=0;i<s.control[10]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];for(unsigned v:final)oracle<<' '<<v;for(unsigned i=0;i<11;i++)oracle<<' '<<(i==7?ADDRESS_BASE:s.control[i]);oracle<<'\n';
  std::cout<<p.id<<','<<p.kind<<','<<p.odd<<','<<p.retries<<','<<p.initial<<','<<result<<','<<expected<<','<<s.control[10]<<','<<first<<','<<last<<','<<(first!=last)<<','<<bad<<'\n';}return errors?3:0;}
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;U64 n;Oracle o={};if(!(oracle>>id>>o.result>>n) || id!=p.id || n>TRACE_EVENTS)return 3;o.trace.resize(n*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;for(auto &v:o.final){unsigned byte;if(!(oracle>>byte) || byte>255)return 3;v=byte;}for(auto &v:o.control)if(!(oracle>>v))return 3;if(o.trace!=model(p))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,reads,calls,pending,phase1,phase2,trace_errors,input_errors,control_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";std::ofstream odd("/output/permanent-odd.csv");odd<<"quantum,entries,status,phase,reads,result_untouched,errors\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}if(!q)return 7;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts t={};t.sz=sizeof(t);t.data_in=packet;t.data_size_in=sizeof(packet);t.repeat=1;if(bpf_prog_test_run_opts(fd,&t) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return t.retval;};
  for(const auto &p:cases){initialize(p,ADDRESS_BASE);const auto &n=expected[p.id];runErrors=0;unsigned status=0,calls=0,pending=0,traceErrors=0,pendingErrors=0;std::array<unsigned,2> phases={};while(!status && calls<8192){status=enter();calls++;U64 count=s.control[10];if(count>n.trace.size()/3 || count>TRACE_EVENTS)traceErrors++;else traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);if(!status){pending++;pendingErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)traceErrors++;else phases[s.frame[4]-1]++;}}
   U64 result=s.frame[5],reads=s.control[10];unsigned resultErrors=status!=1 || result!=n.result,inputErrors=memcmp(s.input,n.final.data(),INPUT_BYTES)!=0,controlErrors=memcmp(s.control,n.control.data(),11*sizeof(U64))!=0;traceErrors+=reads!=n.trace.size()/3;if(reads==n.trace.size()/3)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);unsigned accessErrors=s.control[9];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;errors+=traceErrors+inputErrors+controlErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<reads<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<traceErrors<<','<<inputErrors<<','<<controlErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingErrors<<'\n';}
  initialize(Plan{0,5,0,0,32,0,0},ADDRESS_BASE);runErrors=0;unsigned status=0;for(unsigned i=0;i<64;i++){status=enter();if(status)break;}unsigned bad=status!=0 || s.frame[4]!=2 || s.frame[5]!=RESULT_SENTINEL || s.control[9] || runErrors || s.control[10]!=64*q+1;errors+=bad;odd<<q<<",64,"<<status<<','<<s.frame[4]<<','<<s.control[10]<<','<<(s.frame[5]==RESULT_SENTINEL)<<','<<bad<<'\n';odd.flush();bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<executed<<','<<errors<<'\n';return errors?6:0;
}
