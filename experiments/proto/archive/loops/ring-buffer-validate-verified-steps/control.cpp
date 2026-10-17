// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include <algorithm>
#include <iostream>
#include <array>
#include <string>
#include <functional>
#include <cstdint>
#include "fixture.h"
extern "C" int rb_validate_native(void *);
extern "C" int rb_validate_traced(void *);
static Store *observed;
static U64 normalize(U64 value,unsigned kind,U64 base) {
 if(kind)return value?value-base+ADDRESS_BASE:0;
 return value;
}
static void observation(U64 address,U64 width,U64 value,U64 supplied,bool write) {
 U64 offset=address-(U64)observed->input;unsigned kind=supplied;U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(write?256:0)|(U64(kind)<<9);observed->trace[n][2]=normalize(value,kind,(U64)observed->input);}else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 off=address-(U64)observed->input,value=0;
 if(off>sizeof(observed->input)-8 || (off&3) || (width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);observation(address,width,value,pointer,false);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer) {
 U64 off=address-(U64)observed->input;
 if(off>sizeof(observed->input)-8 || (off&3) || (width!=4 && width!=8)){observed->control[0]++;return;}
 memcpy((void *)address,&value,width);observation(address,width,value,pointer,true);
}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}
static U64 get(const Store &s,unsigned off,unsigned width=8){U64 value=0;memcpy(&value,(const char *)s.input+off,width);return value;}
struct Plan {unsigned id,count,pattern,tail_mode,seed;};
static std::vector<Plan> plans(){std::vector<Plan> out;
 for(unsigned count:{0u,1u,2u,7u,17u,63u})for(unsigned pattern=0;pattern<16;pattern++)for(unsigned mode=0;mode<4;mode++)for(unsigned seed=0;seed<6;seed++)out.push_back({unsigned(out.size()),count,pattern,mode,seed});
 return out;
}
static U64 initial_time(unsigned seed){U64 values[]={0,10,(1ULL<<59)-1,(1ULL<<59)|11,(15ULL<<59)|11,~0ULL};return values[seed];}
static void initialize(Store &s,const Plan &p,U64 base){
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[0]=base+PAGE_OFFSET;s.frame[5]=RESULT_SENTINEL;put(s,PAGE_OFFSET,initial_time(p.seed));unsigned cursor=0;
 for(unsigned i=0;i<p.count;i++){
  unsigned type=1,delta=(i+1)*3,payload=4,bytes=8;U64 absolute=0;bool last=i+1==p.count;
  switch(p.pattern){
   case 0:break;
   case 1:type=28;delta=0x7ffffff;bytes=116;break;
   case 2:type=0;payload=4+4*(i%7);bytes=payload+4;break;
   case 3:type=29;delta=1;payload=4+4*(i%7);bytes=payload+4;break;
   case 4:type=29;delta=2+i%3;payload=4+4*(i%7);bytes=payload+4;break;
   case 5:type=30;absolute=((U64)(i+1)<<27)+0x7fffff0;break;
   case 6:type=31;absolute=17+(i+1)*123;break;
   case 7:
    if(i%5==0)type=1;
    else if(i%5==1){type=0;payload=12;bytes=16;}
    else if(i%5==2){type=29;delta=1;payload=4;}
    else if(i%5==3){type=30;absolute=((U64)(i+1)<<27)+9;}
    else{type=31;absolute=(i+1)*1024;}
    break;
   case 8:if(last){type=29;delta=0;}break;
   case 9:if(last){type=0;payload=DATA_BYTES;}break;
   case 10:if(last){type=0;payload=0xfffffffc;}break;
   case 11:if(last){type=0;payload=0x7fffffff;}break;
   case 12:if(last){type=29;delta=1;payload=0xfffffffc;}break;
   case 13:if(last){type=29;delta=1;payload=DATA_BYTES;}break;
   case 14:if(last){type=31;absolute=0;}break;
   case 15:type=31;absolute=(initial_time(p.seed)+127*i)&((1ULL<<59)-1);break;
  }
  if(type>=30){delta=absolute&0x7ffffff;payload=absolute>>27;}
  if(cursor+bytes>DATA_BYTES)std::abort();unsigned off=DATA_OFFSET+cursor;put(s,off,type|(delta<<5),4);put(s,off+4,payload,4);cursor+=bytes;
 }
 U32 tail=p.tail_mode==1?(cursor?cursor-1:0):p.tail_mode==2?(cursor>=4?cursor-4:0):p.tail_mode==3?(cursor|0x80000000):cursor;
 put(s,COMMIT_OFFSET,tail|(p.seed&1?0xffff000000000000ULL:0));
}
static std::vector<U32> normalized(const Store &s,const Plan &,U64){return {s.input,s.input+INPUT_WORDS};}
struct Model {U64 result,backedges,records;unsigned stop;std::vector<U64> trace;};
static Model model(const Store &s,const Plan &,U64){
 Model m={0,0,0,0,{}};auto read=[&](unsigned off,unsigned width){U64 value=get(s,off,width);m.trace.insert(m.trace.end(),{off,U64(width)<<1,value});return value;};
 int32_t tail=read(COMMIT_OFFSET,8);if(tail<=0)return m;U64 ts=read(PAGE_OFFSET,8);int32_t cursor=0,events=0;
 while(cursor<tail){
  unsigned off=DATA_OFFSET+cursor;U32 header=read(off,4),type=header&31;U32 length;
  if(type==29){if(header==29)length=0xffffffff;else length=U32(read(off+4,4))+4;}
  else if(type>=30)length=8;
  else if(!type)length=U32(read(off+4,4))+4;
  else length=4*type+4;
  int32_t len=length;if(len<=0 || len>tail-cursor){m.result=0xffffffff;m.stop=len<=0?1:2;break;}
  header=read(off,4);type=header&31;U64 delta=header>>5;m.records++;
  if(type==30)ts+=U64(U32(read(off+4,4)))<<27,ts+=delta;
  else if(type==31){U64 absolute=(U64(U32(read(off+4,4)))<<27)|delta;
   if(ts&0xf800000000000000ULL){absolute|=ts&0xf800000000000000ULL;if(absolute<ts)absolute+=1ULL<<59;}
   if(absolute<ts){m.result=0xffffffff;m.stop=3;break;}ts=absolute;
  }else if(type!=29 || delta!=1){events++;ts+=delta;}
  cursor+=len;if(cursor<tail)m.backedges++;else m.result=U32(events);
 }
 return m;
}
static unsigned audit(const Store &s,const Store &before,const Plan &){return memcmp(s.input,before.input,sizeof(s.input))!=0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,records,pattern,tail_mode,seed,commit,initial_time,result,expected,events,backedges,accepted_records,stop,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p,(U64)s.input);U64 result=U32(rb_validate_native((void *)s.frame[0]));unsigned modelErrors=audit(s,initial,p);auto final=normalized(s,p,(U64)s.input);
   s=initial;observed=&s;U64 traced=U32(rb_validate_traced((void *)s.frame[0]));modelErrors+=audit(s,initial,p);
   unsigned mismatch=final!=normalized(s,p,(U64)s.input);unsigned traceErrors=expected.trace.size()!=s.control[1]*3 || s.control[1]>TRACE_EVENTS;
   if(!traceErrors)traceErrors+=!std::equal(expected.trace.begin(),expected.trace.end(),(U64 *)s.trace);
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.count<<','<<p.pattern<<','<<p.tail_mode<<','<<p.seed<<','<<get(s,COMMIT_OFFSET)<<','<<initial_time(p.seed)<<','<<result<<','<<expected.result<<','<<s.control[1]<<','<<expected.backedges<<','<<expected.records<<','<<expected.stop<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1,phase2,phase3,phase4,phase5,phase6,phase7,phase8");std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=6;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;auto semantic=model(s,p,ADDRESS_BASE);if(semantic.result!=n.result || semantic.trace!=n.trace)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,8> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=audit(s,initial,p),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
