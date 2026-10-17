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
#include <zlib.h>
#include <unistd.h>
#include <cerrno>
#include <cstdint>
#include "fixture.h"
extern "C" void sha256_blocks_native(void *,void *,U64);
extern "C" void sha256_blocks_traced(void *,void *,U64);
extern "C" const U32 sha256_K[64];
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
extern "C" void native_zero(U64 address,U64 width){U64 off=address-(U64)observed->input;if(width!=256 || off>sizeof(observed->input)-256 || (off&3)){observed->control[0]++;return;}memset((void *)address,0,256);for(unsigned i=0;i<4;i++)observation(address+i*64,64,0,0,true);}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){if(width>8){if(width!=64 || value)std::abort();memset((char *)s.input+off,0,width);}else memcpy((char *)s.input+off,&value,width);}
struct Plan {unsigned id,blocks,shift,pattern,alias;};
static std::vector<Plan> plans(){std::vector<Plan> out;for(unsigned blocks:{1u,2u,3u,7u,17u})for(unsigned shift:{0u,1u,3u})for(unsigned pattern=0;pattern<2;pattern++)for(unsigned alias=0;alias<2;alias++){if(alias && shift)continue;out.push_back({unsigned(out.size()),blocks,shift,pattern,alias});}return out;}
static unsigned stateOffset(const Plan &p){return p.alias?DATA_OFFSET+p.shift:OUTPUT_OFFSET;}
static void initialize(Store &s,const Plan &p,U64 base){s={};memset(s.input,0xa5,sizeof(s.input));s.frame[0]=base+stateOffset(p);s.frame[1]=base+DATA_OFFSET+p.shift;s.frame[2]=p.blocks;s.frame[5]=RESULT_SENTINEL;
 unsigned length=p.blocks*64-9;for(unsigned i=0;i<length;i++)((unsigned char *)s.input)[DATA_OFFSET+p.shift+i]=p.pattern?(i*37+(i>>3)+p.blocks*11)&255:0;put(s,DATA_OFFSET+p.shift+length,128,1);U64 bits=U64(length)*8;for(unsigned i=0;i<8;i++)put(s,DATA_OFFSET+p.shift+length+1+i,bits>>((7-i)*8),1);
 const U32 iv[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};memcpy((char *)s.input+stateOffset(p),iv,32);memcpy((char *)s.input+K_OFFSET,sha256_K,256);}
static std::vector<U32> normalized(const Store &s,const Plan &,U64){return {s.input,s.input+INPUT_WORDS};}
static unsigned audit(const Store &s,const Store &before,const Plan &p,bool privateScratch){Store copy=s;memcpy((char *)copy.input+stateOffset(p),(const char *)before.input+stateOffset(p),32);if(privateScratch){for(unsigned i=SCRATCH_OFFSET;i<SCRATCH_OFFSET+SCRATCH_BYTES;i++)if(((const unsigned char *)s.input)[i])return 1;memcpy((char *)copy.input+SCRATCH_OFFSET,(const char *)before.input+SCRATCH_OFFSET,SCRATCH_BYTES);}return memcmp(copy.input,before.input,sizeof(s.input))!=0;}
static std::string digest(const Store &s,const Plan &p){std::string out;char word[9];for(unsigned i=0;i<8;i++){U32 v;memcpy(&v,(const char *)s.input+stateOffset(p)+i*4,4);snprintf(word,sizeof(word),"%08x",v);out+=word;}return out;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,blocks,shift,pattern,alias,digest,result,events,backedges,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;sha256_blocks_native((void *)s.frame[0],(void *)s.frame[1],s.frame[2]);U64 result=0;std::string originalDigest=digest(s,p);unsigned modelErrors=audit(s,initial,p,false);auto final=normalized(s,p,(U64)s.input);
   s=initial;observed=&s;sha256_blocks_traced((void *)s.frame[0],(void *)s.frame[1],s.frame[2]);U64 traced=0;modelErrors+=audit(s,initial,p,true);
   auto clone=normalized(s,p,(U64)s.input);for(unsigned i=SCRATCH_OFFSET/4;i<(SCRATCH_OFFSET+SCRATCH_BYTES)/4;i++)clone[i]=final[i];unsigned mismatch=final!=clone;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;
   bool bad=traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.blocks<<','<<p.shift<<','<<p.pattern<<','<<p.alias<<','<<originalDigest<<','<<result<<','<<s.control[1]<<','<<edges<<','<<modelErrors+ mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::cout<<"quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors";for(unsigned i=1;i<=64;i++)std::cout<<",phase"<<i;std::cout<<'\n';gzFile histories=gzopen("/output/histories.bin.z","wb");if(!histories)return 3;gzFile snapshots=gzopen("/output/pending.bin.z","wb");if(!snapshots)return 3;std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,2u,3u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";if(access(path.c_str(),R_OK)){admission<<q<<",-2,2,0,0,0\n";admission.flush();if(q!=2)return 4;continue;}auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q==1)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){bpf_test_run_opts test={};test.sz=sizeof(test);if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;if(n.result!=0)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,64> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){U64 header[3]={q,p.id,count};gzwrite(snapshots,header,sizeof(header));gzwrite(snapshots,s.frame,128*sizeof(U64));gzwrite(snapshots,s.input,sizeof(s.input));pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>64)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];U64 historyHeader[3]={q,p.id,events};gzwrite(histories,historyHeader,sizeof(historyHeader));gzwrite(histories,s.trace,std::min<U64>(events,TRACE_EVENTS)*3*sizeof(U64));gzwrite(histories,s.input,sizeof(s.input));unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=audit(s,initial,p,true),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 gzclose(snapshots);gzclose(histories);std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
