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
extern "C" U64 hpet_wait_native(U64);
extern "C" U64 hpet_wait_traced(U64);
extern "C" {alignas(64) Store native_store={};}
static Store *observed;
extern "C" void native_edge(U64 phase){U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=phase;observed->trace[n][1]=0;observed->trace[n][2]=0;}else observed->control[0]++;}
extern "C" void native_event(U64 off,U64 flags,U64 value){U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=flags;observed->trace[n][2]=value;}else observed->control[0]++;}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}
extern "C" char hpet_poll_site,hpet_after_poll_site;
struct Plan {unsigned id;U32 old;unsigned failures,mode;U32 lock;};
static std::vector<Plan> plans(){std::vector<Plan> out;for(U32 old:{0u,1u,0x7fffffffu,0x80000000u,0xffffffffu})for(unsigned failures:{0u,1u,2u,7u,17u,31u})for(U32 lock:{1u,0x100u,0x10000u,0x80000000u,0xffffffffu})for(unsigned mode:{0u,1u,2u})out.push_back({unsigned(out.size()),old,failures,mode,lock});return out;}
extern "C" void native_before_poll(){U64 stage=observed->control[2]++,plan=observed->control[3];U64 value=poll_word(observed->frame[0],plan&255,(plan>>8)&255,U32(plan>>16),stage);*(volatile U64 *)((char *)observed->input+HPET_OFFSET)=value;native_event(HPET_OFFSET,ACTOR_FLAG|272,value);}
extern "C" void native_after_poll(U64 sample){U64 value=after_word(observed->frame[0],U32(observed->control[3]>>16),sample);*(volatile U64 *)((char *)observed->input+HPET_OFFSET)=value;native_event(HPET_OFFSET,ACTOR_FLAG|272,value);}
static void initialize(Store &s,const Plan &p,U64){s={};memset(s.input,0xa5,sizeof(s.input));s.frame[0]=p.old;s.frame[3]=0xdeadbeef55aa88ccULL;s.frame[5]=RESULT_SENTINEL;put(s,HPET_OFFSET,(U64(p.old)<<32)|p.lock);s.control[3]=p.failures|(U64(p.mode)<<8)|(U64(p.lock)<<16);}
static std::vector<U64> normalized(const Store &s,const Plan &,U64){return {s.input,s.input+INPUT_WORDS};}
struct Model {U64 result,final,sample;unsigned attempts;};
static Model model(const Store &,const Plan &p,U64){U64 final=poll_word(p.old,p.failures,p.mode,p.lock,p.failures);return {final>>32,after_word(p.old,p.lock,final),final,p.failures+1};}
static unsigned audit(const Store &s,const Store &before,const Plan &p,bool compiled){Store wanted=before;auto m=model(before,p,0);put(wanted,HPET_OFFSET,m.final);return memcmp(s.input,wanted.input,sizeof(s.input))!=0 || (compiled && s.frame[3]!=(0xdeadbeef00000000ULL|U32(m.sample)));}
struct Original {U64 result;unsigned attempts,steps,ptrace_errors,post_attempts;};
static Original original(const Plan &p){pid_t child=fork();if(child<0)std::exit(8);if(!child){if(ptrace(PTRACE_TRACEME,0,nullptr,nullptr))_exit(8);raise(SIGSTOP);native_store.control[0]=hpet_wait_native(native_store.frame[0]);raise(SIGSTOP);_exit(0);}
 Original o={};int status;auto wait=[&](){return waitpid(child,&status,0)==child && WIFSTOPPED(status);};auto peek=[&](U64 address){errno=0;U64 value=ptrace(PTRACE_PEEKDATA,child,(void *)address,nullptr);if(errno)o.ptrace_errors++;return value;};if(!wait())o.ptrace_errors++;
 while(!o.ptrace_errors && o.steps<200000){user_regs_struct regs={};if(ptrace(PTRACE_GETREGS,child,nullptr,&regs)){o.ptrace_errors++;break;}
  if(regs.rip==(U64)&hpet_poll_site){U64 value=poll_word(p.old,p.failures,p.mode,p.lock,o.attempts);if(ptrace(PTRACE_POKEDATA,child,(void *)((U64)native_store.input+HPET_OFFSET),(void *)value))o.ptrace_errors++;o.attempts++;}
  if(regs.rip==(U64)&hpet_after_poll_site){if(o.post_attempts>=o.attempts)o.ptrace_errors++;U64 sample=poll_word(p.old,p.failures,p.mode,p.lock,o.post_attempts++),value=after_word(p.old,p.lock,sample);if(peek((U64)native_store.input+HPET_OFFSET)!=sample)o.ptrace_errors++;if(ptrace(PTRACE_POKEDATA,child,(void *)((U64)native_store.input+HPET_OFFSET),(void *)value))o.ptrace_errors++;}
  if(ptrace(PTRACE_SINGLESTEP,child,nullptr,nullptr) || !wait()){o.ptrace_errors++;break;}o.steps++;if(WSTOPSIG(status)==SIGSTOP)break;if(WSTOPSIG(status)!=SIGTRAP){o.ptrace_errors++;break;}
 }
 if(o.steps==200000)o.ptrace_errors++;o.result=peek((U64)&native_store.control[0]);for(unsigned i=0;i<sizeof(native_store.input);i+=8){U64 v=peek((U64)native_store.input+i);memcpy((char *)native_store.input+i,&v,8);}if(ptrace(PTRACE_CONT,child,nullptr,nullptr))o.ptrace_errors++;if(waitpid(child,&status,0)!=child || !WIFEXITED(status) || WEXITSTATUS(status))o.ptrace_errors++;return o;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);Store &s=native_store;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,old,failures,mode,lock,result,expected,attempts,observed_attempts,steps,post_attempts,ptrace_errors,events,backedges,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p,(U64)s.input);auto actual=original(p);U64 result=actual.result;unsigned modelErrors=audit(s,initial,p,false);auto final=normalized(s,p,(U64)s.input);
   s=initial;observed=&s;U64 traced=hpet_wait_traced(s.frame[0]);modelErrors+=audit(s,initial,p,false);
   auto clone=normalized(s,p,(U64)s.input);unsigned mismatch=final!=clone;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors || actual.ptrace_errors || actual.attempts!=expected.attempts || actual.post_attempts!=expected.attempts || s.control[2]!=actual.attempts;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.old<<','<<p.failures<<','<<p.mode<<','<<p.lock<<','<<result<<','<<expected.result<<','<<actual.attempts<<','<<s.control[2]<<','<<actual.steps<<','<<actual.post_attempts<<','<<actual.ptrace_errors<<','<<s.control[1]<<','<<edges<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::cout<<"quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors";for(unsigned i=1;i<=64;i++)std::cout<<",phase"<<i;std::cout<<'\n';std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;auto semantic=model(s,p,ADDRESS_BASE);if(semantic.result!=n.result)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,64> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256){if(e[0]==LOCAL_TAG)modelImage.frame[3]=(modelImage.frame[3]&0xffffffff00000000ULL)|U32(e[2]);else put(modelImage,e[0],e[2],(e[1]&255)>>1);}}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0 || modelImage.frame[3]!=s.frame[3];}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>64)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=audit(s,initial,p,true),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
