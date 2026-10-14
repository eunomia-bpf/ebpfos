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
extern "C" bool data_tail_native(void *,U64);
extern "C" bool data_tail_traced(void *,U64);
extern "C" {Store native_store={};}
static Store *observed;
extern "C" void native_edge(U64 phase){U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=phase;observed->trace[n][1]=0;observed->trace[n][2]=0;}else observed->control[0]++;}
static void observation(U64 address,U64 width,U64 value,U64 supplied,bool write,U64 volatility=0) {
 U64 offset=address-(U64)observed->input;unsigned kind=supplied;U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=volatility|(width<<1)|(write?256:0)|(U64(kind)<<9);observed->trace[n][2]=kind && value?value-(U64)observed->input+ADDRESS_BASE:value;}else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer,U64 volatility) {
 U64 off=address-(U64)observed->input,value=0;
 if(off==TAIL_OFFSET && volatility){U64 n=observed->control[6]++;if(n && observed->control[3]==4){memcpy((char *)observed->input+TAIL_OFFSET,&observed->control[7],8);observation(address,8,observed->control[7],0,true,ACTOR_FLAG);}}
 if(off>sizeof(observed->input)-8 || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);observation(address,width,value,pointer,false,volatility);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer,U64 volatility) {
 U64 off=address-(U64)observed->input;
 if(off>sizeof(observed->input)-8 || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return;}
 memcpy((void *)address,&value,width);observation(address,width,value,pointer,true,volatility);
}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}

