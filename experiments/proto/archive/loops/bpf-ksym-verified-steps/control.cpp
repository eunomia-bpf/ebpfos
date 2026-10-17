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
extern "C" void *ksym_native(U64);
extern "C" void *ksym_traced(U64);
extern "C" {alignas(64) unsigned char bpf_tree[INPUT_BYTES];}
static Store *observed;
static U64 normalize(U64 v){return v?v-(U64)bpf_tree+ADDRESS_BASE:0;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer){
 U64 off=address-(U64)bpf_tree,value=0;
 if(off>INPUT_BYTES-width || (width!=4 && width!=8)){observed->control[4]++;return 0;}
 writer_before(bpf_tree,observed->control,off,width);memcpy(&value,(void *)address,width);
 U64 n=observed->control[5]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=(width<<1)|(pointer<<9);observed->trace[n][2]=pointer?normalize(value):value;}
 else observed->control[4]++;
 return value;
}
struct Plan {unsigned id,count,shape,query,retries;U32 sequence;};
static std::vector<Plan> plans(){std::vector<Plan> out;
 for(unsigned count:{0u,1u,3u,7u,31u,63u})for(unsigned shape=0;shape<3;shape++)for(unsigned query=0;query<12;query++)for(unsigned retries:{0u,1u,7u})for(U32 sequence:{0u,1u,0xfffffffeu,0xffffffffu})out.push_back({unsigned(out.size()),count,shape,query,retries,sequence});
 return out;
}
static U64 key_for(const Plan &p){
 U64 middle=0x100000+64*(p.count/2),last=0x100000+64*(p.count?p.count-1:0);
 U64 keys[]={0,0xfffff,0x100000,0x10001f,0x100020,middle,middle+31,last+31,last+32,0x200000,0x200000+64*(p.count/2)+31,~0ULL};
 return keys[p.query];
}
static int build_tree(unsigned char *bytes,const std::vector<unsigned> &indices,unsigned lo,unsigned hi,unsigned shape,unsigned generation,unsigned copy,U64 base){
 if(lo==hi)return -1;unsigned mid=shape==1?lo:shape==2?hi-1:(lo+hi)/2,index=indices[mid];
 int left=build_tree(bytes,indices,lo,mid,shape,generation,copy,base),right=build_tree(bytes,indices,mid+1,hi,shape,generation,copy,base);
 unsigned node=object_offset(generation,index)+NODE_OFFSET+24*copy;
 put64(bytes,node,0);put64(bytes,node+8,right<0?0:base+object_offset(generation,right)+NODE_OFFSET+24*copy);put64(bytes,node+16,left<0?0:base+object_offset(generation,left)+NODE_OFFSET+24*copy);
 return index;
}
static U64 lookup(const Store &s,unsigned generation,unsigned copy){
 auto *bytes=(const unsigned char *)s.input;U64 base=s.control[7],node=s.control[10+2*generation+copy],key=s.frame[0];
 while(node){unsigned object=node-base-NODE_OFFSET-24*copy;U64 start=get64(bytes,object),end=get64(bytes,object+8);if(key<start)node=get64(bytes,node-base+16);else if(key>end)node=get64(bytes,node-base+8);else return ADDRESS_BASE+object;}
 return 0;
}
static U64 initialize(Store &s,const Plan &p,U64 base){
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;s.frame[0]=key_for(p);s.control[0]=p.retries;s.control[1]=p.sequence;s.control[7]=base;
 auto *bytes=(unsigned char *)s.input;put32(bytes,0,p.sequence);
 for(unsigned g=0;g<2;g++){
  for(unsigned i=0;i<p.count;i++){unsigned off=object_offset(g,i);put64(bytes,off,0x100000+0x100000*g+64*i);put64(bytes,off+8,0x100000+0x100000*g+64*i+31);}
  for(unsigned copy=0;copy<2;copy++){
   std::vector<unsigned> indices;for(unsigned i=0;i<p.count;i++)if(!copy || (i&1))indices.push_back(i);
   int root=build_tree(bytes,indices,0,indices.size(),p.shape,g,copy,base);s.control[10+2*g+copy]=root<0?0:base+object_offset(g,root)+NODE_OFFSET+24*copy;
  }
 }
 put64(bytes,8,s.control[10]);put64(bytes,16,s.control[11]);return lookup(s,p.retries?1:0,p.sequence&1);
}
static std::vector<U64> model(const Store &s,const Plan &p){
 std::vector<U64> trace;auto *bytes=(const unsigned char *)s.input;U64 key=s.frame[0],base=s.control[7],copy=p.sequence&1;
 auto add=[&](U64 off,U64 width,U64 pointer,U64 value){trace.insert(trace.end(),{off,(width<<1)|(pointer<<9),value});};
 for(unsigned attempt=0;attempt<=p.retries;attempt++){
  U32 seq=p.sequence+2*attempt;unsigned g=p.retries && attempt==p.retries?1:0;U64 node=s.control[10+2*g+copy];
  add(0,4,0,seq);add(8+8*copy,8,1,node?node-base+ADDRESS_BASE:0);
  while(node){unsigned off=node-base,object=off-NODE_OFFSET-24*copy;U64 start=get64(bytes,object);add(object,8,0,start);
   if(key<start){node=get64(bytes,off+16);add(off+16,8,1,node?node-base+ADDRESS_BASE:0);}
   else{U64 end=get64(bytes,object+8);add(object+8,8,0,end);if(key<=end)break;node=get64(bytes,off+8);add(off+8,8,1,node?node-base+ADDRESS_BASE:0);}
  }
  add(0,4,0,U32(seq+(attempt<p.retries?2:0)));
 }
 return trace;
}
static void final_input(Store &s,const Plan &p){
 auto *bytes=(unsigned char *)s.input;put32(bytes,0,U32(p.sequence+2*p.retries));if(p.retries){put64(bytes,8,s.control[12]);put64(bytes,16,s.control[13]);}
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::array<U64,4> control;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);alignas(64) static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,nodes,shape,query,retries,sequence,initial_original,result,final_original,expected,events,input_errors,errors");
  for(const auto &p:cases){
   U64 ref=initialize(s,p,(U64)bpf_tree),initial=lookup(s,0,p.sequence&1);Store expectedInput=s;final_input(expectedInput,p);auto trace=model(s,p);
   memcpy(bpf_tree,s.input,INPUT_BYTES);U64 first=normalize((U64)ksym_native(s.frame[0]));unsigned inputErrors=memcmp(bpf_tree,s.input,INPUT_BYTES)!=0;
   observed=&s;U64 traced=normalize((U64)ksym_traced(s.frame[0]));U64 last=normalize((U64)ksym_native(s.frame[0]));inputErrors+=memcmp(bpf_tree,expectedInput.input,INPUT_BYTES)!=0;
   bool bad=first!=initial || traced!=ref || last!=ref || inputErrors || s.control[4] || s.control[5]>TRACE_EVENTS || trace.size()!=s.control[5]*3;
   if(!bad)bad=!std::equal(trace.begin(),trace.end(),(U64 *)s.trace);errors+=bad;
   oracle<<p.id<<' '<<traced<<' '<<s.control[5];for(U64 i=0;i<s.control[5]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];for(unsigned i=0;i<4;i++)oracle<<' '<<s.control[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.count<<','<<p.shape<<','<<p.query<<','<<p.retries<<','<<p.sequence<<','<<first<<','<<traced<<','<<last<<','<<ref<<','<<s.control[5]<<','<<inputErrors<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;for(auto &v:o.control)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,events,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1,phase2,phase3,phase4,phase5,phase6,phase7,phase8");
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
   Store final=s;final_input(final,p);if(model(s,p)!=n.trace)return 3;unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,inputErrors=0;std::array<unsigned,8> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<65536) {
    status=enter();U64 count=s.control[5];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);

    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[5];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   inputErrors+=memcmp(final.input,s.input,sizeof(s.input))!=0;inputErrors+=memcmp(n.control.data(),s.control,4*sizeof(U64))!=0;
   unsigned accessErrors=s.control[4];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;
   for(unsigned value:phases)std::cout<<','<<value;
   std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
