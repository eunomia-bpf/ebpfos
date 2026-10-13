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
extern "C" unsigned name_hash_native(const char *,const void *);
extern "C" unsigned name_hash_traced(const char *,const void *);
alignas(64) static Store s;
static U64 normalize(U64 p){return p?p-(U64)s.input+ADDRESS_BASE:0;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer){U64 off=address-(U64)s.input,v=0;if((width!=1 && width!=4 && width!=8) || off>INPUT_BYTES-width){s.control[0]++;return 0;}memcpy(&v,s.input+off,width);U64 n=s.control[1]++;if(n<TRACE_EVENTS){s.trace[n][0]=off;s.trace[n][1]=(width<<1)|(pointer?512:0);s.trace[n][2]=pointer?normalize(v):v;}else s.control[0]++;return v;}
struct Plan {unsigned id,kind,offset;std::string name;bool present;U64 seed;int target;bool alias;};
static constexpr U64 GOLDEN=7046029254386353131ULL;
static U64 inverse(U64 x){U64 value=1;for(unsigned i=0;i<6;i++)value*=2-x*value;return value;}
static std::pair<U64,U64> coefficients(const unsigned char *name,unsigned length){U64 power=1,constant=0;for(unsigned i=0;i<length;i++){U64 c=name[i];power*=11;constant=(constant+c*16+c/16)*11;}return {power,constant};}
static U64 finish(U64 hash){U64 value=((hash*GOLDEN)>>32)&0x7fffffffULL;if(value<2)value+=2;return std::min(value,0x7ffffffeULL);}
static std::vector<Plan> plans(){std::vector<Plan> p;auto add=[&](unsigned kind,const std::string &name,bool present,U64 seed,unsigned offset=0,int target=-1,bool alias=false){p.push_back({unsigned(p.size()),kind,offset,name,present,seed,target,alias});};
 const U64 salts[]={0,0,1,0xffffffffULL,0x100000000ULL,0x8000000000000000ULL,0xfedcba9876543210ULL,~0ULL};
 for(unsigned length:{0u,1u,2u,7u,8u,15u,16u,31u,32u,127u,255u,1023u,4095u})for(unsigned kind=0;kind<4;kind++){std::string name(length,'a');for(unsigned i=0;i<length;i++)name[i]=kind==0?'a':kind==1?char(1+i%255):kind==2?char(0xff-i%128):char('A'+i%26);if(kind==3 && length)name[length/2]=0;for(unsigned salt=0;salt<8;salt++)add(kind,name,salt!=0,salts[salt],salt%3);}
 for(unsigned c=1;c<256;c++){add(4,std::string(1,char(c)),false,~0ULL,1);add(4,std::string(1,char(c)),true,0xfedcba9876543210ULL,7);}
 for(std::string name:{std::string(),std::string("ABC"),std::string(31,'a')})for(U64 target:{0ULL,1ULL,0x7fffffffULL})for(bool high:{false,true}){auto coefficients=::coefficients((const unsigned char *)name.data(),name.size());U64 mixed=(target<<32)|(high?0x8000000000000000ULL:0)|0x12345678ULL,desired=mixed*inverse(GOLDEN);U64 salt=(desired-coefficients.second)*inverse(coefficients.first);add(5,name,true,salt,0,int(target));}
 for(U64 value:{0ULL,0x4142ULL,0x80ff7fULL,0xffffffffffffffffULL,0x1122334455667788ULL,0x5f2d415aULL})add(6,"",true,value,0,-1,true);
 return p;
}
static unsigned nameOffset(const Plan &p){return p.alias?NAMESPACE_BASE+NS_ID:STRING_BASE+p.offset;}
static unsigned lengthOf(const Plan &p){unsigned n=0,off=nameOffset(p);while(off+n<INPUT_BYTES && s.input[off+n])n++;if(off+n>=INPUT_BYTES)abort();return n;}
static U64 saltOf(const Plan &p){U64 value=0;if(p.present)memcpy(&value,s.input+NAMESPACE_BASE+NS_ID,8);return value;}
static U64 initialize(const Plan &p,U64 base){s={};memset(s.input,0xa5,INPUT_BYTES);unsigned off=nameOffset(p);s.frame[1]=base+off;s.frame[2]=p.present?base+NAMESPACE_BASE:0;s.frame[5]=RESULT_SENTINEL;put64(&s,NAMESPACE_BASE+NS_ID,p.seed);
 if(p.alias)s.input[off+8]=0;else {if(p.name.size()+1>STRING_BYTES)abort();memcpy(s.input+off,p.name.data(),p.name.size());s.input[off+p.name.size()]=0;}
 auto factors=coefficients(s.input+off,lengthOf(p));return finish(saltOf(p)*factors.first+factors.second);
}
static int diagnostic(libbpf_print_level,const char *f,va_list a){return vfprintf(stderr,f,a);}
struct Oracle {U64 result,reads;std::vector<U64> trace;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;libbpf_set_print(diagnostic);auto planset=plans();unsigned errors=0,executed=0;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,kind,name_bytes,length,namespace,seed,salt,offset,target,alias,result,original,expected,reads,errors");for(const auto &p:planset){U64 expected=initialize(p,(U64)s.input);std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),s.input,INPUT_BYTES);U64 original=name_hash_native((char *)s.input+nameOffset(p),p.present?s.input+NAMESPACE_BASE:nullptr);U64 result=name_hash_traced((char *)s.input+nameOffset(p),p.present?s.input+NAMESPACE_BASE:nullptr);unsigned bad=result!=expected || original!=expected || memcmp(before.data(),s.input,INPUT_BYTES) || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';std::cout<<p.id<<','<<p.kind<<','<<p.name.size()<<','<<lengthOf(p)<<','<<p.present<<','<<p.seed<<','<<saltOf(p)<<','<<nameOffset(p)<<','<<p.target<<','<<p.alias<<','<<result<<','<<original<<','<<expected<<','<<s.control[1]<<','<<bad<<'\n';}return errors?3:0;}
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:planset){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,reads,calls,pending,phase1,phase2,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}if(!q)return 7;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts t={};t.sz=sizeof(t);t.data_in=packet;t.data_size_in=sizeof(packet);t.repeat=1;if(bpf_prog_test_run_opts(fd,&t) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return t.retval;};
  for(const auto &p:planset){const auto &n=expected[p.id];U64 model=initialize(p,ADDRESS_BASE);std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),s.input,INPUT_BYTES);runErrors=0;unsigned status=0,calls=0,pending=0,traceErrors=0,pendingErrors=0;std::array<unsigned,2> phases={};while(!status && calls<65536){status=enter();calls++;U64 count=s.control[1];if(count>n.reads || count>TRACE_EVENTS)traceErrors++;else traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);if(!status){pending++;pendingErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)traceErrors++;else phases[s.frame[4]-1]++;}}
   U64 result=s.frame[5],reads=s.control[1];unsigned resultErrors=status!=1 || result!=n.result || result!=model,inputErrors=memcmp(before.data(),s.input,INPUT_BYTES)!=0;traceErrors+=reads!=n.reads;if(reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);unsigned accessErrors=s.control[0];static Store complete,invalid;complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;s.frame[4]=99;invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<reads<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingErrors<<'\n';}
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<executed<<','<<errors<<'\n';return errors?6:0;
}
