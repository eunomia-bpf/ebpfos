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
extern "C" void *mount_next_native(void *,void *,U64 *);
extern "C" void *mount_next_traced(void *,void *,U64 *);
static Store *observed;
static U64 normalize(U64 value){return value?value-(U64)observed->input+ADDRESS_BASE:0;}
static U64 get(const Store &s,unsigned off){U64 value;memcpy(&value,s.input+off,8);return value;}
static void put(Store &s,unsigned off,U64 value){memcpy(s.input+off,&value,8);}
extern "C" U64 native_read(U64 address,U64 width,U64 kind) {
 U64 off=address-(U64)observed->input,value=0;
 if(width!=8 || off>INPUT_BYTES-8){observed->control[0]++;return 0;}
 memcpy(&value,observed->input+off,8);U64 saved=value;
 if(kind==1 && value)saved=normalize(value);
 if(kind==2 && (value&~3ULL))saved=normalize(value&~3ULL)|(value&3);
 U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=(width<<1)|(kind<<9);observed->trace[n][2]=saved;}else observed->control[0]++;
 return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value) {
 U64 off=address-(U64)observed->input;
 if(width!=8 || off!=POS_OFFSET){observed->control[0]++;return;}
 put(*observed,off,value);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=(width<<1)|256;observed->trace[n][2]=value;}else observed->control[0]++;
}
struct Node {int parent=-1,left=-1,right=-1;};
struct Plan {unsigned id,tree,kind,variant,tag;std::vector<Node> nodes;int query,rank,next;bool detached;};
static void order(const std::vector<Node> &nodes,int i,std::vector<int> &out){if(i<0)return;order(nodes,nodes[i].left,out);out.push_back(i);order(nodes,nodes[i].right,out);}
static std::vector<Plan> plans() {
 std::vector<Plan> out;unsigned tree=0;
 auto add=[&](unsigned kind,std::vector<Node> nodes,unsigned tag,unsigned variant){std::vector<int> sorted;order(nodes,0,sorted);if(sorted.size()!=nodes.size())std::abort();for(unsigned i=0;i<sorted.size();i++)out.push_back({unsigned(out.size()),tree,kind,variant,tag,nodes,sorted[i],int(i),i+1<sorted.size()?sorted[i+1]:-1,false});tree++;};
 auto balanced=[](unsigned count){std::vector<Node> n;auto visit=[&](auto &&self,unsigned size,int parent)->int{if(!size)return -1;int i=n.size();n.push_back({parent,-1,-1});int l=self(self,size/2,i),r=self(self,size-size/2-1,i);n[i].left=l;n[i].right=r;return i;};visit(visit,count,-1);return n;};
 for(unsigned tag:{0u,1u})for(unsigned variant=0;variant<3;variant++) {
  for(unsigned n:{1u,3u,7u,15u,63u})add(0,balanced(n),tag,variant);
  for(unsigned direction=0;direction<3;direction++)for(unsigned count:{1u,7u,31u,63u}) {
   std::vector<Node> n(count);for(unsigned i=1;i<count;i++){n[i].parent=i-1;(direction==0 || (direction==2 && (i&1))?n[i-1].left:n[i-1].right)=i;}add(1+direction,n,tag,variant);
  }
  for(unsigned count:{7u,31u,63u})for(unsigned direction:{0u,1u}) {
   std::vector<Node> n(count+2);n[0].left=direction?count+1:1;n[0].right=direction?1:count+1;
   for(unsigned i=1;i<=count;i++){n[i].parent=i==1?0:i-1;if(i<count)(direction?n[i].left:n[i].right)=i+1;}
   n[count+1].parent=0;add(4+direction,n,tag,variant);
  }
  for(int query:{0,2,5}){auto n=balanced(7);out.push_back({unsigned(out.size()),tree++,6,variant,tag,n,query,-1,-1,true});}
 }
 return out;
}
static U64 mountAddress(int i,U64 base){return i<0?0:base+MOUNT_OFFSET+MOUNT_STRIDE*i;}
static U64 nodeAddress(int i,U64 base){return i<0?0:mountAddress(i,base)+RB_OFFSET;}
static U64 identity(const Plan &p,unsigned rank){if(p.variant==1)return (1ULL<<63)-p.nodes.size()/2+rank;if(p.variant==2)return ~0ULL-(p.nodes.size()-1)+rank;return 1+rank;}
static void initialize(Store &s,const Plan &p,U64 base) {
 if(p.nodes.size()>MAX_NODES)std::abort();s={};memset(s.input,0xa7,INPUT_BYTES);put(s,POS_OFFSET,POS_SENTINEL);s.frame[0]=mountAddress(p.query,base);s.frame[1]=base+POS_OFFSET;s.frame[5]=RESULT_SENTINEL;
 std::vector<int> sorted;order(p.nodes,0,sorted);for(unsigned rank=0;rank<sorted.size();rank++)put(s,MOUNT_OFFSET+MOUNT_STRIDE*sorted[rank]+ID_OFFSET,identity(p,rank));
 for(unsigned i=0;i<p.nodes.size();i++){auto &n=p.nodes[i];unsigned off=MOUNT_OFFSET+MOUNT_STRIDE*i+RB_OFFSET;put(s,off,p.detached && int(i)==p.query?nodeAddress(i,base):nodeAddress(n.parent,base)|p.tag);put(s,off+8,nodeAddress(n.right,base));put(s,off+16,nodeAddress(n.left,base));}
}
static U64 expectedPosition(const Plan &p){if(p.next>=0 && !p.detached)return identity(p,p.rank+1);if(!p.detached)return identity(p,p.rank)+1;std::vector<int> sorted;order(p.nodes,0,sorted);return identity(p,std::find(sorted.begin(),sorted.end(),p.query)-sorted.begin())+1;}
static bool sameMounts(const Store &a,const Store &b){for(unsigned i=0;i<INPUT_BYTES;i++)if((i<POS_OFFSET || i>=POS_OFFSET+8) && a.input[i]!=b.input[i])return false;return true;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,position,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto planset=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);alignas(64) static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,tree,kind,variant,tag,nodes,query,rank,next,detached,result,traced_result,model,position,expected_position,events,input_errors,errors");
  for(const auto &p:planset) {
   initialize(s,p,(U64)s.input);Store initial=s;observed=&s;auto *position=(U64 *)(s.input+POS_OFFSET);U64 ref=mountAddress(p.detached?-1:p.next,ADDRESS_BASE),expected=expectedPosition(p);
   U64 result=normalize((U64)mount_next_native(nullptr,(void *)s.frame[0],position)),actual=get(s,POS_OFFSET);Store original=s;
   s=initial;U64 traced=normalize((U64)mount_next_traced(nullptr,(void *)s.frame[0],position));unsigned inputErrors=!sameMounts(initial,s) || memcmp(s.input,original.input,INPUT_BYTES);
   unsigned bad=result!=ref || traced!=result || actual!=expected || get(s,POS_OFFSET)!=expected || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad+inputErrors;
   oracle<<p.id<<' '<<result<<' '<<actual<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.tree<<','<<p.kind<<','<<p.variant<<','<<p.tag<<','<<p.nodes.size()<<','<<p.query<<','<<p.rank<<','<<p.next<<','<<p.detached<<','<<result<<','<<traced<<','<<ref<<','<<actual<<','<<expected<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:planset){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.position>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,position,expected_position,events,calls,pending,trace_errors,input_errors,result_errors,position_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,pending_position_errors,phase1,phase2");std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=6;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();if(!q)return 5;
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
  for(const auto &p:planset) {
   initialize(s,p,ADDRESS_BASE);Store initial=s;const auto &n=expected[p.id];unsigned calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,pendingPositionErrors=0,runErrors=0,status=0;std::array<unsigned,2> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned value=run();if(value==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return value;};
   while(!status && calls<32768){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS)prefixErrors++;else prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);prefixErrors+=!sameMounts(initial,s);if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;pendingPositionErrors+=get(s,POS_OFFSET)!=POS_SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)prefixErrors++;else phases[s.frame[4]-1]++;}}
   U64 result=s.frame[5],pos=get(s,POS_OFFSET),events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,positionErrors=pos!=n.position,traceErrors=prefixErrors+(events!=n.events);if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=!sameMounts(initial,s),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=resultErrors+positionErrors+traceErrors+inputErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors+pendingPositionErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<pos<<','<<n.position<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<positionErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<','<<pendingPositionErrors<<','<<phases[0]<<','<<phases[1]<<'\n';
  }bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted==2?0:5;
}
