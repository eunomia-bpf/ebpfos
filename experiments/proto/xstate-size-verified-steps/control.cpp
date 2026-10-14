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
extern "C" U32 xstate_size_native(U64,bool);
extern "C" U32 xstate_size_traced(U64,bool);
extern "C" U32 xstate_native_xstate_offsets[TABLE_WORDS],xstate_native_xstate_sizes[TABLE_WORDS],xstate_native_xstate_flags[TABLE_WORDS],xstate_native_xfeature_uncompact_order[TABLE_WORDS];
extern "C" unsigned char xstate_native_boot_cpu_data[CPU_BYTES];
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
struct Plan {unsigned id;U64 mask;unsigned order,profile,compacted;};
static std::vector<Plan> plans(){std::vector<U64> masks={1,2,3,0x55555|3,0xaaaaa|3,(1ULL<<19)|(1ULL<<7)|(1ULL<<3)|3};for(unsigned i=2;i<20;i++){masks.push_back((1ULL<<i)|3);masks.push_back((1ULL<<(i+1))-1);masks.push_back((((1ULL<<20)-1)&~((1ULL<<i)-1))|3);}std::sort(masks.begin(),masks.end());masks.erase(std::unique(masks.begin(),masks.end()),masks.end());std::vector<Plan> out;for(U64 mask:masks)for(unsigned order=0;order<5;order++)for(unsigned profile=0;profile<4;profile++)for(unsigned compacted=0;compacted<2;compacted++)out.push_back({unsigned(out.size()),mask,order,profile,compacted});return out;}
static void initialize(Store &s,const Plan &p,U64){s={};memset(s.input,0xa5,sizeof(s.input));s.frame[0]=p.mask;s.frame[1]=p.compacted;s.frame[5]=RESULT_SENTINEL;
 for(unsigned i=0;i<TABLE_WORDS;i++){U32 size=p.profile==0?i*37+1:p.profile==1?(i%3?64:0):p.profile==2?0xffffffd0u+i*19:(i*17+63)&511;U32 offset=p.profile==0?576+(20-i)*211:p.profile==1?0xfffffff0u+i*13:p.profile==2?0xfffffff0u-i*71:0;U32 flags=p.profile==0?(i&1?2:0)|128:p.profile==1?2:p.profile==2?(i%3==0?2:0)|0x80000000u:0;if(p.profile==2 && i==2)size=0xfffffdb0u;put(s,OFFSETS_BASE+i*4,offset,4);put(s,SIZES_BASE+i*4,size,4);put(s,FLAGS_BASE+i*4,flags,4);put(s,ORDER_BASE+i*4,0xffffffffu,4);}
 unsigned count=p.order==3?5:p.order==4?0:18;for(unsigned i=0;i<count;i++){unsigned feature=p.order==0?i+2:p.order==1?19-i:p.order==2?2+(i*5)%18:std::array<unsigned,5>{2,5,9,14,19}[i];put(s,ORDER_BASE+i*4,feature,4);}
}
static void bindGlobals(const Store &s){memcpy(xstate_native_xstate_offsets,(char *)s.input+OFFSETS_BASE,80);memcpy(xstate_native_xstate_sizes,(char *)s.input+SIZES_BASE,80);memcpy(xstate_native_xstate_flags,(char *)s.input+FLAGS_BASE,80);memcpy(xstate_native_xfeature_uncompact_order,(char *)s.input+ORDER_BASE,80);memset(xstate_native_boot_cpu_data,0,CPU_BYTES);xstate_native_boot_cpu_data[FEATURE_BYTE]=4;}
static unsigned globalsUnchanged(const Store &s){unsigned errors=memcmp(xstate_native_xstate_offsets,(char *)s.input+OFFSETS_BASE,80)!=0;errors+=memcmp(xstate_native_xstate_sizes,(char *)s.input+SIZES_BASE,80)!=0;errors+=memcmp(xstate_native_xstate_flags,(char *)s.input+FLAGS_BASE,80)!=0;errors+=memcmp(xstate_native_xfeature_uncompact_order,(char *)s.input+ORDER_BASE,80)!=0;for(unsigned i=0;i<CPU_BYTES;i++)errors+=xstate_native_boot_cpu_data[i]!=(i==FEATURE_BYTE?4:0);return errors;}
static std::vector<U32> normalized(const Store &s,const Plan &,U64){return {s.input,s.input+INPUT_WORDS};}
struct Model {U32 result;unsigned highest,selected,addOverflows,alignOverflows,aligned;};
static Model model(const Store &s,const Plan &p){Model out={};out.highest=63-__builtin_clzll(p.mask);out.selected=out.highest;if(out.highest<=1){out.result=576;return out;}U32 offset=0;if(p.compacted){offset=576;for(unsigned i=2;i<=out.highest;i++)if(p.mask&(1ULL<<i)){if(get(s,FLAGS_BASE+i*4,4)&2){out.aligned++;U32 sum=offset+63;out.alignOverflows+=sum<offset;offset=sum&~63u;}if(i==out.highest)break;U32 old=offset;offset+=U32(get(s,SIZES_BASE+i*4,4));out.addOverflows+=offset<old;}}
 else{for(unsigned i=0;i<TABLE_WORDS;i++){U32 f=get(s,ORDER_BASE+i*4,4);if(f==0xffffffffu)break;if(p.mask&(1ULL<<f))out.selected=f;}offset=get(s,OFFSETS_BASE+out.selected*4,4);}out.result=offset+U32(get(s,SIZES_BASE+out.selected*4,4));out.addOverflows+=out.result<offset;return out;}
static unsigned audit(const Store &s,const Store &before,const Plan &,bool){return memcmp(s.input,before.input,sizeof(s.input))!=0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,mask,order,profile,compacted,result,expected,highest,selected,selection_changed,add_overflows,alignment_overflows,aligned_visits,events,backedges,globals_errors,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto semantic=model(s,p);bindGlobals(s);U64 result=xstate_size_native(s.frame[0],s.frame[1]);unsigned globalsErrors=globalsUnchanged(initial),modelErrors=audit(s,initial,p,false);auto final=normalized(s,p,(U64)s.input);
   s=initial;observed=&s;bindGlobals(s);U64 traced=xstate_size_traced(s.frame[0],s.frame[1]);globalsErrors+=globalsUnchanged(initial);modelErrors+=audit(s,initial,p,true);auto clone=normalized(s,p,(U64)s.input);unsigned mismatch=final!=clone,traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;
   bool bad=traced!=result || result!=semantic.result || globalsErrors || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.mask<<','<<p.order<<','<<p.profile<<','<<p.compacted<<','<<result<<','<<semantic.result<<','<<semantic.highest<<','<<semantic.selected<<','<<(semantic.selected!=semantic.highest)<<','<<semantic.addOverflows<<','<<semantic.alignOverflows<<','<<semantic.aligned<<','<<s.control[1]<<','<<edges<<','<<globalsErrors<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::cout<<"quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors";for(unsigned i=1;i<=64;i++)std::cout<<",phase"<<i;std::cout<<'\n';std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;if(n.result!=model(s,p).result)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,64> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>64)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=audit(s,initial,p,true),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
