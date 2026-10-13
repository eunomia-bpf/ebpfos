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
#include <cstdint>
#include <climits>
#include "fixture.h"
extern "C" void *predecessor_native(const void *);
extern "C" void *predecessor_traced(const void *);
static Store *observed;
static U64 normalize(U64 value){return value?value-(U64)observed->input+ADDRESS_BASE:0;}
extern "C" U64 native_read(U64 address,U64 width,U64 classification) {
 U64 offset=address-(U64)observed->input,value=0;
 if(width!=8 || offset>INPUT_BYTES-8){observed->control[0]++;return 0;}
 memcpy(&value,observed->input+offset,8);U64 saved=value;
 if(classification==1 && value)saved=normalize(value);
 if(classification==2 && (value&~3ULL))saved=normalize(value&~3ULL)|(value&3);
 U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(classification<<9);observed->trace[n][2]=saved;}
 else observed->control[0]++;
 return value;
}
struct Node {int parent=-1,left=-1,right=-1;};
struct Plan {unsigned id,tree,kind,variant,tag;std::vector<Node> nodes;int query,position,previous;bool empty;};
static void inorder(const std::vector<Node> &nodes,int index,std::vector<int> &out) {
 if(index<0)return;inorder(nodes,nodes[index].left,out);out.push_back(index);inorder(nodes,nodes[index].right,out);
}
static std::vector<Plan> plans() {
 std::vector<Plan> out;unsigned tree=0;
 auto add=[&](unsigned kind,unsigned variant,unsigned tag,std::vector<Node> nodes) {
  if(nodes.size()>513)std::abort();std::vector<int> order;inorder(nodes,0,order);
  if(order.size()!=nodes.size())std::abort();
  for(unsigned i=0;i<order.size();i++)out.push_back({unsigned(out.size()),tree,kind,variant,tag,nodes,order[i],int(i),i?order[i-1]:-1,false});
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
 for(unsigned tag:{0u,1u}) {
  for(unsigned count:{1u,3u,7u,31u,127u,255u})add(0,count,tag,balanced(count));
  for(unsigned direction=0;direction<3;direction++)for(unsigned count:{1u,7u,31u,127u,255u})add(1,direction,tag,chain(count,direction));
  for(unsigned count:{7u,31u,127u,255u})for(unsigned kind:{2u,3u}) {
   std::vector<Node> nodes(count+2);nodes[0].left=kind==2?1:count+1;nodes[0].right=kind==2?count+1:1;
   for(unsigned i=1;i<=count;i++){nodes[i].parent=i==1?0:i-1;if(i<count)(kind==2?nodes[i].right:nodes[i].left)=i+1;}
   nodes[count+1].parent=0;add(kind,count,tag,nodes);
  }
  for(int query:{0,2,5}){auto nodes=balanced(7);out.push_back({unsigned(out.size()),tree++,4,7,tag,nodes,query,-1,-1,true});}
 }return out;
}
static U64 nodeAddress(int index,U64 base){return index<0?0:base+NODE_OFFSET+index*NODE_BYTES;}
static void initialize(Store &s,const Plan &p,U64 base) {
 s={};memset(s.input,0xa7,INPUT_BYTES);s.frame[0]=nodeAddress(p.query,base);s.frame[5]=RESULT_SENTINEL;
 for(unsigned i=0;i<p.nodes.size();i++) {
  if(NODE_OFFSET+(i+1)*NODE_BYTES>INPUT_BYTES)std::abort();
  U64 fields[]={nodeAddress(p.nodes[i].parent,base)|p.tag,nodeAddress(p.nodes[i].right,base),nodeAddress(p.nodes[i].left,base)};
  if(p.empty && int(i)==p.query)fields[0]=nodeAddress(i,base);
  memcpy(s.input+NODE_OFFSET+i*NODE_BYTES,fields,sizeof(fields));
 }
}
static U64 model(const Plan &p){return nodeAddress(p.empty?-1:p.previous,ADDRESS_BASE);}
static std::array<unsigned,2> sourceEdges(const Store &s) {
 std::array<unsigned,2> edges={};
 for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++) {
  const U64 *event=s.trace[i];unsigned field=(event[0]-NODE_OFFSET)%NODE_BYTES;
  if(field==8 && event[2])edges[0]++;
  if(field==16 && i && s.trace[i-1][1]==1040 && event[2]==ADDRESS_BASE+s.trace[i-1][0])edges[1]++;
 }return edges;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,tree,kind,variant,tag,nodes,query,inorder_index,previous,empty,result,traced_result,model,reads,descend_edges,ascend_edges,errors,input_errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input);observed=&s;std::array<unsigned char,INPUT_BYTES> before;std::copy(std::begin(s.input),std::end(s.input),before.begin());
   const void *input=(void *)s.frame[0];U64 expected=model(p),result=normalize((U64)predecessor_native(input)),traced=normalize((U64)predecessor_traced(input));auto edges=sourceEdges(s);
   unsigned changed=!std::equal(before.begin(),before.end(),std::begin(s.input));
   unsigned bad=result!=expected || traced!=result || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad+changed;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.tree<<','<<p.kind<<','<<p.variant<<','<<p.tag<<','<<p.nodes.size()<<','<<p.query<<','<<p.position<<','<<p.previous<<','<<p.empty<<','<<result<<','<<traced<<','<<expected<<','<<s.control[1]<<','<<edges[0]<<','<<edges[1]<<','<<bad<<','<<changed<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,tree,kind,variant,tag,nodes,query,inorder_index,previous,empty,result,oracle,reads,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1,phase2");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  if(!q)return 5;
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return status;};
  for(const auto &p:cases) {
   initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];runErrors=0;
   std::array<unsigned char,INPUT_BYTES> before;std::copy(std::begin(s.input),std::end(s.input),before.begin());
   unsigned calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,status=0;std::array<unsigned,2> phases={};
   while(!status && calls<32768) {
    status=enter();calls++;U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=!std::equal(before.begin(),before.end(),std::begin(s.input)),accessErrors=s.control[0];
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;
   s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<p.tree<<','<<p.kind<<','<<p.variant<<','<<p.tag<<','<<p.nodes.size()<<','<<p.query<<','<<p.position<<','<<p.previous<<','<<p.empty<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<','<<phases[0]<<','<<phases[1]<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted==2?0:5;
}
