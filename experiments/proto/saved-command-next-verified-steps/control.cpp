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
#include "cases.h"
#include <climits>
#include <memory>
extern "C" void *reference_native(void *,void *,void *);
extern "C" void *reference_traced(void *,void *,void *);
extern "C" {void *probe_savedcmd_native;}

static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 bool global=address==(U64)&probe_savedcmd_native;U64 off=global?GLOBAL_OFFSET:address-(U64)observed->input,value=0;
 if((width!=4 && width!=8) || off>INPUT_BYTES-width){observed->control[0]++;return 0;}
 memcpy(&value,global?(void *)&probe_savedcmd_native:(void *)(observed->input+off),width);U64 saved=pointer && value?(value-(U64)observed->input+ADDRESS_BASE):value;
 U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=(width<<1)|(pointer<<9);observed->trace[n][2]=saved;}else observed->control[0]++;
 return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer){
 U64 off=address-(U64)observed->input;
 if(width!=8 || off!=POS_OFFSET || pointer!=0){observed->control[0]++;return;}
 memcpy(observed->input+off,&value,8);
 U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=(width<<1)|256;observed->trace[n][2]=value;}else observed->control[0]++;
}
static bool sourceSame(const Store &a,const Store &b){return !memcmp(a.input,b.input,POS_OFFSET)&&!memcmp(a.input+POS_OFFSET+8,b.input+POS_OFFSET+8,INPUT_BYTES-POS_OFFSET-8);}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,position,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);alignas(64) static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,length,start,initial_position,count,null_seq,result,traced_result,expected,position,expected_position,events,input_errors,errors");
  for(const auto &p:cases) {
   U64 base=(U64)s.input;initialize(s,p,base);Store before=s;U64 ref=expected(p);probe_savedcmd_native=(void *)(base+SAVED_OFFSET);
   U64 original=(U64)reference_native((void *)s.frame[0],(void *)s.frame[1],(void *)s.frame[2]);if(original)original=original-base+ADDRESS_BASE;
   U64 originalPos=get(s,POS_OFFSET);bool unchanged=sourceSame(before,s) && probe_savedcmd_native==(void *)(base+SAVED_OFFSET);
   initialize(s,p,base);observed=&s;probe_savedcmd_native=(void *)(base+SAVED_OFFSET);
   U64 traced=(U64)reference_traced((void *)s.frame[0],(void *)s.frame[1],(void *)s.frame[2]);if(traced)traced=traced-base+ADDRESS_BASE;
   U64 position=get(s,POS_OFFSET),wanted=p.position+1;unsigned inputErrors=!unchanged || !sourceSame(before,s) || probe_savedcmd_native!=(void *)(base+SAVED_OFFSET);
   unsigned bad=original!=ref || traced!=original || originalPos!=position || position!=wanted || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<position<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.length<<','<<p.start<<','<<p.position<<','<<p.count<<','<<p.nullSeq<<','<<original<<','<<traced<<','<<ref<<','<<position<<','<<wanted<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
  }
  return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> oracleCases;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.position>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;oracleCases.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,position,expected_position,events,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,pending_position_errors,position_errors,phase1");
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
   initialize(s,p,ADDRESS_BASE);U64 ref=expected(p);const auto &n=oracleCases[p.id];if(ref!=n.result)return 3;
   auto initial=std::make_unique<Store>(s);unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,pendingPositionErrors=0,inputErrors=0;std::array<unsigned,1> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<65536) {
    status=enter();U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     inputErrors+=!sourceSame(*initial,s);
    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;pendingPositionErrors+=get(s,POS_OFFSET)!=p.position+1;if(s.frame[4]<1 || s.frame[4]>1)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],position=get(s,POS_OFFSET),events=s.control[1];unsigned positionErrors=position!=n.position;unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   inputErrors+=!sourceSame(*initial,s);
   unsigned accessErrors=s.control[0];auto complete=std::make_unique<Store>(s);unsigned doneErrors=enter()!=1 || memcmp(&s,complete.get(),sizeof(s));s.frame[4]=99;auto invalid=std::make_unique<Store>(s);unsigned invalidErrors=enter()!=2 || memcmp(&s,invalid.get(),sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors+pendingPositionErrors+positionErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<position<<','<<n.position<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<','<<pendingPositionErrors<<','<<positionErrors;
   for(unsigned value:phases)std::cout<<','<<value;
   std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
