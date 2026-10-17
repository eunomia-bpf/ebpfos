// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <zlib.h>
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
extern "C" int reference_native(void *,int,unsigned,void *,int);
extern "C" int reference_traced(void *,int,unsigned,void *,int);


static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 table=(U64)probe_utf8_table_native;bool global=address>=table && address<table+TABLE_BYTES;
 U64 off=global?TABLE_OFFSET+address-table:address-(U64)observed->input,value=0;
 if((width!=1 && width!=2 && width!=4 && width!=8) || off>INPUT_BYTES-width){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);
 U64 saved=pointer && value?value-(U64)observed->input+ADDRESS_BASE:value;
 U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=(width<<1)|(pointer<<9);observed->trace[n][2]=saved;}else observed->control[0]++;
 return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer){
 U64 off=address-(U64)observed->input;
 if(width!=1 || off<OUTPUT_OFFSET || off>=OUTPUT_OFFSET+OUTPUT_BYTES || pointer!=0){observed->control[0]++;return;}
 observed->input[off]=value;
 U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=258;observed->trace[n][2]=value;}else observed->control[0]++;
}
static bool sourceSame(const Store &a,const Store &b){return !memcmp(a.input,b.input,OUTPUT_OFFSET)&&!memcmp(a.input+OUTPUT_OFFSET+OUTPUT_BYTES,b.input+OUTPUT_OFFSET+OUTPUT_BYTES,INPUT_BYTES-OUTPUT_OFFSET-OUTPUT_BYTES);}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::array<unsigned char,OUTPUT_BYTES> output;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);alignas(64) static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");gzFile initials=gzopen("/output/initial.bin.z","wb");if(!initials)return 3;puts("id,kind,endian,inlen,maxout,units,null_input,null_output,result,traced_result,expected,events,input_errors,output_errors,errors");
  for(const auto &p:cases) {
   U64 base=(U64)s.input;initialize(s,p,base);Store before=s;U64 initialId=p.id;gzwrite(initials,&initialId,8);gzwrite(initials,s.input,INPUT_BYTES);auto model=expected(p);
   U64 original=reference_native((void *)s.frame[0],p.inlen,p.endian,(void *)s.frame[3],p.maxout);
   std::array<unsigned char,OUTPUT_BYTES> originalOutput;memcpy(originalOutput.data(),s.input+OUTPUT_OFFSET,OUTPUT_BYTES);bool unchanged=sourceSame(before,s);
   initialize(s,p,base);observed=&s;
   U64 traced=reference_traced((void *)s.frame[0],p.inlen,p.endian,(void *)s.frame[3],p.maxout);
   std::array<unsigned char,OUTPUT_BYTES> wanted;wanted.fill(0xa5);std::copy(model.begin(),model.end(),wanted.begin());
   unsigned inputErrors=!unchanged || !sourceSame(before,s),outputErrors=originalOutput!=wanted || memcmp(originalOutput.data(),s.input+OUTPUT_OFFSET,OUTPUT_BYTES);
   unsigned bad=original!=model.size() || traced!=original || inputErrors || outputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(unsigned char byte:originalOutput)oracle<<' '<<unsigned(byte);for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.endian<<','<<p.inlen<<','<<p.maxout<<','<<p.units.size()<<','<<p.nullInput<<','<<p.nullOutput<<','<<original<<','<<traced<<','<<model.size()<<','<<s.control[1]<<','<<inputErrors<<','<<outputErrors<<','<<bad<<'\n';
  }
  gzclose(initials);return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> oracleCases;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  for(auto &byte:o.output){unsigned v;if(!(oracle>>v)||v>255)return 3;byte=v;}
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;oracleCases.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("variant,id,result,oracle,events,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,pending_output_errors,output_errors,phase1,phase2,phase3,phase4");
 std::ofstream admission("/output/admission.csv");admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";
 gzFile snapshots=gzopen("/output/pending.bin.z","wb"),histories=gzopen("/output/histories.bin.z","wb");if(!snapshots || !histories)return 4;
 for(unsigned q:{0u,1u,2u,3u}) {
  std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  auto run=[&](){bpf_test_run_opts test={};test.sz=sizeof(test);if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0;
  for(const auto &p:cases) {
   initialize(s,p,ADDRESS_BASE);U64 ref=expected(p).size();auto n=oracleCases[p.id];if(q>=2){std::vector<U64> filtered;for(U64 i=0;i<n.events;i++){auto off=n.trace[i*3];if(off<TABLE_OFFSET || off>=TABLE_OFFSET+TABLE_BYTES)filtered.insert(filtered.end(),n.trace.begin()+i*3,n.trace.begin()+i*3+3);}n.trace=std::move(filtered);n.events=n.trace.size()/3;}if(ref!=n.result)return 3;
   auto initial=std::make_unique<Store>(s);unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,pendingOutputErrors=0,inputErrors=0;std::array<unsigned,4> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<65536) {
    status=enter();U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     inputErrors+=!sourceSame(*initial,s);
    }
    std::array<unsigned char,OUTPUT_BYTES> wanted;wanted.fill(0xa5);
    for(U64 i=0;i<count && i<n.events;i++)if(n.trace[3*i+1]&256){U64 off=n.trace[3*i];if(off<OUTPUT_OFFSET || off>=OUTPUT_OFFSET+OUTPUT_BYTES)prefixErrors++;else wanted[off-OUTPUT_OFFSET]=n.trace[3*i+2];}
    pendingOutputErrors+=memcmp(wanted.data(),s.input+OUTPUT_OFFSET,OUTPUT_BYTES)!=0;
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>4)prefixErrors++;else phases[s.frame[4]-1]++;if(q==3){U64 h[3]={q,p.id,count};gzwrite(snapshots,h,sizeof(h));gzwrite(snapshots,s.frame,sizeof(s.frame));gzwrite(snapshots,s.input,INPUT_BYTES);}}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned outputErrors=memcmp(n.output.data(),s.input+OUTPUT_OFFSET,OUTPUT_BYTES)!=0;unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   inputErrors+=!sourceSame(*initial,s);U64 h[3]={q,p.id,events};gzwrite(histories,h,sizeof(h));gzwrite(histories,s.trace,std::min<U64>(events,TRACE_EVENTS)*24);gzwrite(histories,s.input,INPUT_BYTES);
   unsigned accessErrors=s.control[0];auto complete=std::make_unique<Store>(s);unsigned doneErrors=enter()!=1 || memcmp(&s,complete.get(),sizeof(s));s.frame[4]=99;auto invalid=std::make_unique<Store>(s);unsigned invalidErrors=enter()!=2 || memcmp(&s,invalid.get(),sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors+pendingOutputErrors+outputErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<','<<pendingOutputErrors<<','<<outputErrors;
   for(unsigned value:phases)std::cout<<','<<value;
   std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 gzclose(snapshots);gzclose(histories);std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
