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
extern "C" int regex_middle_native(const char *,void *,int);
extern "C" int regex_middle_traced(const char *,void *,int);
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
struct Plan {unsigned id,kind,align;int limit;std::string text,needle;int alias;};
static std::vector<Plan> plans(){std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned align,int limit,std::string text,std::string needle,int alias=-1){out.push_back({unsigned(out.size()),kind,align,limit,text,needle,alias});};
 for(unsigned h:{0u,1u,7u,8u,9u,16u,31u,63u,127u,255u})for(unsigned n:{0u,1u,7u,8u,9u,31u})for(unsigned style=0;style<4;style++){
  std::string text(h,'a'),needle(n,'a');if(n && style!=3)needle.back()='X';if(n && n<=h && style<2)text.replace(style==0?0:h-n,n,needle);if(n && style==3)needle.back()='X';
  unsigned align=out.size()%4;for(int limit:{0,int(h)})add(style,align,limit,text,needle);
 }
 for(unsigned n:{1u,7u,8u,9u,16u,31u})for(unsigned pad:{0u,1u,7u,31u}){
  std::string needle(n,'b'),text(32+n,'a');text[3]=0;text.replace(16,n,needle);
  for(int limit:{0,16+int(n)-1,16+int(n),int(text.size())})add(4,pad,limit,text,needle);
 }
 for(unsigned n:{0u,1u,8u,31u})for(int limit:{-1,INT32_MIN,INT32_MAX})add(5,0,limit,std::string(n,'x')+"tail",std::string(n,'x'));
 for(unsigned h:{31u,63u,127u,255u})for(unsigned offset:{0u,1u,7u,15u})for(int limit:{0,int(h),int(h)-1})add(6,offset%4,limit,std::string(h,'c'),"",offset);
 return out;
}
static unsigned regexOffset(const Plan &p){return p.alias>=0?TEXT_OFFSET+p.align+p.alias:REGEX_OFFSET;}
static std::string needle(const Plan &p){return p.alias>=0?p.text.substr(p.alias):p.needle;}
static void initialize(Store &s,const Plan &p,U64 base){s={};memset(s.input,0xa5,sizeof(s.input));memcpy((char *)s.input+TEXT_OFFSET+p.align,p.text.c_str(),p.text.size()+1);if(p.alias<0)memcpy((char *)s.input+REGEX_OFFSET,p.needle.c_str(),p.needle.size()+1);s.frame[0]=base+TEXT_OFFSET+p.align;s.frame[1]=base+regexOffset(p);s.frame[2]=U32(p.limit);s.frame[5]=RESULT_SENTINEL;}
static std::vector<U32> normalized(const Store &s,U64){return {s.input,s.input+INPUT_WORDS};}
struct Model {U64 result;};
static Model model(const Store &,const Plan &p){auto pattern=needle(p);if(pattern.empty())return {1};std::string hay=p.limit==0?p.text.substr(0,p.text.find(char(0))):p.text;U64 count=p.limit==0?hay.size():U64((long long)p.limit);if(pattern.size()>count)return {0};for(unsigned i=0;i+pattern.size()<=hay.size() && U64(i)+pattern.size()<=count;i++)if(!hay.compare(i,pattern.size(),pattern))return {1};return {0};}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);Store &s=native_store;
 if(native){std::ofstream oracle("/output/oracle.txt"),inputs("/output/inputs.csv");inputs<<"id,text_offset,regex_offset,limit,text_hex,needle_hex\n";puts("id,kind,align,limit,alias,text_bytes,needle_bytes,result,expected,events,backedges,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){auto hex=[](const std::string &v){std::string x;for(unsigned char c:v){x.push_back("0123456789abcdef"[c>>4]);x.push_back("0123456789abcdef"[c&15]);}return x;};inputs<<p.id<<','<<TEXT_OFFSET+p.align<<','<<regexOffset(p)<<','<<p.limit<<','<<hex(p.text)<<','<<hex(needle(p))<<'\n';initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p);U64 result=regex_middle_native((char *)s.frame[0],(void *)s.frame[1],p.limit);unsigned modelErrors=memcmp(s.input,initial.input,sizeof(s.input))!=0;auto final=normalized(s,(U64)s.input);
   s=initial;observed=&s;U64 traced=regex_middle_traced((char *)s.frame[0],(void *)s.frame[1],p.limit);modelErrors+=memcmp(s.input,initial.input,sizeof(s.input))!=0;
   auto clone=normalized(s,(U64)s.input);unsigned mismatch=final!=clone;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.align<<','<<p.limit<<','<<p.alias<<','<<p.text.size()<<','<<needle(p).size()<<','<<result<<','<<expected.result<<','<<s.control[1]<<','<<edges<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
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
