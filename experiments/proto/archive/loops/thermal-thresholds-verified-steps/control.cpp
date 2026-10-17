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
extern "C" void thermal_thresholds_native(void *,void *,void *);
extern "C" void thermal_thresholds_traced(void *,void *,void *);
static Store *observed;
extern "C" void *native_region(U64 off){return (char *)observed->input+off;}
extern "C" void native_edge(U64 phase){U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=phase;observed->trace[n][1]=0;observed->trace[n][2]=0;}else observed->control[0]++;}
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
 if(off>sizeof(observed->input)-8 || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);observation(address,width,value,pointer,false);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer) {
 U64 off=address-(U64)observed->input;
 if(off>sizeof(observed->input)-8 || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return;}
 memcpy((void *)address,&value,width);observation(address,width,value,pointer,true);
}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}
static U64 get(const Store &s,unsigned off,unsigned width=8){U64 value=0;memcpy(&value,(const char *)s.input+off,width);return value;}
static int getint(const Store &s,unsigned off){return int32_t(get(s,off,4));}
struct Plan {unsigned id,n,profile;int temperature;unsigned alias,reverse;};
static std::vector<Plan> plans(){std::vector<Plan> out;for(unsigned n:{0u,1u,2u,7u,31u,65u})for(int t:{-50000,-750,0,750,50000,(-2147483647-1),2147483647})for(unsigned profile=0;profile<4;profile++)for(unsigned alias=0;alias<5;alias++)for(unsigned reverse=0;reverse<2;reverse++){if(!n && alias==4)continue;out.push_back({unsigned(out.size()),n,profile,t,alias,reverse});}return out;}
static unsigned node(const Plan &p,unsigned i){return NODE_BASE+(p.reverse?p.n-1-i:i)*NODE_STRIDE;}
static unsigned lowoff(const Plan &p){return p.alias==3?TEMP_OFFSET:p.alias==4?node(p,0)+16:LOW_OFFSET;}
static unsigned highoff(const Plan &p){return p.alias==1?LOW_OFFSET:p.alias==2?TEMP_OFFSET:p.alias==4?node(p,p.n-1)+16:HIGH_OFFSET;}
static unsigned direction(const Plan &p,unsigned i){return p.profile==0?131:p.profile==1?(i&1?1:2):p.profile==2?256+(i%4):128;}
static void initialize(Store &s,const Plan &p,U64 base){s={};memset(s.input,0xa5,sizeof(s.input));s.frame[0]=base;s.frame[1]=base+lowoff(p);s.frame[2]=base+highoff(p);s.frame[5]=RESULT_SENTINEL;
 put(s,TEMP_OFFSET,p.temperature,4);put(s,HEAD_OFFSET,base+(p.n?node(p,0):HEAD_OFFSET));put(s,HEAD_OFFSET+8,base+(p.n?node(p,p.n-1):HEAD_OFFSET));
 for(unsigned i=0;i<p.n;i++){unsigned off=node(p,i);put(s,off,base+(i+1<p.n?node(p,i+1):HEAD_OFFSET));put(s,off+8,base+(i?node(p,i-1):HEAD_OFFSET));put(s,off+16,(int(2*i+1)-int(p.n))*750,4);put(s,off+20,direction(p,i),4);}
 int lo=p.profile==0?(-2147483647-1):p.profile==1?-500:p.profile==2?50000:0,hi=p.profile==0?2147483647:p.profile==1?500:p.profile==2?-50000:0;
 if(p.alias!=3 && p.alias!=4)put(s,lowoff(p),lo,4);if(p.alias!=2 && p.alias!=4)put(s,highoff(p),hi,4);}
static std::vector<U32> normalized(const Store &s,const Plan &p,U64 base){Store out=s;put(out,HEAD_OFFSET,normalize(get(s,HEAD_OFFSET),1,base));put(out,HEAD_OFFSET+8,normalize(get(s,HEAD_OFFSET+8),1,base));for(unsigned i=0;i<p.n;i++)for(unsigned field:{0u,8u})put(out,node(p,i)+field,normalize(get(s,node(p,i)+field),1,base));return {out.input,out.input+INPUT_WORDS};}
static Store model(const Store &s,const Plan &p){Store out=s;int temperature=getint(s,TEMP_OFFSET);for(unsigned i=0;i<p.n;i++){unsigned off=node(p,i);int threshold=getint(out,off+16);if(temperature<threshold && (get(out,off+20,4)&1) && getint(out,highoff(p))>threshold)put(out,highoff(p),threshold,4);}for(unsigned k=p.n;k;k--){unsigned off=node(p,k-1);int threshold=getint(out,off+16);if(temperature>threshold && (get(out,off+20,4)&2) && getint(out,lowoff(p))<threshold)put(out,lowoff(p),threshold,4);}return out;}
static unsigned audit(const Store &s,const Store &before,const Plan &p,bool){auto expected=model(before,p);return memcmp(s.input,expected.input,sizeof(s.input))!=0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,n,temperature,profile,alias,reverse,low,high,result,events,backedges,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;thermal_thresholds_native((void *)s.frame[0],(void *)s.frame[1],(void *)s.frame[2]);U64 result=0;int originalLow=getint(s,lowoff(p)),originalHigh=getint(s,highoff(p));unsigned modelErrors=audit(s,initial,p,false);auto final=normalized(s,p,(U64)s.input);
   s=initial;observed=&s;thermal_thresholds_traced((void *)s.frame[0],(void *)s.frame[1],(void *)s.frame[2]);U64 traced=0;modelErrors+=audit(s,initial,p,true);
   auto clone=normalized(s,p,(U64)s.input);unsigned mismatch=final!=clone;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;
   bool bad=traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.n<<','<<p.temperature<<','<<p.profile<<','<<p.alias<<','<<p.reverse<<','<<originalLow<<','<<originalHigh<<','<<result<<','<<s.control[1]<<','<<edges<<','<<modelErrors+ mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::cout<<"quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors";for(unsigned i=1;i<=64;i++)std::cout<<",phase"<<i;std::cout<<'\n';std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;if(n.result!=0)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,64> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>64)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=audit(s,initial,p,true),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
