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
extern "C" void *event_lookup_native(void *,const char *,const char *);
extern "C" void *event_lookup_traced(void *,const char *,const char *);
static Store s;
static U64 normalize(U64 p){return p?p-(U64)s.input+ADDRESS_BASE:0;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer){U64 off=address-(U64)s.input,v=0;if((width!=1 && width!=4 && width!=8) || off>INPUT_BYTES-width){s.control[0]++;return 0;}memcpy(&v,s.input+off,width);U64 n=s.control[1]++;if(n<TRACE_EVENTS){s.trace[n][0]=off;s.trace[n][1]=(width<<1)|(pointer?512:0);s.trace[n][2]=pointer?normalize(v):v;}else s.control[0]++;return v;}
struct Plan {unsigned id,count,kind,prefix;};
static std::vector<Plan> plans(){std::vector<Plan> p;for(unsigned count:{0u,1u,2u,8u,32u})for(unsigned kind=0;kind<9;kind++)for(unsigned prefix:{0u,7u,31u})p.push_back({unsigned(p.size()),count,kind,prefix});for(unsigned kind:{0u,2u,4u,5u,6u,8u})for(unsigned prefix:{255u,1023u,4094u})p.push_back({unsigned(p.size()),2,kind,prefix});for(unsigned kind:{0u,2u,4u,5u,6u,7u})p.push_back({unsigned(p.size()),128,kind,0});return p;}
static U64 initialize(const Plan &p,U64 base){s={};s.frame[1]=base;s.frame[2]=base+STRING_BASE+2*STRING_BYTES;s.frame[3]=base+STRING_BASE;s.frame[5]=RESULT_SENTINEL;static const unsigned char pattern[]={'a','-','_',0x80,0xff,'x'};
 auto text=[&](unsigned index,unsigned char tail,bool empty){auto *dst=s.input+STRING_BASE+index*STRING_BYTES;if(empty){dst[0]=0;return;}for(unsigned i=0;i<p.prefix;i++)dst[i]=pattern[i%6];dst[p.prefix]=tail;dst[p.prefix+1]=0;};bool empty=p.kind==8 && p.prefix==0;text(0,'?',empty);text(1,'#',false);text(2,'!',empty);text(3,'$',false);text(4,'D',false);
 U64 head=base+TR_EVENTS_OFFSET;put64(&s,TR_EVENTS_OFFSET,p.count?base+NODE_BASE:head);put64(&s,TR_EVENTS_OFFSET+8,p.count?base+NODE_BASE+(p.count-1)*NODE_BYTES:head);U64 expected=0;
 for(unsigned i=0;i<p.count;i++){unsigned off=NODE_BASE+i*NODE_BYTES,call=off+CALL_OFFSET,point=off+POINT_OFFSET,cls=off+CLASS_OFFSET;put64(&s,off,i+1<p.count?base+off+NODE_BYTES:head);put64(&s,off+8,i?base+off-NODE_BYTES:head);put64(&s,off+FILE_CALL_OFFSET,base+call);
  bool target=(p.kind==1 && i==0)||(p.kind==2 && i+1==p.count)||(p.kind==3 && i==p.count/2)||(p.kind==4 && (i==0 || i+1==p.count))||((p.kind==5 || p.kind==6) && i+1==p.count)||(p.kind==8 && i==p.count/2);
  bool eventMatch=target || p.kind==5;bool systemMatch=target || p.kind!=5;bool nullName=false,nullClass=false,nullPoint=false;
  if((p.kind==6 && !target)||p.kind==7){if(i%3==0)nullName=true;else if(i%3==1)nullClass=true;else nullPoint=true;}
  U32 flags=(i%4==0?0:i%4==1?8:i%4==2?512:520)|0x40000000u; if(nullPoint)flags=(flags&~512u)|8;
  U64 name=nullName?0:base+STRING_BASE+(eventMatch?0:1)*STRING_BYTES;U64 nameField=(flags&512)?name:(flags&8)?(nullPoint?0:base+point):name;
  put32(&s,call+CALL_FLAGS_OFFSET,flags);put64(&s,call+CALL_CLASS_OFFSET,nullClass?0:base+cls);put64(&s,call+CALL_NAME_OFFSET,nameField);put64(&s,point,name);put64(&s,cls,base+STRING_BASE+(systemMatch?2:3)*STRING_BYTES);
  // Fields the name selector must ignore retain distinct valid pointers.
  put64(&s,point+8,base+STRING_BASE+4*STRING_BYTES);put64(&s,call+96,base+STRING_BASE+4*STRING_BYTES);
  if(!expected && !nullName && !nullClass && !nullPoint && eventMatch && systemMatch)expected=ADDRESS_BASE+off;
 }return expected;}
static int diagnostic(libbpf_print_level,const char *f,va_list a){return vfprintf(stderr,f,a);}
struct Oracle {U64 result,reads;std::vector<U64> trace;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;libbpf_set_print(diagnostic);auto planset=plans();unsigned errors=0,executed=0;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,nodes,kind,prefix,result,original,expected,reads,errors");for(const auto &p:planset){U64 expected=initialize(p,(U64)s.input);std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),s.input,INPUT_BYTES);U64 original=normalize((U64)event_lookup_native(s.input,(char *)s.input+STRING_BASE+2*STRING_BYTES,(char *)s.input+STRING_BASE));U64 result=normalize((U64)event_lookup_traced(s.input,(char *)s.input+STRING_BASE+2*STRING_BYTES,(char *)s.input+STRING_BASE));unsigned bad=result!=expected || original!=expected || memcmp(before.data(),s.input,INPUT_BYTES) || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';std::cout<<p.id<<','<<p.count<<','<<p.kind<<','<<p.prefix<<','<<result<<','<<original<<','<<expected<<','<<s.control[1]<<','<<bad<<'\n';}return errors?3:0;}
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:planset){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,reads,calls,pending,phase1,phase2,phase3,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}if(!q)return 7;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts t={};t.sz=sizeof(t);t.data_in=packet;t.data_size_in=sizeof(packet);t.repeat=1;if(bpf_prog_test_run_opts(fd,&t) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return t.retval;};
  for(const auto &p:planset){const auto &n=expected[p.id];U64 model=initialize(p,ADDRESS_BASE);std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),s.input,INPUT_BYTES);runErrors=0;unsigned status=0,calls=0,pending=0,traceErrors=0,pendingErrors=0;std::array<unsigned,3> phases={};while(!status && calls<65536){status=enter();calls++;U64 count=s.control[1];if(count>n.reads || count>TRACE_EVENTS)traceErrors++;else traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);if(!status){pending++;pendingErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>3)traceErrors++;else phases[s.frame[4]-1]++;}}
   U64 result=s.frame[5],reads=s.control[1];unsigned resultErrors=status!=1 || result!=n.result || result!=model,inputErrors=memcmp(before.data(),s.input,INPUT_BYTES)!=0;traceErrors+=reads!=n.reads;if(reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);unsigned accessErrors=s.control[0];static Store complete,invalid;complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;s.frame[4]=99;invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<reads<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<phases[2]<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingErrors<<'\n';}
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<executed<<','<<errors<<'\n';return errors?6:0;
}
