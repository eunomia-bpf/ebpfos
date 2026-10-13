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
#include <set>
#include <charconv>
#include "fixture.h"
#include <climits>
extern "C" bool overmount_native(void *,void *,void *);
extern "C" bool overmount_traced(void *,void *,void *);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 off=address-(U64)observed->input,value=0;
 if((width!=4 && width!=8) || off>INPUT_BYTES-width){observed->control[0]++;return 0;}
 memcpy(&value,observed->input+off,width);U64 saved=pointer && value?value-(U64)observed->input+ADDRESS_BASE:value;
 U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=(width<<1)|(pointer<<9);observed->trace[n][2]=saved;}else observed->control[0]++;
 return value;
}
static void put(Store &s,unsigned offset,U64 value,unsigned width=8){memcpy(s.input+offset,&value,width);}
struct Plan {unsigned id,length,flags,kind;int group,match;bool rootMatch,duplicate,alias,gatedNull;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned length,unsigned flags,int group,int match,bool rootMatch,unsigned kind=0,bool duplicate=false,bool alias=false,bool gatedNull=false){out.push_back({unsigned(out.size()),length,flags,kind,group,match,rootMatch,duplicate,alias,gatedNull});};
 for(unsigned length:{1u,2u,7u,17u,65u,257u})for(unsigned flags:{0u,1u,2u,3u,0xffffffffu})for(int group:{0,1,-1,INT_MIN,INT_MAX})for(bool root:{false,true})for(int match:{-1,0,int(length/2),int(length)-1})add(length,flags,group,match,root);
 for(unsigned length:{7u,17u,65u,257u})for(int group:{1,-1})for(int match:{0,int(length/2)})add(length,1,group,match,true,1,true);
 for(unsigned length:{1u,7u,65u,257u})for(int group:{0,1,-1})for(bool root:{false,true})add(length,1,group,-1,root,2,false,true);
 for(unsigned flags:{0u,2u})for(int group:{0,1,-1})add(17,flags,group,-1,true,3,false,false,true);
 return out;
}
static U64 initialize(Store &s,const Plan &p,U64 base) {
 if(p.length>MAX_NODES)std::abort();s={};memset(s.input,0xa7,INPUT_BYTES);s.frame[5]=RESULT_SENTINEL;
 auto address=[&](unsigned i){return base+MOUNT_OFFSET+MOUNT_STRIDE*i;};
 U64 from=p.alias?address(0):base+FROM_OFFSET;
 s.frame[0]=from;s.frame[1]=p.gatedNull?0:address(0);s.frame[2]=p.gatedNull?0:base+MP_OFFSET;
 put(s,unsigned(from-base)+FLAGS_OFFSET,p.flags,4);put(s,unsigned(from-base)+GROUP_OFFSET,unsigned(p.group),4);
 put(s,MP_OFFSET+16,base+DENTRY_OFFSET);put(s,MOUNT_OFFSET+ROOT_OFFSET,base+(p.rootMatch?DENTRY_OFFSET:OTHER_DENTRY_OFFSET));
 for(unsigned i=0;i<p.length;i++) {
  unsigned off=MOUNT_OFFSET+MOUNT_STRIDE*i;int group=p.group==1?2:1;
  if(int(i)==p.match || (p.duplicate && i+1==p.length))group=p.group;
  if(p.alias && i==0)group=p.group;
  put(s,off+GROUP_OFFSET,unsigned(group),4);put(s,off+MASTER_OFFSET,i+1<p.length?address(i+1):0);
 }
 if(!(p.flags&1) || !p.rootMatch || !p.group)return 0;
 return p.match>=0 || p.duplicate || p.alias;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);alignas(64) static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,length,flags,group,match,root_match,duplicate,alias,gated_null,result,traced_result,expected,events,input_errors,errors");
  for(const auto &p:cases) {
   U64 ref=initialize(s,p,(U64)s.input);std::array<unsigned char,INPUT_BYTES> before;std::copy(std::begin(s.input),std::end(s.input),before.begin());
   U64 original=overmount_native((void *)s.frame[0],(void *)s.frame[1],(void *)s.frame[2]);observed=&s;
   U64 traced=overmount_traced((void *)s.frame[0],(void *)s.frame[1],(void *)s.frame[2]);unsigned inputErrors=!std::equal(before.begin(),before.end(),std::begin(s.input));
   unsigned bad=original!=ref || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.length<<','<<p.flags<<','<<p.group<<','<<p.match<<','<<p.rootMatch<<','<<p.duplicate<<','<<p.alias<<','<<p.gatedNull<<','<<original<<','<<traced<<','<<ref<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
  }
  return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,events,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=6;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0;
  for(const auto &p:cases) {
   U64 ref=initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];if(ref!=n.result)return 3;
   Store initial=s;unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,inputErrors=0;std::array<unsigned,1> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<65536) {
    status=enter();U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;
    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>1)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;
   unsigned accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;
   for(unsigned value:phases)std::cout<<','<<value;
   std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
