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
extern "C" U32 mount_unbindable_native(void *);
extern "C" U32 mount_unbindable_traced(void *);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if(offset>sizeof(observed->input)-width || (width!=1 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=pointer && value?value-(U64)observed->input+ADDRESS_BASE:value;}
 else observed->control[0]++;
 return value;
}
static void put(Store &s,unsigned offset,U64 value,unsigned width=8){memcpy((char *)s.input+offset,&value,width);}
struct Plan {unsigned id,nodes,shape,mode,bit;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(unsigned nodes:{0u,1u,2u,7u,32u,128u,512u})for(unsigned shape=0;shape<5;shape++)for(unsigned mode=0;mode<8;mode++)out.push_back({unsigned(out.size()),nodes,shape,mode,0});
 for(unsigned nodes:{7u,128u})for(unsigned shape=0;shape<5;shape++)for(unsigned bit=0;bit<32;bit++)out.push_back({unsigned(out.size()),nodes,shape,8,bit});
 return out;
}
struct Answer {U32 result;int match;std::vector<unsigned> visits;};
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;
 auto node=[&](unsigned i){return base+NODE_OFFSET+i*NODE_BYTES;};s.frame[0]=p.nodes?node(1):0;
 std::vector<std::vector<unsigned>> children(p.nodes+2);std::vector<unsigned> parent(p.nodes+2,0);
 if(p.nodes)children[0]={1,p.nodes+1};
 for(unsigned i=2;i<=p.nodes;i++) {
  unsigned up=1;if(p.shape==0)up=i-1;if(p.shape==2 || p.shape==4)up=(i-2)/2+1;if(p.shape==3)up=i%2?i-2:i-1;
  parent[i]=up;children[up].push_back(i);
 }
 if(p.shape==4)for(auto &v:children)std::reverse(v.begin(),v.end());
 for(unsigned i=0;i<p.nodes+2;i++) {
  unsigned off=NODE_OFFSET+i*NODE_BYTES;if(off+NODE_BYTES>sizeof(s.input))std::abort();
  put(s,off+16,node(parent[i]));U64 head=node(i)+96;
  put(s,off+96,children[i].empty()?head:node(children[i].front())+112);put(s,off+104,children[i].empty()?head:node(children[i].back())+112);
  put(s,off+112,node(parent[i])+96);put(s,off+120,node(parent[i])+96);
  put(s,off+FLAGS_OFFSET,0x5a5a5a58u^(p.id<<2),4);
  put(s,off+PUBLIC_FLAGS_OFFSET,p.mode==5?UNBINDABLE:0x93939393u,4);
 }
 for(unsigned i=0;i<p.nodes+2;i++)for(unsigned j=0;j<children[i].size();j++) {
  unsigned child=children[i][j],off=NODE_OFFSET+child*NODE_BYTES;
  put(s,off+112,j+1<children[i].size()?node(children[i][j+1])+112:node(i)+96);put(s,off+120,j?node(children[i][j-1])+112:node(i)+96);
 }
 // Outside parent and sibling are marked even in every negative plan.
 put(s,NODE_OFFSET+FLAGS_OFFSET,UNBINDABLE,4);put(s,NODE_OFFSET+(p.nodes+1)*NODE_BYTES+FLAGS_OFFSET,UNBINDABLE,4);
 std::vector<unsigned> preorder;
 auto visit=[&](auto &&self,unsigned index)->void {preorder.push_back(index);for(unsigned child:children[index])self(self,child);};if(p.nodes)visit(visit,1);
 std::vector<bool> marked(p.nodes+2,false);
 for(unsigned position=0;position<preorder.size();position++) {
  unsigned index=preorder[position];bool mark=false;
  switch(p.mode) {
   case 1:mark=position==0;break;
   case 2:mark=position==preorder.size()/2;break;
   case 3:mark=position+1==preorder.size();break;
   case 4:mark=true;break;
   case 6:mark=position==preorder.size()/2 || position+1==preorder.size();break;
   case 7:mark=position&1;break;
   case 8:mark=position==preorder.size()/2 && p.bit==1;break;
  }
  U32 flags=s.input[(NODE_OFFSET+index*NODE_BYTES+FLAGS_OFFSET)/4];
  if(p.mode==8 && position==preorder.size()/2)flags=1u<<p.bit;
  else if(mark)flags|=UNBINDABLE;
  put(s,NODE_OFFSET+index*NODE_BYTES+FLAGS_OFFSET,flags,4);marked[index]=mark;
 }
 Answer a={0,-1,{}};
 for(unsigned index:preorder){a.visits.push_back(index);if(marked[index]){a.result=1;a.match=index;break;}}
 return a;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,nodes,shape,mode,bit,match,result,traced,expected,visits,events,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   U32 original=mount_unbindable_native((void *)s.frame[0]);unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;U32 traced=mount_unbindable_traced((void *)s.frame[0]);inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   std::vector<unsigned> visits;
   for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(s.trace[i][1]==8) {
    inputErrors+=s.trace[i][0]<NODE_OFFSET+FLAGS_OFFSET || (s.trace[i][0]-NODE_OFFSET-FLAGS_OFFSET)%NODE_BYTES;
    visits.push_back((s.trace[i][0]-NODE_OFFSET-FLAGS_OFFSET)/NODE_BYTES);
   }
   bool bad=original!=ref.result || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS || visits!=ref.visits;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.nodes<<','<<p.shape<<','<<p.mode<<','<<p.bit<<','<<ref.match<<','<<original<<','<<traced<<','<<ref.result<<','<<visits.size()<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,events,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1,phase2,phase3,phase4,phase5,phase6,phase7,phase8");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(1<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0;
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];if(ref.result!=n.result)return 3;
   Store initial=s;unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,inputErrors=0;std::array<unsigned,8> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<65536) {
    status=enter();U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;
    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)prefixErrors++;else phases[s.frame[4]-1]++;}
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
