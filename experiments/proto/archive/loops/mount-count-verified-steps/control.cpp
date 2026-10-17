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
#include "fixture.h"
extern "C" {
 alignas(8) U32 mount_input[INPUT_WORDS];
 int mount_count_native(void *,void *);
 int mount_count_traced(void *,void *);
}
static Store *observed;
static void event(U64 offset,U64 flags,U64 value) {
 U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=flags;observed->trace[n][2]=value;}
 else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer,U64 is_volatile) {
 U64 offset=address-(U64)mount_input,value=0;
 if(offset>sizeof(mount_input)-8 || (offset&3) || (width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);event(offset,(width<<1)|(pointer?512:0)|(is_volatile?1024:0),pointer && value?value-(U64)mount_input+ADDRESS_BASE:value);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value) {
 U64 offset=address-(U64)mount_input;
 if(width==4 && offset==NS_OFFSET+PENDING_FIELD){U32 narrow=value;memcpy((void *)address,&narrow,4);}
 else observed->control[0]++;
 event(offset,(width<<1)|256,value);
}
static void put(Store &s,unsigned offset,U64 value,unsigned width=8){memcpy((char *)s.input+offset,&value,width);}
struct Plan {unsigned id,nodes,shape,mode;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(unsigned nodes:{0u,1u,2u,7u,32u,128u,512u})for(unsigned shape=0;shape<5;shape++)for(unsigned mode=0;mode<8;mode++)out.push_back({unsigned(out.size()),nodes,shape,mode});
 return out;
}
struct Answer {int result;unsigned maximum,nr,pending,final_pending,reason;std::vector<unsigned> visits;};
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};std::fill(s.input,s.input+INPUT_WORDS,0x53535353u);s.frame[5]=RESULT_SENTINEL;
 auto node=[&](unsigned i){return base+NODE_OFFSET+i*NODE_BYTES;};s.frame[1]=p.nodes?node(1):0;
 std::vector<std::vector<unsigned>> children(p.nodes+2);std::vector<unsigned> parent(p.nodes+2,0);
 if(p.nodes)children[0]={1,p.nodes+1}; // The selected root has an outside sibling.
 for(unsigned i=2;i<=p.nodes;i++) {
  unsigned up=1;
  if(p.shape==0)up=i-1;
  if(p.shape==2 || p.shape==4)up=(i-2)/2+1;
  if(p.shape==3)up=i%2?i-2:i-1;
  parent[i]=up;children[up].push_back(i);
 }
 if(p.shape==4)for(auto &v:children)std::reverse(v.begin(),v.end());
 for(unsigned i=0;i<p.nodes+2;i++) {
  unsigned off=NODE_OFFSET+i*NODE_BYTES;put(s,off+16,node(parent[i]));
  U64 head=node(i)+96;put(s,off+96,children[i].empty()?head:node(children[i].front())+112);put(s,off+104,children[i].empty()?head:node(children[i].back())+112);
  put(s,off+112,node(parent[i])+96);put(s,off+120,node(parent[i])+96);
 }
 for(unsigned i=0;i<p.nodes+2;i++)for(unsigned j=0;j<children[i].size();j++) {
  unsigned child=children[i][j],off=NODE_OFFSET+child*NODE_BYTES;
  put(s,off+112,j+1<children[i].size()?node(children[i][j+1])+112:node(i)+96);
  put(s,off+120,j?node(children[i][j-1])+112:node(i)+96);
 }
 unsigned maximum=p.nodes+17,nr=5,pending=3;
 switch(p.mode) {
  case 1:maximum=p.nodes+8;break;
  case 2:maximum=p.nodes+7;break;
  case 3:maximum=5;pending=0;break;
  case 4:maximum=8;break;
  case 5:maximum=~0u;nr=~0u-1000;pending=500;break;
  case 6:maximum=~0u;nr=~0u-1000;pending=1000;break;
  case 7:maximum=~0u;nr=0;pending=~0u-1;break;
 }
 put(s,0,maximum,4);put(s,NS_OFFSET+NR_FIELD,nr,4);put(s,NS_OFFSET+PENDING_FIELD,pending,4);
 Answer a={-28,maximum,nr,pending,pending,0,{}};
 if(nr>=maximum)return a;
 if((U64)nr+pending>=maximum){a.reason=1;return a;}
 // Independent recursive preorder model. No traversal of parent's siblings.
 auto visit=[&](auto &&self,unsigned i)->void {a.visits.push_back(i);for(unsigned child:children[i])self(self,child);};
 if(p.nodes)visit(visit,1);
 if((U64)nr+pending+a.visits.size()>maximum){a.reason=2;return a;}
 a.result=0;a.final_pending=pending+a.visits.size();a.reason=3;return a;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
static void replay(Store &s,const Oracle &n,U64 count) {
 for(U64 i=0;i<count;i++)if(n.trace[i*3+1]==264)put(s,n.trace[i*3],n.trace[i*3+2],4);
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,nodes,shape,mode,maximum,nr,pending,result,traced,expected,final_pending,reason,visits,events,writes,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)mount_input);Store initial=s;memcpy(mount_input,s.input,sizeof(mount_input));
   int original=mount_count_native((char *)mount_input+NS_OFFSET,(void *)s.frame[1]);std::vector<U32> final(mount_input,mount_input+INPUT_WORDS);Store expectedImage=initial;put(expectedImage,NS_OFFSET+PENDING_FIELD,ref.final_pending,4);
   unsigned inputErrors=!std::equal(final.begin(),final.end(),expectedImage.input);
   s=initial;memcpy(mount_input,s.input,sizeof(mount_input));observed=&s;int traced=mount_count_traced((char *)mount_input+NS_OFFSET,(void *)s.frame[1]);inputErrors+=!std::equal(final.begin(),final.end(),mount_input);
   unsigned writes=0,maximumReads=0;std::vector<unsigned> visits;
   for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++) {
    if(s.trace[i][1]==264){writes++;inputErrors+=s.trace[i][0]!=NS_OFFSET+PENDING_FIELD || s.trace[i][2]!=ref.final_pending;}
    if(s.trace[i][0]==0){maximumReads++;inputErrors+=s.trace[i][1]!=1032;}
    if(s.trace[i][0]>=NODE_OFFSET && (s.trace[i][0]-NODE_OFFSET)%NODE_BYTES==96)visits.push_back((s.trace[i][0]-NODE_OFFSET)/NODE_BYTES);
   }
   bool bad=original!=ref.result || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS || visits!=ref.visits || maximumReads!=1 || writes!=(ref.reason==3);errors+=bad;
   oracle<<p.id<<' '<<(U64)(long long)original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.nodes<<','<<p.shape<<','<<p.mode<<','<<ref.maximum<<','<<ref.nr<<','<<ref.pending<<','<<original<<','<<traced<<','<<ref.result<<','<<ref.final_pending<<','<<ref.reason<<','<<visits.size()<<','<<s.control[1]<<','<<writes<<','<<inputErrors<<','<<bad<<'\n';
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
   Answer ref=initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];if((U64)(long long)ref.result!=n.result)return 3;
   Store initial=s;unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,inputErrors=0;std::array<unsigned,8> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<8192) {
    status=enter();U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     Store prefix=initial;replay(prefix,n,count);inputErrors+=memcmp(prefix.input,s.input,sizeof(s.input))!=0;
    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   Store final=initial;put(final,NS_OFFSET+PENDING_FIELD,ref.final_pending,4);inputErrors+=memcmp(final.input,s.input,sizeof(s.input))!=0;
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
