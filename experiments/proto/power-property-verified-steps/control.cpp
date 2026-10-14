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
extern "C" bool power_property_native(void *,int);
extern "C" bool power_property_traced(void *,int);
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
struct Plan {unsigned id,main_count,extensions,array_mode,hit,battery_profile;int query;unsigned reversed;};
static std::vector<Plan> plans(){std::vector<Plan> out;for(unsigned count:{0u,1u,3u,8u,31u,127u})for(unsigned n:{0u,1u,2u,5u,13u})for(unsigned mode:{0u,2u,3u})for(unsigned hit=0;hit<8;hit++){unsigned id=out.size();out.push_back({id,count,n,mode,hit,0,0,id%2});}
 for(int q:{7,42,23,12,11,68,69,31,33,59,60,56,57,55,54,0,1,-1,INT32_MIN,INT32_MAX,1234})for(unsigned profile=0;profile<6;profile++)for(unsigned hit:{0u,1u,6u}){unsigned id=out.size();out.push_back({id,8,5,2,hit,profile,q,id%2});}
 for(unsigned hit:{0u,6u})for(unsigned reversed=0;reversed<2;reversed++)out.push_back({unsigned(out.size()),255,13,3,hit,0,0,reversed});return out;
}
static unsigned length(const Plan &p,unsigned i){return p.array_mode==0?0:p.array_mode==3?63:std::array<unsigned,6>{0,1,3,8,31,63}[i%6];}
static unsigned physical(const Plan &p,unsigned order){return p.reversed?p.extensions-1-order:order;}
static std::vector<unsigned> pointerOffsets;
static std::array<std::pair<int,unsigned>,15> batteryFields={{{7,0},{42,4},{23,8},{12,12},{11,16},{68,24},{69,32},{31,44},{33,48},{59,172},{60,176},{56,180},{57,184},{55,188},{54,192}}};
static int batteryValue(const Plan &p,unsigned index){return p.battery_profile==1?0:p.battery_profile==2?-1:p.battery_profile==3?INT32_MIN:p.battery_profile==4?INT32_MAX:std::array<int,5>{0,-1,INT32_MIN,INT32_MAX,1}[index%5];}
static bool batteryAllows(int q,int value){if(q==7)return value!=0;if(q==59 || q==56 || q==55)return value>INT32_MIN;if(q==60 || q==57 || q==54)return value<INT32_MAX;return value>=0;}
static void initialize(Store &s,const Plan &p,U64 base){s={};pointerOffsets.clear();memset(s.input,0xa5,sizeof(s.input));auto ptr=[&](unsigned off,U64 value){put(s,off,value);pointerOffsets.push_back(off);};
 s.frame[0]=base;s.frame[1]=U32(p.query);s.frame[5]=RESULT_SENTINEL;ptr(0,base+DESC_OFFSET);ptr(BATTERY_FIELD,p.battery_profile?base+BATTERY_OFFSET:0);put(s,DESC_OFFSET+32,p.main_count);ptr(DESC_OFFSET+24,base+(p.main_count?MAIN_ARRAY:sizeof(s.input)+4096));
 for(unsigned j=0;j<p.main_count;j++)put(s,MAIN_ARRAY+4*j,0x70000000+j,4);
 if(p.main_count && (p.hit==1 || p.hit==2 || p.hit==3 || p.hit==7)){unsigned j=p.hit==2?p.main_count/2:p.hit==3?p.main_count-1:0;put(s,MAIN_ARRAY+4*j,U32(p.query),4);}
 for(unsigned i=0;i<batteryFields.size();i++)put(s,BATTERY_OFFSET+batteryFields[i].second,U32(batteryValue(p,i)),4);
 ptr(LIST_FIELD,p.extensions?base+NODE_OFFSET+physical(p,0)*NODE_BYTES:base+LIST_FIELD);ptr(LIST_FIELD+8,p.extensions?base+NODE_OFFSET+physical(p,p.extensions-1)*NODE_BYTES:base+LIST_FIELD);
 std::vector<unsigned> eligible;for(unsigned order=0;order<p.extensions;order++)if(length(p,physical(p,order)))eligible.push_back(physical(p,order));
 for(unsigned order=0;order<p.extensions;order++){unsigned i=physical(p,order),node=NODE_OFFSET+i*NODE_BYTES,ext=EXT_OFFSET+i*EXT_BYTES,n=length(p,i);ptr(node,order+1<p.extensions?base+NODE_OFFSET+physical(p,order+1)*NODE_BYTES:base+LIST_FIELD);ptr(node+8,order?base+NODE_OFFSET+physical(p,order-1)*NODE_BYTES:base+LIST_FIELD);ptr(node+16,base+ext);ptr(ext+16,base+(n?EXT_ARRAY+i*ARRAY_BYTES:sizeof(s.input)+4096));put(s,ext+24,n);for(unsigned j=0;j<n;j++)put(s,EXT_ARRAY+i*ARRAY_BYTES+j*4,0x71000000+i*131+j,4);}
 if(!eligible.empty() && p.hit>=4){unsigned pick=p.hit==4?0:p.hit==5?eligible.size()/2:eligible.size()-1;unsigned i=eligible[pick];put(s,EXT_ARRAY+i*ARRAY_BYTES+4*(length(p,i)-1),U32(p.query),4);if(p.hit==7){i=eligible.front();put(s,EXT_ARRAY+i*ARRAY_BYTES,U32(p.query),4);}}
}
static std::vector<U32> normalized(const Store &s,U64 base){Store copy=s;for(unsigned off:pointerOffsets)put(copy,off,normalize(get(copy,off),1,base));return {copy.input,copy.input+INPUT_WORDS};}
struct Model {U64 result;unsigned stage,main_reads,extensions,extension_reads,battery_reads;};
static Model model(const Store &s,const Plan &p){Model m={};for(unsigned j=0;j<p.main_count;j++){m.main_reads++;if(U32(get(s,MAIN_ARRAY+4*j,4))==U32(p.query)){m.result=1;m.stage=1;return m;}}
 if(p.battery_profile)for(auto [q,off]:batteryFields)if(q==p.query){m.battery_reads=1;if(batteryAllows(q,int(U32(get(s,BATTERY_OFFSET+off,4))))){m.result=1;m.stage=2;return m;}}
 for(unsigned order=0;order<p.extensions;order++){unsigned i=physical(p,order);m.extensions++;for(unsigned j=0;j<length(p,i);j++){m.extension_reads++;if(U32(get(s,EXT_ARRAY+i*ARRAY_BYTES+4*j,4))==U32(p.query)){m.result=1;m.stage=3;return m;}}}return m;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);Store &s=native_store;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,main_count,extensions,array_mode,hit,battery_profile,query,reversed,stage,main_reads,visited,extension_reads,battery_reads,result,expected,events,backedges,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p);U64 result=power_property_native((void *)s.frame[0],p.query);unsigned modelErrors=memcmp(s.input,initial.input,sizeof(s.input))!=0;auto final=normalized(s,(U64)s.input);
   s=initial;observed=&s;U64 traced=power_property_traced((void *)s.frame[0],p.query);modelErrors+=memcmp(s.input,initial.input,sizeof(s.input))!=0;
   auto clone=normalized(s,(U64)s.input);unsigned mismatch=final!=clone;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.main_count<<','<<p.extensions<<','<<p.array_mode<<','<<p.hit<<','<<p.battery_profile<<','<<p.query<<','<<p.reversed<<','<<expected.stage<<','<<expected.main_reads<<','<<expected.extensions<<','<<expected.extension_reads<<','<<expected.battery_reads<<','<<result<<','<<expected.result<<','<<s.control[1]<<','<<edges<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::cout<<"quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors";for(unsigned i=1;i<=64;i++)std::cout<<",phase"<<i;std::cout<<'\n';std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;auto semantic=model(s,p);if(semantic.result!=n.result)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,64> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>64)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=memcmp(s.input,initial.input,sizeof(s.input))!=0,accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
