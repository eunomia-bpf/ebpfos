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
#include "kernel_cases.h"
extern "C" bool glob_lookup_native(const char *,const char *,const char *);
extern "C" bool glob_lookup_traced(const char *,const char *,const char *);
static Store s;
extern "C" void native_edge(U64 phase){if(phase>=1 && phase<=3)s.control[phase+1]++;else s.control[0]++;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer){U64 off=address-(U64)s.input,v=0;if((width!=1 && width!=4 && width!=8) || off>INPUT_BYTES-width){s.control[0]++;return 0;}memcpy(&v,s.input+off,width);U64 n=s.control[1]++;if(n<TRACE_EVENTS){s.trace[n][0]=off;s.trace[n][1]=(width<<1)|(pointer?512:0);s.trace[n][2]=pointer?(v?v-(U64)s.input+ADDRESS_BASE:0):v;}else s.control[0]++;return v;}
struct Plan {unsigned id,kind;std::string pat,text;int end;bool expected;};
static std::vector<Plan> plans(){std::vector<Plan> p;
 auto add=[&](unsigned kind,const std::string &pat,const std::string &text,int end,bool expected){p.push_back({unsigned(p.size()),kind,pat,text,end,expected});};
 auto both=[&](unsigned kind,const std::string &pat,const std::string &text,bool expected){add(kind,pat,text,-1,expected);add(kind,pat,text,text.size(),expected);};
 for(const auto &k:kernel_cases)both(0,k.pat,k.text,k.expected);
 for(unsigned value=1;value<256;value++){std::string text(1,char(value)),pattern="\\"+text;both(1,pattern,text,true);both(1,pattern,std::string(1,char(value^1)),false);}
 for(unsigned value=0;value<256;value++){std::string text(1,char(value));both(2,std::string("[")+char(0x80)+"-"+char(0xff)+"]",text,value>=128);both(2,std::string("[!")+char(0x80)+"-"+char(0xff)+"]",text,value>0 && value<128);}
 for(unsigned stars:{1u,2u,8u,32u,128u})for(unsigned length:{0u,1u,16u,64u})for(bool found:{false,true})both(3,std::string(stars,'*')+"aZ",std::string(length,'a')+(found?"Z":"Y"),found && length>0);
 for(unsigned span:{1u,2u,8u,32u,128u,1024u}){both(4,"["+std::string(span,'a')+"b]","b",true);both(4,"["+std::string(span,'a')+"b]","a",true);both(4,"["+std::string(span,'a')+"]","b",false);}
 for(unsigned suffix:{1u,8u,31u})for(unsigned length:{1u,32u,128u})for(bool found:{false,true})both(5,"*"+std::string(suffix,'a')+"b",std::string(length,'a')+(found?"b":"c"),found && length>=suffix);
 for(unsigned length:{0u,1u,31u,128u,1024u})both(6,std::string(length,'a'),std::string(length,'a'),true);
 for(auto k:std::vector<KernelCase>{{"[","[",true},{"[a","[a",true},{"[!","[!",true},{"[a-","[a-",true},{"[a-]","-",true},{"[z-a]","z",false},{"\\","",true},{"\\","x",false},{"\\*","*",true},{"\\?","?",true},{"\\[","[",true},{"a/b","a/b",true},{"*",".hidden/file",true},{"*a[bc]Z","aaaaacZ",true},{"*a[bc]Z","aaaaadZ",false}})both(7,k.pat,k.text,k.expected);
 for(unsigned end=0;end<=3;end++){add(8,"?","abZ",end,end==1);add(8,"*","abZ",end,true);add(8,"a*","abZ",end,end>0);add(8,"*b","abZ",end,end==2);add(8,"a?","abZ",end,end==2);add(8,"*ab","abZ",end,end==2);}
 both(9,"a",std::string("a\0b",3),true);both(9,"a?",std::string("a\0b",3),false);both(9,"*b",std::string("a\0b",3),false);
 return p;
}
static U64 initialize(const Plan &p,U64 base){s={};memset(s.input,0xa5,INPUT_BYTES);if(p.pat.size()+1>BUFFER_BYTES || p.text.size()+1>BUFFER_BYTES || p.end>int(p.text.size()))abort();s.frame[1]=base+PATTERN_BASE;s.frame[2]=base+TEXT_BASE;s.frame[3]=p.end<0?0:base+TEXT_BASE+p.end;s.frame[5]=RESULT_SENTINEL;memcpy(s.input+PATTERN_BASE,p.pat.data(),p.pat.size());s.input[PATTERN_BASE+p.pat.size()]=0;memcpy(s.input+TEXT_BASE,p.text.data(),p.text.size());if(p.end<0)s.input[TEXT_BASE+p.text.size()]=0;return p.expected;}
static int diagnostic(libbpf_print_level,const char *f,va_list a){return vfprintf(stderr,f,a);}
struct Oracle {U64 result,reads,edges[3];std::vector<U64> trace;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;libbpf_set_print(diagnostic);auto planset=plans();unsigned errors=0,executed=0;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,kind,pattern_bytes,text_bytes,end,result,original,expected,reads,phase1,phase2,phase3,errors");for(const auto &p:planset){U64 expected=initialize(p,(U64)s.input);std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),s.input,INPUT_BYTES);U64 original=glob_lookup_native((char *)s.input+PATTERN_BASE,(char *)s.input+TEXT_BASE,p.end<0?nullptr:(char *)s.input+TEXT_BASE+p.end);U64 result=glob_lookup_traced((char *)s.input+PATTERN_BASE,(char *)s.input+TEXT_BASE,p.end<0?nullptr:(char *)s.input+TEXT_BASE+p.end);unsigned bad=result!=expected || original!=expected || memcmp(before.data(),s.input,INPUT_BYTES) || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;oracle<<p.id<<' '<<result<<' '<<s.control[1]<<' '<<s.control[2]<<' '<<s.control[3]<<' '<<s.control[4];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';std::cout<<p.id<<','<<p.kind<<','<<p.pat.size()<<','<<p.text.size()<<','<<p.end<<','<<result<<','<<original<<','<<expected<<','<<s.control[1]<<','<<s.control[2]<<','<<s.control[3]<<','<<s.control[4]<<','<<bad<<'\n';}return errors?3:0;}
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:planset){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads>>o.edges[0]>>o.edges[1]>>o.edges[2]) || id!=p.id || o.reads>TRACE_EVENTS)return 3;o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,reads,calls,pending,phase1,phase2,phase3,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");std::ofstream snapshots("/output/records.bin",std::ios::binary);std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,2u}){std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}if(!q)return 7;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}bpf_test_run_opts t={};t.sz=sizeof(t);if(bpf_prog_test_run_opts(fd,&t) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return t.retval;};
  for(const auto &p:planset){const auto &n=expected[p.id];U64 model=initialize(p,ADDRESS_BASE);std::array<unsigned char,INPUT_BYTES> before;memcpy(before.data(),s.input,INPUT_BYTES);runErrors=0;unsigned status=0,calls=0,pending=0,traceErrors=0,pendingErrors=0;std::array<unsigned,3> phases={};while(!status && calls<65536){status=enter();U64 header[4]={q,p.id,calls,status};snapshots.write((const char *)header,sizeof(header));snapshots.write((const char *)s.frame,sizeof(s.frame));snapshots.write((const char *)s.control,sizeof(s.control));calls++;U64 count=s.control[1];if(count>n.reads || count>TRACE_EVENTS)traceErrors++;else traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);if(!status){pending++;pendingErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>3)traceErrors++;else phases[s.frame[4]-1]++;}}
   U64 result=s.frame[5],reads=s.control[1];unsigned resultErrors=status!=1 || result!=n.result || result!=model,inputErrors=memcmp(before.data(),s.input,INPUT_BYTES)!=0;traceErrors+=reads!=n.reads;if(reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);unsigned accessErrors=s.control[0];static Store complete,invalid;complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;s.frame[4]=99;invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<reads<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<phases[2]<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingErrors<<'\n';}
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<executed<<','<<errors<<'\n';return errors?6:0;
}
