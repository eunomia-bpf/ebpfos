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
extern "C" void *aux_lookup_native(void *,void *);
extern "C" void *aux_lookup_traced(void *,void *);
extern "C" {Store native_store={};}
static Store *observed;
extern "C" void native_edge(U64 phase){U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=phase;observed->trace[n][1]=0;observed->trace[n][2]=0;}else observed->control[0]++;}
static U64 normalize(U64 value,unsigned kind,U64 base) {
 if(kind){return value?value-base+ADDRESS_BASE:0;}
 return value;
}
static void observation(U64 address,U64 width,U64 value,U64 supplied,bool write,U64 volatility=0) {
 U64 offset=address-(U64)observed->input;unsigned kind=supplied;U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=volatility|(width<<1)|(write?256:0)|(U64(kind)<<9);observed->trace[n][2]=normalize(value,kind,(U64)observed->input);}else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer,U64 volatility) {
 U64 off=address-(U64)observed->input,value=0;
 if(off>sizeof(observed->input)-8 || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);observation(address,width,value,pointer,false,volatility);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer) {
 U64 off=address-(U64)observed->input;
 if(off>sizeof(observed->input)-8 || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return;}
 memcpy((void *)address,&value,width);observation(address,width,value,pointer,true);
}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}
static U64 get(const Store &s,unsigned off,unsigned width=8){U64 v=0;memcpy(&v,(const char *)s.input+off,width);return v;}
struct Plan {unsigned id,records,length,kind,path;};
static std::vector<Plan> plans(){std::vector<Plan> out;for(unsigned len:{0u,1u,2u,7u,31u,39u,40u,127u})for(unsigned n:{0u,1u,5u,15u,31u})for(unsigned kind=0;kind<8;kind++)for(unsigned path=0;path<2;path++)out.push_back({unsigned(out.size()),n,len,kind,path});for(unsigned kind=0;kind<8;kind++)for(unsigned path=0;path<2;path++)out.push_back({unsigned(out.size()),31,1023,kind,path});return out;}
static void initialize(Store &s,const Plan &p,U64 base){s={};memset(s.input,0xa5,sizeof(s.input));std::string prefix;for(unsigned i=0;i<p.length;i++)prefix.push_back(i%7==4?char(0x80):char('a'+i%23));if(p.length>2 && p.kind!=6){prefix[1]='.';prefix[p.length/2]='.';}
 std::string name=prefix+(p.kind==6?"":p.kind==7?".5.9":".7");memcpy((char *)s.input+NAME_OFFSET,name.c_str(),name.size()+1);memcpy((char *)s.input+OTHER_NAME_OFFSET,"ignored.alternate.9",20);
 put(s,DEVICE_OFFSET,p.path?base+OTHER_NAME_OFFSET:base+NAME_OFFSET);put(s,DEVICE_OFFSET+INIT_NAME_FIELD,p.path?base+NAME_OFFSET:0);s.frame[0]=base+TABLE_OFFSET;s.frame[1]=base+DEVICE_OFFSET;s.frame[5]=RESULT_SENTINEL;
 size_t dot=name.rfind('.');std::string wanted=dot==std::string::npos?name:name.substr(0,dot);
 for(unsigned i=0;i<p.records;i++){std::string id=wanted.substr(0,ID_NAME_BYTES-1);if(id.empty())id="x";if(i%3==0 && id.size()<ID_NAME_BYTES-1)id+='!';else id[id.size()-1]^=0x20;
 bool selected=(p.kind==1 && i==0)||(p.kind==2 && i==p.records/2)||(p.kind==3 && i+1==p.records)||(p.kind==4 && (i==1 || i+1==p.records))||((p.kind==5 || p.kind==7) && i+1==p.records);
 if(selected && !wanted.empty() && wanted.size()<ID_NAME_BYTES)id=wanted;memset((char *)s.input+TABLE_OFFSET+i*ID_BYTES,0,ID_NAME_BYTES);memcpy((char *)s.input+TABLE_OFFSET+i*ID_BYTES,id.c_str(),id.size()+1);put(s,TABLE_OFFSET+i*ID_BYTES+ID_NAME_BYTES,0xbeef0000ULL+i);}
 put(s,TABLE_OFFSET+p.records*ID_BYTES,0,1);if(p.kind==5)put(s,TABLE_OFFSET+(p.records/2)*ID_BYTES,0,1);
}
static std::vector<U32> normalized(const Store &s,U64 base){Store copy=s;for(unsigned off:{DEVICE_OFFSET,DEVICE_OFFSET+INIT_NAME_FIELD})put(copy,off,normalize(get(copy,off),1,base));return {copy.input,copy.input+INPUT_WORDS};}
struct Model {U64 result;unsigned prefix,visited,comparisons;};
static Model model(const Store &s,U64 base){U64 name=get(s,DEVICE_OFFSET+INIT_NAME_FIELD);if(!name)name=get(s,DEVICE_OFFSET);auto *input=(const char *)s.input;std::string value=input+(name-base);size_t dot=value.rfind('.');if(dot==std::string::npos)return {0,0,0,0};std::string prefix=value.substr(0,dot);Model m={0,unsigned(prefix.size()),0,0};for(unsigned i=0;i<32;i++){std::string id=input+TABLE_OFFSET+i*ID_BYTES;if(id.empty())return m;m.visited++;if(id.size()==prefix.size()){m.comparisons++;if(id==prefix){m.result=ADDRESS_BASE+TABLE_OFFSET+i*ID_BYTES;return m;}}}return {~0ULL,0,0,0};}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);Store &s=native_store;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,records,length,kind,path,prefix,visited,comparisons,result,expected,events,backedges,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,(U64)s.input);U64 result=normalize((U64)aux_lookup_native((void *)s.frame[0],(void *)s.frame[1]),1,(U64)s.input);unsigned modelErrors=memcmp(s.input,initial.input,sizeof(s.input))!=0;auto final=normalized(s,(U64)s.input);
   s=initial;observed=&s;U64 traced=normalize((U64)aux_lookup_traced((void *)s.frame[0],(void *)s.frame[1]),1,(U64)s.input);modelErrors+=memcmp(s.input,initial.input,sizeof(s.input))!=0;
   auto clone=normalized(s,(U64)s.input);unsigned mismatch=final!=clone;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.records<<','<<p.length<<','<<p.kind<<','<<p.path<<','<<expected.prefix<<','<<expected.visited<<','<<expected.comparisons<<','<<result<<','<<expected.result<<','<<s.control[1]<<','<<edges<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::cout<<"quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors";for(unsigned i=1;i<=64;i++)std::cout<<",phase"<<i;std::cout<<'\n';std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;auto semantic=model(s,ADDRESS_BASE);if(semantic.result!=n.result)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,64> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>64)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=memcmp(s.input,initial.input,sizeof(s.input))!=0,accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
