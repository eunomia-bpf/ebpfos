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
extern "C" void *postorder_native(void *);
extern "C" void *postorder_traced(void *);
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
struct Node {int parent=-1,left=-1,right=-1;};
struct Plan {unsigned id,tree,kind,variant,tag;std::vector<Node> nodes;int query,position,next;};
static void order(const std::vector<Node> &nodes,int index,std::vector<int> &out) {
 if(index<0)return;order(nodes,nodes[index].left,out);order(nodes,nodes[index].right,out);out.push_back(index);
}
static std::vector<Plan> plans() {
 std::vector<Plan> out;unsigned tree=0;
 auto add=[&](unsigned kind,unsigned variant,unsigned tag,std::vector<Node> nodes) {
  if(nodes.size()>257)std::abort();
  std::vector<int> post;order(nodes,nodes.empty()?-1:0,post);
  if(post.size()!=nodes.size())std::abort();
  out.push_back({unsigned(out.size()),tree,kind,variant,tag,nodes,-1,-1,-1});
  for(unsigned i=0;i<post.size();i++)out.push_back({unsigned(out.size()),tree,kind,variant,tag,nodes,post[i],int(i),i+1<post.size()?post[i+1]:-1});
  tree++;
 };
 auto balanced=[](unsigned count) {
  std::vector<Node> nodes;
  auto visit=[&](auto &&self,unsigned remaining,int parent)->int {
   if(!remaining)return -1;int index=nodes.size();nodes.push_back({parent,-1,-1});
   int left=self(self,remaining/2,index),right=self(self,remaining-remaining/2-1,index);
   nodes[index].left=left;nodes[index].right=right;return index;
  };visit(visit,count,-1);return nodes;
 };
 auto chain=[](unsigned count,unsigned direction) {
  std::vector<Node> nodes(count);
  for(unsigned i=1;i<count;i++) {
   nodes[i].parent=i-1;bool left=direction==0 || (direction==2 && (i&1));
   (left?nodes[i-1].left:nodes[i-1].right)=i;
  }return nodes;
 };
 add(0,0,1,{});
 for(unsigned count:{1u,3u,7u,31u,127u,255u})add(1,count,1,balanced(count));
 for(unsigned tag:{0u,2u,3u})add(2,7,tag,balanced(7));
 for(unsigned direction=0;direction<3;direction++)for(unsigned count:{1u,2u,7u,31u,127u,255u}) {
  add(3,direction,direction,chain(count,direction));
  auto tail=chain(count,direction);std::vector<Node> nodes={{-1,1,2},{0,-1,-1}};
  for(auto node:tail){if(node.parent>=0)node.parent+=2;else node.parent=0;if(node.left>=0)node.left+=2;if(node.right>=0)node.right+=2;nodes.push_back(node);}
  add(4,direction,direction,nodes);
 }
 // A fork at every level checks that non-NULL left skips a populated right.
 for(unsigned depth:{2u,8u,32u,128u}) {
  std::vector<Node> nodes={{-1,1,2},{0,-1,-1},{0,-1,-1}};
  int at=2;for(unsigned i=1;i<depth;i++) {
   int left=nodes.size();nodes.push_back({at,-1,-1});int right=nodes.size();nodes.push_back({at,-1,-1});
   nodes[at].left=left;nodes[at].right=right;at=left;
  }add(5,depth,1,nodes);
 }
 return out;
}
struct Answer {U64 result;};
static U64 node_address(int node,U64 base) {return node<0?0:base+NODE_OFFSET+node*NODE_BYTES;}
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;
 s.frame[0]=node_address(p.query,base);
 for(unsigned i=0;i<p.nodes.size();i++) {
  U64 words[]={node_address(p.nodes[i].parent,base)|p.tag,node_address(p.nodes[i].right,base),node_address(p.nodes[i].left,base)};
  if(NODE_OFFSET+(i+1)*NODE_BYTES>sizeof(s.input))std::abort();
  memcpy((char *)s.input+NODE_OFFSET+i*NODE_BYTES,words,sizeof(words));
 }
 return {node_address(p.next,ADDRESS_BASE)};
}
static U64 normalized_result(void *value,Store &s) {return value?(U64)value-(U64)s.input+ADDRESS_BASE:0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,tree,kind,variant,tag,nodes,query,post_index,next,result,traced,expected,events,left_backedges,right_backedges,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<U32> before(s.input,s.input+INPUT_WORDS);
   U64 original=normalized_result(postorder_native((void *)s.frame[0]),s);unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   observed=&s;U64 traced=normalized_result(postorder_traced((void *)s.frame[0]),s);inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   unsigned leftEdges=0,rightEdges=0;
   // Source child-follow edges are independently visible in the load trace.
   // The first three reads choose the sibling; later reads perform descent.
   if(s.control[1]>3)for(U64 i=3;i<s.control[1] && i<TRACE_EVENTS;i++) {
    auto &event=s.trace[i];unsigned field=(event[0]-NODE_OFFSET)%NODE_BYTES;
    if(field==16 && event[2])leftEdges++;
    else if(field==8 && event[2])rightEdges++;
   }
   bool bad=original!=ref.result || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.tree<<','<<p.kind<<','<<p.variant<<','<<p.tag<<','<<p.nodes.size()<<','<<p.query<<','<<p.position<<','<<p.next<<','<<original<<','<<traced<<','<<ref.result<<','<<s.control[1]<<','<<leftEdges<<','<<rightEdges<<','<<inputErrors<<','<<bad<<'\n';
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