extern "C" char data_tail_cas_site_0,data_tail_cas_site_1,data_tail_reload_site;
extern "C" void *native_region(U64 off){return (char *)observed->input+off;}
struct Plan {unsigned id,n,profile,mode,wrap,shortcut;};
static std::vector<Plan> plans(){std::vector<Plan> out;for(unsigned n:{0u,1u,2u,7u,17u,31u})for(unsigned profile=0;profile<8;profile++)for(unsigned mode=0;mode<5;mode++)for(unsigned wrap=0;wrap<2;wrap++){if(!n && (profile || mode))continue;out.push_back({unsigned(out.size()),n,profile,mode,wrap,0});}for(unsigned shortcut=1;shortcut<=4;shortcut++)for(unsigned profile=0;profile<8;profile++)for(unsigned wrap=0;wrap<2;wrap++)out.push_back({unsigned(out.size()),7,profile,0,wrap,shortcut});return out;}
static U64 get(const Store &s,unsigned off,unsigned width=8){U64 v=0;memcpy(&v,(const char *)s.input+off,width);return v;}
static U64 start(const Plan &p){return p.wrap?0xffffffffffffff80ULL:0;}
static U64 ident(const Plan &p,unsigned i){return ((p.wrap?ID_MASK-3:60)+i)&ID_MASK;}
static U64 target(const Plan &p){U64 base=start(p);return p.shortcut==1?base+p.n*16+1:p.shortcut==2?base-16:p.shortcut==3?base+1040:p.shortcut==4?base+p.n*16-2:base+p.n*16;}
static U64 badnext(const Plan &p){return start(p)+(p.n/2+1)*16;}
static void initialize(Store &s,const Plan &p,U64 base){s={};memset(s.input,0xa5,sizeof(s.input));s.frame[0]=base;s.frame[1]=target(p);s.frame[5]=RESULT_SENTINEL;put(s,0,6,4);put(s,8,base+DESC_OFFSET);put(s,16,0);put(s,48,10,4);put(s,56,base+DATA_OFFSET);put(s,64,start(p)+p.n*16);put(s,TAIL_OFFSET,start(p));put(s,SCRATCH_OFFSET,0);s.control[3]=p.mode;s.control[7]=badnext(p);
 for(unsigned i=0;i<p.n;i++){U64 begin=start(p)+i*16,id=ident(p,i);unsigned off=DESC_OFFSET+(id&63)*24,state=p.profile==1?3:p.profile==2?(i&1?3:2):2;U64 storedId=id,storedBegin=begin;if(i==p.n/2){if(p.profile==3)state=0;if(p.profile==4)state=1;if(p.profile==5)storedId=(id+64)&ID_MASK;if(p.profile==6 || p.profile==7)storedBegin+=16;if(p.profile==7)state=3;}put(s,off,storedId|(U64(state)<<62));put(s,off+8,storedBegin);put(s,off+16,begin+16);put(s,DATA_OFFSET+(begin&1023),id);}
}
static std::vector<U32> normalized(const Store &s,const Plan &,U64 base){std::vector<U32> v(s.input,s.input+INPUT_WORDS);for(unsigned off:{8u,56u}){U64 value=get(s,off)-base+ADDRESS_BASE;memcpy((char *)v.data()+off,&value,8);}return v;}
struct Model {U64 result;unsigned tailAttempts,descAttempts,reloads,actors,descWrites,tailWrites,outerEdges,innerEdges;std::vector<U32> final;};
static Model model(const Store &before,const Plan &p,U64 base){Store image=before;Model m={};U64 wanted=target(p),tail=get(image,TAIL_OFFSET);auto more=[&](U64 current){return U64(wanted-current-1)<1024;};auto finish=[&](U64 result){m.result=result;m.final=normalized(image,p,base);return m;};if(wanted&1 || !more(tail))return finish(1);
 for(unsigned guard=0;guard<64;guard++){put(image,SCRATCH_OFFSET,0);U64 cursor=tail;bool valid=true;
  for(unsigned inner=0;inner<64;inner++){U64 id=get(image,DATA_OFFSET+(cursor&1023));unsigned off=DESC_OFFSET+(id&63)*24;U64 sv=get(image,off);int state=(sv&ID_MASK)==id?int(sv>>62):-1;put(image,SCRATCH_OFFSET,sv);if(state!=2 && state!=3){valid=false;break;}U64 begin=get(image,off+8),next=get(image,off+16);if(begin!=cursor){valid=false;break;}if(state==2){m.descAttempts++;U64 expected=id|(2ULL<<62),desired=id|(3ULL<<62);if(p.mode==3){put(image,off,desired);m.actors++;}else{if(get(image,off)!=expected)std::exit(9);put(image,off,desired);m.descWrites++;}}cursor=next;if(!more(cursor))break;m.innerEdges++;if(inner==63)std::exit(9);}
  if(!valid){m.reloads++;if(p.mode==4){put(image,TAIL_OFFSET,badnext(p));m.actors++;}U64 observedTail=get(image,TAIL_OFFSET);if(observedTail==tail)return finish(0);tail=observedTail;}
  else{unsigned stage=m.tailAttempts++;if((p.mode==1 || p.mode==2) && stage<(p.mode==1?1u:3u)){put(image,TAIL_OFFSET,tail+16);m.actors++;}U64 old=get(image,TAIL_OFFSET);if(old==tail){put(image,TAIL_OFFSET,cursor);m.tailWrites++;return finish(1);}tail=old;}
  if(!more(tail))return finish(1);m.outerEdges++;
 }std::exit(9);
}
static unsigned audit(const Store &s,const Store &before,const Plan &p,bool scratch){auto wanted=model(before,p,ADDRESS_BASE).final;auto actual=normalized(s,p,ADDRESS_BASE);if(!scratch){for(unsigned i=SCRATCH_OFFSET/4;i<(SCRATCH_OFFSET+SCRATCH_BYTES)/4;i++)wanted[i]=actual[i];}return actual!=wanted;}
extern "C" void native_before_cas(U64 address,U64 expected,U64 desired){U64 off=address-(U64)observed->input;bool tail=off==TAIL_OFFSET;U64 stage=observed->control[tail?4:5]++,mode=observed->control[3];observed->control[2]++;if((tail && (mode==1 || mode==2) && stage<(mode==1?1:3)) || (!tail && mode==3)){U64 value=tail?expected+16:desired;memcpy((void *)address,&value,8);observation(address,8,value,0,true,ACTOR_FLAG);}}
extern "C" void native_after_cas(U64 address,U64 expected,U64 desired,U64 old,U64 success){observation(address,8,expected,0,false,EXPECT_FLAG);observation(address,8,desired,0,false,DESIRED_FLAG);observation(address,8,old,0,false,OBSERVED_FLAG);if(success)observation(address,8,desired,0,true);if(bool(success)!=(expected==old))observed->control[0]++;}
struct Original {U64 result;unsigned tailAttempts,descAttempts,reloads,steps,ptrace_errors;};
static Original original(const Plan &p){pid_t child=fork();if(child<0)std::exit(8);if(!child){if(ptrace(PTRACE_TRACEME,0,nullptr,nullptr))_exit(8);raise(SIGSTOP);native_store.control[0]=data_tail_native((void *)native_store.frame[0],native_store.frame[1]);raise(SIGSTOP);_exit(0);}
 Original o={};int status;auto wait=[&](){return waitpid(child,&status,0)==child && WIFSTOPPED(status);};auto peek=[&](U64 address){errno=0;U64 value=ptrace(PTRACE_PEEKDATA,child,(void *)address,nullptr);if(errno)o.ptrace_errors++;return value;};auto poke=[&](unsigned off,U64 value){if(ptrace(PTRACE_POKEDATA,child,(char *)native_store.input+off,(void *)value))o.ptrace_errors++;};if(!wait())o.ptrace_errors++;
 while(!o.ptrace_errors && o.steps<500000){user_regs_struct regs={};if(ptrace(PTRACE_GETREGS,child,nullptr,&regs)){o.ptrace_errors++;break;}
  if(regs.rip==(U64)&data_tail_cas_site_0){o.descAttempts++;if(p.mode==3)poke(DESC_OFFSET+(regs.rax&63)*24,regs.rax|(3ULL<<62));}
  if(regs.rip==(U64)&data_tail_cas_site_1){unsigned stage=o.tailAttempts++;if((p.mode==1 || p.mode==2) && stage<(p.mode==1?1u:3u))poke(TAIL_OFFSET,regs.rax+16);}
  if(regs.rip==(U64)&data_tail_reload_site){o.reloads++;if(p.mode==4)poke(TAIL_OFFSET,badnext(p));}
  if(ptrace(PTRACE_SINGLESTEP,child,nullptr,nullptr) || !wait()){o.ptrace_errors++;break;}o.steps++;if(WSTOPSIG(status)==SIGSTOP)break;if(WSTOPSIG(status)!=SIGTRAP){o.ptrace_errors++;break;}
 }
 if(o.steps==500000)o.ptrace_errors++;o.result=peek((U64)&native_store.control[0]);for(unsigned i=0;i<sizeof(native_store.input);i+=8){U64 v=peek((U64)native_store.input+i);memcpy((char *)native_store.input+i,&v,8);}if(ptrace(PTRACE_CONT,child,nullptr,nullptr))o.ptrace_errors++;if(waitpid(child,&status,0)!=child || !WIFEXITED(status) || WEXITSTATUS(status))o.ptrace_errors++;return o;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);Store &s=native_store;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,records,profile,mode,wrap,shortcut,result,expected,tail_attempts,descriptor_attempts,reloads,steps,actors,descriptor_writes,tail_writes,outer_edges,inner_edges,ptrace_errors,events,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p,(U64)s.input);auto actual=original(p);U64 result=actual.result;unsigned modelErrors=audit(s,initial,p,false);auto final=normalized(s,p,(U64)s.input);
   s=initial;observed=&s;U64 traced=U32(data_tail_traced((void *)s.frame[0],s.frame[1]));modelErrors+=audit(s,initial,p,true);
   auto clone=normalized(s,p,(U64)s.input);for(unsigned i=SCRATCH_OFFSET/4;i<(SCRATCH_OFFSET+SCRATCH_BYTES)/4;i++)clone[i]=final[i];unsigned mismatch=final!=clone;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 outer=0,inner=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1]){if(s.trace[i][0]==1)outer++;else if(s.trace[i][0]==2)inner++;else traceErrors++;}
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors || actual.ptrace_errors || actual.tailAttempts!=expected.tailAttempts || actual.descAttempts!=expected.descAttempts || actual.reloads!=expected.reloads || s.control[4]!=actual.tailAttempts || s.control[5]!=actual.descAttempts || outer!=expected.outerEdges || inner!=expected.innerEdges;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.n<<','<<p.profile<<','<<p.mode<<','<<p.wrap<<','<<p.shortcut<<','<<result<<','<<expected.result<<','<<actual.tailAttempts<<','<<actual.descAttempts<<','<<actual.reloads<<','<<actual.steps<<','<<expected.actors<<','<<expected.descWrites<<','<<expected.tailWrites<<','<<outer<<','<<inner<<','<<actual.ptrace_errors<<','<<s.control[1]<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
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
