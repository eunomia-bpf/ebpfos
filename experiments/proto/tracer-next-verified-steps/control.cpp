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
extern "C" void *tracer_next_native(void *,void *,void *);
extern "C" void *tracer_next_traced(void *,void *,void *);
static Store *observed;
static U64 normalize(U64 value,unsigned kind,U64 base) {
 if(kind){return value?value-base+ADDRESS_BASE:0;}
 return value;
}
static void observation(U64 address,U64 width,U64 value,U64 supplied,bool write) {
 U64 offset=address-(U64)observed->input;unsigned kind=supplied;U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(write?256:0)|(U64(kind)<<9);observed->trace[n][2]=normalize(value,kind,(U64)observed->input);}else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 off=address-(U64)observed->input,value=0;
 if(off>sizeof(observed->input)-8 || (width!=1 && (off&3)) || (width!=1 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);observation(address,width,value,pointer,false);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer) {
 U64 off=address-(U64)observed->input;
 if(off>sizeof(observed->input)-8 || (off&3) || (width!=4 && width!=8)){observed->control[0]++;return;}
 memcpy((void *)address,&value,width);observation(address,width,value,pointer,true);
}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}
static U64 get(const Store &s,unsigned off,unsigned width=8){U64 value=0;memcpy(&value,(const char *)s.input+off,width);return value;}
struct Plan {unsigned id,count,pattern,order;int start;U32 flags;U64 position;};
static std::vector<Plan> plans(){std::vector<Plan> out;
 for(unsigned count:{0u,1u,2u,7u,31u,63u})for(unsigned pattern=0;pattern<5;pattern++)for(unsigned order=0;order<2;order++)for(int start=-1;start<int(count);start++)for(U32 flags:{0u,1u,2u,0x80000001u})for(U64 pos:{0ULL,0x7ffffffffffffffeULL})out.push_back({unsigned(out.size()),count,pattern,order,start,flags,pos});
 return out;
}
static unsigned entity(unsigned i){return ENTITY_OFFSET+ENTITY_BYTES*i;}
static U64 pointer(U64 base,int i){return i<0?0:base+entity(i);}
static bool allowed(const Plan &p,unsigned i){return p.pattern==1 || (p.pattern==2 && i+1==p.count) || (p.pattern==3 && !i) || (p.pattern==4 && !(i&1));}
static std::vector<unsigned> order(const Plan &p){std::vector<unsigned> v;for(unsigned i=0;i<p.count;i++)v.push_back(p.order?p.count-1-i:i);return v;}
static void initialize(Store &s,const Plan &p,U64 base){
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[0]=base;s.frame[1]=pointer(base,p.start);s.frame[2]=base+POSITION_OFFSET;s.frame[5]=RESULT_SENTINEL;
 put(s,PRIVATE_OFFSET,base+ARRAY_OFFSET);put(s,POSITION_OFFSET,p.position);put(s,FLAGS_OFFSET,p.flags,4);
 auto sequence=order(p);
 for(unsigned j=0;j<sequence.size();j++){unsigned i=sequence[j],off=entity(i);put(s,off+NEXT_OFFSET,j+1<sequence.size()?pointer(base,sequence[j+1]):0);put(s,off+ALLOW_OFFSET,allowed(p,i),1);}
}
static std::vector<U32> normalized(const Store &s,const Plan &p,U64 base){Store copy=s;put(copy,PRIVATE_OFFSET,normalize(get(copy,PRIVATE_OFFSET),1,base));
 for(unsigned i=0;i<p.count;i++){unsigned off=entity(i)+NEXT_OFFSET;put(copy,off,normalize(get(copy,off),1,base));}
 return {copy.input,copy.input+INPUT_WORDS};
}
struct Model {U64 result,backedges;std::vector<U64> trace;};
static Model model(const Store &s,const Plan &p,U64 base){
 Model m={0,0,{}};auto add=[&](unsigned off,unsigned width,U64 value,bool ptr,bool write=false){m.trace.insert(m.trace.end(),{off,(U64(width)<<1)|(write?256:0)|(ptr?512:0),ptr?normalize(value,1,base):value});};
 add(PRIVATE_OFFSET,8,get(s,PRIVATE_OFFSET),true);add(POSITION_OFFSET,8,p.position,false);add(POSITION_OFFSET,8,p.position+1,false,true);
 if(p.start<0)return m;unsigned off=entity(p.start)+NEXT_OFFSET;U64 next=get(s,off);add(off,8,next,true);if(!next)return m;
 add(FLAGS_OFFSET,4,p.flags,false);if(p.flags&1){m.result=ADDRESS_BASE+next-base;return m;}
 while(next){off=next-base;U64 permitted=get(s,off+ALLOW_OFFSET,1);add(off+ALLOW_OFFSET,1,permitted,false);
  if(permitted){m.result=ADDRESS_BASE+off;break;}next=get(s,off+NEXT_OFFSET);add(off+NEXT_OFFSET,8,next,true);if(next)m.backedges++;
 }
 return m;
}
static unsigned audit(const Store &s,const Store &before,const Plan &p){Store expected=before;put(expected,POSITION_OFFSET,p.position+1);return memcmp(s.input,expected.input,sizeof(s.input))!=0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,nodes,pattern,order,start,flags,position,result,expected,events,backedges,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p,(U64)s.input);U64 result=normalize((U64)tracer_next_native((void *)s.frame[0],(void *)s.frame[1],(void *)s.frame[2]),1,(U64)s.input);unsigned modelErrors=audit(s,initial,p);auto final=normalized(s,p,(U64)s.input);
   s=initial;observed=&s;U64 traced=normalize((U64)tracer_next_traced((void *)s.frame[0],(void *)s.frame[1],(void *)s.frame[2]),1,(U64)s.input);modelErrors+=audit(s,initial,p);
   unsigned mismatch=final!=normalized(s,p,(U64)s.input);unsigned traceErrors=expected.trace.size()!=s.control[1]*3 || s.control[1]>TRACE_EVENTS;
   if(!traceErrors)traceErrors+=!std::equal(expected.trace.begin(),expected.trace.end(),(U64 *)s.trace);
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.count<<','<<p.pattern<<','<<p.order<<','<<p.start<<','<<p.flags<<','<<p.position<<','<<result<<','<<expected.result<<','<<s.control[1]<<','<<expected.backedges<<','<<modelErrors+ mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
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
