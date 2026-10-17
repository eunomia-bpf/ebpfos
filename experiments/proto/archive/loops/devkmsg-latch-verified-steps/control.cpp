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
#include <sys/ptrace.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <signal.h>
#include <cerrno>
#include <sys/syscall.h>
#include <unistd.h>
extern "C" U64 seek_data_native(void *,U64,unsigned);
extern "C" U64 seek_data_traced(void *,U64,unsigned);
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
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer,U64 volatility) {
 U64 off=address-(U64)observed->input;
 if(off>sizeof(observed->input)-8 || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return;}
 memcpy((void *)address,&value,width);observation(address,width,value,pointer,true,volatility);
}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}

static U64 get(const Store &s,unsigned off){U64 v;memcpy(&v,(const char *)s.input+off,8);return v;}
extern "C" char seek_data_check_site;
struct Plan {unsigned id,initial,failures,step,profile;U64 offset;};
static std::vector<Plan> plans(){std::vector<Plan> out;auto add=[&](unsigned initial,unsigned failures,unsigned step,unsigned profile,U64 offset){out.push_back({unsigned(out.size()),initial,failures,step,profile,offset});};for(unsigned initial:{0u,1u,0x7fffffffu,0xfffffffeu,0xffffffffu})for(unsigned failures:{0u,1u,2u,7u,17u,31u})for(unsigned step:{1u,2u,3u})for(unsigned profile=0;profile<3;profile++)add(initial,failures,step,profile,0);for(unsigned initial:{0u,1u,0x7fffffffu,0xfffffffeu,0xffffffffu})for(unsigned profile=0;profile<3;profile++)for(U64 offset:{1ULL,~0ULL,0x7fffffffffffffffULL,0x8000000000000000ULL})add(initial,0,1,profile,offset);return out;}
static void initialize(Store &s,const Plan &p,U64 base){s={};memset(s.input,0xa5,sizeof(s.input));s.frame[0]=base;s.frame[1]=p.offset;s.frame[2]=3;s.frame[5]=RESULT_SENTINEL;put(s,FILE_PRIVATE_OFFSET,base+USER_BASE);put(s,USER_BASE,USER_SENTINEL);put(s,CLEAR_BASE,p.initial,4);for(unsigned i=0;i<2;i++)put(s,CLEAR_BASE+8+8*i,sample_value(0,i,p.profile));s.control[3]=p.failures;s.control[4]=p.step;s.control[6]=p.profile;}
extern "C" void native_before_check(){U64 stage=observed->control[2]++;if(stage>=observed->control[3])return;for(unsigned i=0;i<2;i++){unsigned off=CLEAR_BASE+8+8*i;U64 value=sample_value(stage+1,i,observed->control[6]);put(*observed,off,value);observation((U64)observed->input+off,8,value,0,true,ACTOR_FLAG);}U32 next=U32(get(*observed,CLEAR_BASE))+U32(observed->control[4]);put(*observed,CLEAR_BASE,next,4);observation((U64)observed->input+CLEAR_BASE,4,next,0,true,ACTOR_FLAG);}
struct Model {U64 result,sequence;unsigned counter;};
static Model model(const Store &,const Plan &p,U64){unsigned counter=p.initial+p.failures*p.step;return {p.offset?U64(-29):0,p.offset?USER_SENTINEL:sample_value(p.failures,counter&1,p.profile),counter};}
static unsigned audit(const Store &s,const Store &before,const Plan &p,bool){Store wanted=before;if(!p.offset){auto m=model(before,p,0);for(unsigned i=0;i<2;i++)put(wanted,CLEAR_BASE+8+8*i,sample_value(p.failures,i,p.profile));put(wanted,CLEAR_BASE,m.counter,4);put(wanted,USER_BASE,m.sequence);}return memcmp(s.input,wanted.input,sizeof(s.input))!=0;}
struct Original {U64 result;unsigned attempts,steps,publication_errors,ptrace_errors;};
static Original original(const Plan &p){pid_t child=fork();if(child<0)std::exit(8);if(!child){if(ptrace(PTRACE_TRACEME,0,nullptr,nullptr))_exit(8);raise(SIGSTOP);native_store.frame[5]=seek_data_native((void *)native_store.frame[0],native_store.frame[1],3);raise(SIGSTOP);_exit(0);}
 Original o={};int status;auto wait=[&](){return waitpid(child,&status,0)==child && WIFSTOPPED(status);};auto peek=[&](U64 address){errno=0;U64 value=ptrace(PTRACE_PEEKDATA,child,(void *)address,nullptr);if(errno)o.ptrace_errors++;return value;};auto poke=[&](U64 address,U64 value){if(ptrace(PTRACE_POKEDATA,child,(void *)address,(void *)value))o.ptrace_errors++;};if(!wait())o.ptrace_errors++;
 while(!o.ptrace_errors && o.steps<200000){user_regs_struct regs={};if(ptrace(PTRACE_GETREGS,child,nullptr,&regs)){o.ptrace_errors++;break;}if(regs.rip==(U64)&seek_data_check_site){o.publication_errors+=peek((U64)native_store.input+USER_BASE)!=USER_SENTINEL;if(o.attempts<p.failures){for(unsigned i=0;i<2;i++)poke((U64)native_store.input+CLEAR_BASE+8+8*i,sample_value(o.attempts+1,i,p.profile));U64 old=peek((U64)native_store.input+CLEAR_BASE);U32 next=U32(old)+p.step;poke((U64)native_store.input+CLEAR_BASE,(old&0xffffffff00000000ULL)|next);}o.attempts++;}
  if(ptrace(PTRACE_SINGLESTEP,child,nullptr,nullptr) || !wait()){o.ptrace_errors++;break;}o.steps++;if(WSTOPSIG(status)==SIGSTOP)break;if(WSTOPSIG(status)!=SIGTRAP){o.ptrace_errors++;break;}}
 if(o.steps==200000)o.ptrace_errors++;o.result=peek((U64)&native_store.frame[5]);for(unsigned i=0;i<sizeof(native_store.input);i+=8){U64 value=peek((U64)native_store.input+i);memcpy((char *)native_store.input+i,&value,8);}if(ptrace(PTRACE_CONT,child,nullptr,nullptr))o.ptrace_errors++;if(waitpid(child,&status,0)!=child || !WIFEXITED(status) || WEXITSTATUS(status))o.ptrace_errors++;return o;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);Store &s=native_store;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,initial,failures,step,profile,offset,result,expected,sequence,expected_sequence,attempts,observed_attempts,steps,publication_errors,ptrace_errors,events,backedges,model_errors,trace_errors,access_errors,errors");for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p,(U64)s.input);auto actual=original(p);U64 result=actual.result;unsigned modelErrors=audit(s,initial,p,false);Store final=s;s=initial;observed=&s;U64 traced=seek_data_traced((void *)s.frame[0],s.frame[1],3);modelErrors+=audit(s,initial,p,true);unsigned mismatch=memcmp(final.input,s.input,sizeof(s.input))!=0;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors || actual.publication_errors || actual.ptrace_errors || actual.attempts!=(p.offset?0:p.failures+1) || s.control[2]!=actual.attempts;errors+=bad;oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';std::cout<<p.id<<','<<p.initial<<','<<p.failures<<','<<p.step<<','<<p.profile<<','<<p.offset<<','<<result<<','<<expected.result<<','<<get(s,USER_BASE)<<','<<expected.sequence<<','<<actual.attempts<<','<<s.control[2]<<','<<actual.steps<<','<<actual.publication_errors<<','<<actual.ptrace_errors<<','<<s.control[1]<<','<<edges<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';}return errors?3:0;}
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::cout<<"quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors";for(unsigned i=1;i<=64;i++)std::cout<<",phase"<<i;std::cout<<'\n';std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;auto semantic=model(s,p,ADDRESS_BASE);if(semantic.result!=n.result)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,64> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>64)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=audit(s,initial,p,true),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
