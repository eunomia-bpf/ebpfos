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
extern "C" int resolution_native(void *,U32,U32,U32,U32);
extern "C" int resolution_traced(void *,U32,U32,U32,U32);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if(offset>sizeof(observed->input)-width || (width!=1 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 normalized=value;
 if(pointer==1 && value)normalized=value-(U64)observed->input+ADDRESS_BASE;
 if(pointer==2 && (value&~3ULL))normalized=((value&~3ULL)-(U64)observed->input+ADDRESS_BASE)|(value&3);
 U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer<<9);observed->trace[n][2]=normalized;}
 else observed->control[0]++;
 return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer){
 U64 off=address-(U64)observed->input;
 if(pointer || width!=4 || (off!=POLICY_OFFSET+POLICY_CACHE_TARGET_OFFSET && off!=POLICY_OFFSET+POLICY_CACHE_INDEX_OFFSET)){observed->control[0]++;return;}
 memcpy((void *)address,&value,4);observed->control[2]++;U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=(width<<1)|256;observed->trace[n][2]=value;}else observed->control[0]++;
}
struct Plan {unsigned id,count,sorting,profile,target,range,relation,efficiencies;bool null_table;};
static std::vector<Plan> plans(){std::vector<Plan> out;
 for(unsigned count:{1u,2u,7u,17u,63u,257u})for(unsigned sorting=0;sorting<3;sorting++)for(unsigned profile=0;profile<3;profile++)for(unsigned target=0;target<5;target++)for(unsigned range=0;range<2;range++)for(unsigned relation=0;relation<3;relation++)for(unsigned efficiencies=0;efficiencies<2;efficiencies++)out.push_back({unsigned(out.size()),count,sorting,profile,target,range,relation,efficiencies,false});
 for(unsigned target=0;target<5;target++)for(unsigned range=0;range<2;range++)for(unsigned relation=0;relation<3;relation++)out.push_back({unsigned(out.size()),0,2,2,target,range,relation,1,true});
 return out;
}
static unsigned pick(const Store &s,const Plan &p,bool efficient){
 auto *table=s.input+TABLE_OFFSET/4;U32 target=s.frame[1],minimum=s.frame[2],maximum=s.frame[3];target=std::min(std::max(target,minimum),maximum);
 std::vector<unsigned> eligible;for(unsigned i=0;i<p.count;i++)if(table[3*i+2]!=~0u && (!efficient || !(table[3*i]&2)) && (p.sorting || (table[3*i+2]>=minimum && table[3*i+2]<=maximum)))eligible.push_back(i);
 if(eligible.empty())return p.sorting?~0u:0;
 for(unsigned i:eligible)if(table[3*i+2]==target)return i;
 auto f=[&](unsigned i){return table[3*i+2];};U32 chosen=0;bool side=false;
 if(p.relation==0){
  U32 above=~0u,below=0;for(unsigned i:eligible){if(f(i)>target)above=std::min(above,f(i));else below=std::max(below,f(i));}side=above!=~0u;chosen=side?above:below;
 }else if(p.relation==1){
  U32 below=0,above=~0u;bool found=false;for(unsigned i:eligible){if(f(i)<target){below=std::max(below,f(i));found=true;}else above=std::min(above,f(i));}side=found;chosen=side?below:above;
 }else{
  U32 diff=~0u;for(unsigned i:eligible){U32 d=f(i)>target?f(i)-target:target-f(i);if(d<diff || (d==diff && ((p.sorting==1 && f(i)<chosen) || (p.sorting!=1 && f(i)>chosen)))){diff=d;chosen=f(i);}}
 }
 bool last=!p.sorting?p.relation!=2:p.relation==0?(p.sorting==1?!side:side):p.relation==1?(p.sorting==1?side:!side):(p.sorting==1?chosen<target:chosen>target);
 unsigned index=~0u;for(unsigned i:eligible)if(f(i)==chosen){if(index==~0u || last)index=i;}return index;
}
static U64 initialize(Store &s,const Plan &p,U64 base){
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;s.frame[0]=base+POLICY_OFFSET;
 U32 target[5]={0,250,500,750,1500};s.frame[1]=target[p.target];s.frame[2]=p.range?300:0;s.frame[3]=(p.range?800:1200)|((U64)(p.relation|(p.efficiencies?4:0))<<32);
 U64 ptr=p.null_table?0:base+TABLE_OFFSET;memcpy((unsigned char *)s.input+POLICY_OFFSET+POLICY_TABLE_OFFSET,&ptr,8);s.input[(POLICY_OFFSET+POLICY_SORT_OFFSET)/4]=p.sorting;((unsigned char *)s.input)[POLICY_OFFSET+POLICY_EFFICIENT_OFFSET]=p.efficiencies;
 s.input[(POLICY_OFFSET+POLICY_CACHE_TARGET_OFFSET)/4]=CACHE_SENTINEL;s.input[(POLICY_OFFSET+POLICY_CACHE_INDEX_OFFSET)/4]=CACHE_SENTINEL;
 auto *words=s.input+TABLE_OFFSET/4;std::vector<U32> frequencies;for(unsigned i=0;i<p.count;i++)frequencies.push_back(100+100*((i*7)%11));
 if(p.sorting==1)std::sort(frequencies.begin(),frequencies.end());else if(p.sorting==2)std::sort(frequencies.begin(),frequencies.end(),std::greater<U32>());
 for(unsigned i=0;i<p.count;i++){words[3*i]=p.profile==0?0:p.profile==1?2:(i&1)?2:0;words[3*i+1]=0x88776655u-i;words[3*i+2]=p.profile==2 && i%4==1 && i+1<p.count?~0u:frequencies[i];}
 words[3*p.count]=2;words[3*p.count+1]=0xfeedabadu;words[3*p.count+2]=0xfffffffeu;words[3*(p.count+1)+2]=target[p.target];
 return std::min(std::max(target[p.target],(U32)s.frame[2]),(U32)s.frame[3]);
}
static U64 expect(Store &s,const Plan &p){
 U32 target=std::min(std::max((U32)s.frame[1],(U32)s.frame[2]),(U32)s.frame[3]);if(p.null_table)return target;
 unsigned index=pick(s,p,p.sorting && p.efficiencies);if(p.sorting && p.efficiencies && (index==~0u || s.input[TABLE_OFFSET/4+3*index+2]<(U32)s.frame[2] || s.input[TABLE_OFFSET/4+3*index+2]>(U32)s.frame[3]))index=pick(s,p,false);
 if(index>=p.count)std::abort();s.input[(POLICY_OFFSET+POLICY_CACHE_INDEX_OFFSET)/4]=index;s.input[(POLICY_OFFSET+POLICY_CACHE_TARGET_OFFSET)/4]=target;return s.input[TABLE_OFFSET/4+3*index+2];
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events,index,target;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);alignas(64) static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,rows,sorting,profile,target,range,relation,efficiencies,null_table,result,traced,expected,events,stores,index,cached_target,input_errors,errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input);Store initial=s,final=s;U64 ref=expect(final,p);
   U64 original=(U64)resolution_native((void *)s.frame[0],(U32)s.frame[1],(U32)s.frame[2],(U32)s.frame[3],(U32)(s.frame[3]>>32));unsigned inputErrors=memcmp(final.input,s.input,sizeof(s.input))!=0;memcpy(s.input,initial.input,sizeof(s.input));
   observed=&s;U64 traced=(U64)resolution_traced((void *)s.frame[0],(U32)s.frame[1],(U32)s.frame[2],(U32)s.frame[3],(U32)(s.frame[3]>>32));inputErrors+=memcmp(final.input,s.input,sizeof(s.input))!=0;
   bool bad=original!=ref || traced!=original || inputErrors || s.control[0] || s.control[2]!=(p.null_table?0:2) || s.control[1]>TRACE_EVENTS;errors+=bad;
   auto normalized=[](U64 v){return v;};
   oracle<<p.id<<' '<<normalized(original)<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<' '<<s.input[(POLICY_OFFSET+POLICY_CACHE_INDEX_OFFSET)/4]<<' '<<s.input[(POLICY_OFFSET+POLICY_CACHE_TARGET_OFFSET)/4]<<'\n';
   std::cout<<p.id<<','<<p.count<<','<<p.sorting<<','<<p.profile<<','<<p.target<<','<<p.range<<','<<p.relation<<','<<p.efficiencies<<','<<p.null_table<<','<<original<<','<<traced<<','<<ref<<','<<s.control[1]<<','<<s.control[2]<<','<<s.input[(POLICY_OFFSET+POLICY_CACHE_INDEX_OFFSET)/4]<<','<<s.input[(POLICY_OFFSET+POLICY_CACHE_TARGET_OFFSET)/4]<<','<<inputErrors<<','<<bad<<'\n' ;
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;if(!(oracle>>o.index>>o.target))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,events,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1,phase2,phase3,phase4,phase5,phase6,phase7,phase8,phase9,phase10,phase11,phase12,phase13,phase14,phase15,phase16");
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
   initialize(s,p,ADDRESS_BASE);Store final=s;U64 ref=expect(final,p);const auto &n=expected[p.id];if(ref!=n.result || final.input[(POLICY_OFFSET+POLICY_CACHE_INDEX_OFFSET)/4]!=n.index || final.input[(POLICY_OFFSET+POLICY_CACHE_TARGET_OFFSET)/4]!=n.target)return 3;
   Store initial=s;unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,inputErrors=0;std::array<unsigned,16> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<65536) {
    status=enter();U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     inputErrors+=memcmp(status?final.input:initial.input,s.input,sizeof(s.input))!=0;
    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL || s.input[(POLICY_OFFSET+POLICY_CACHE_INDEX_OFFSET)/4]!=CACHE_SENTINEL || s.input[(POLICY_OFFSET+POLICY_CACHE_TARGET_OFFSET)/4]!=CACHE_SENTINEL;if(s.frame[4]<1 || s.frame[4]>16)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   inputErrors+=memcmp(final.input,s.input,sizeof(s.input))!=0;
   unsigned accessErrors=s.control[0]+(s.control[2]!=(p.null_table?0:2));Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;
   for(unsigned value:phases)std::cout<<','<<value;
   std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
