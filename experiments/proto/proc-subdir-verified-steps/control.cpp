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
#include "fixture.h"
extern "C" void *proc_subdir_native(void *,const char *,unsigned);
extern "C" void *proc_subdir_traced(void *,const char *,unsigned);
static Store *observed;
static U64 normalize(U64 value){return value?value-(U64)observed->input+ADDRESS_BASE:0;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if((width!=1 && width!=8) || offset>INPUT_BYTES-width){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=pointer?normalize(value):value;}
 else observed->control[0]++;
 return value;
}
struct Plan {unsigned id,kind,shape,length,alignment;std::vector<std::string> names;std::string query;int alias;bool nullQuery;};
static int compare(const std::string &a,const std::string &b) {
 if(a.size()!=b.size())return a.size()<b.size()?-1:1;
 for(unsigned i=0;i<a.size();i++)if((unsigned char)a[i]!=(unsigned char)b[i])return (unsigned char)a[i]<(unsigned char)b[i]?-1:1;
 return 0;
}
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned shape,std::vector<std::string> names,std::string query,unsigned length,unsigned alignment=0,int alias=-1,bool nullQuery=false){
  if(names.size()>256)std::abort();for(const auto &name:names)if(name.size()>255)std::abort();
  out.push_back({unsigned(out.size()),kind,shape,length,alignment,std::move(names),std::move(query),alias,nullQuery});
 };
 for(unsigned count:{0u,1u,2u,8u,32u,128u,256u}) {
  std::vector<std::string> names;for(unsigned i=0;i<count;i++){char text[32];snprintf(text,sizeof(text),"entry%04u",i);names.emplace_back(text);}
  for(unsigned shape=0;shape<3;shape++) {
   for(unsigned index:{0u,count/2,count?count-1:0u,count}) {
    std::string query=index==count?"entry9999":names[index];add(0,shape,names,query,query.size());
    if(index<count)add(1,shape,names,query,query.size(),0,index);
   }
   add(2,shape,names,"e",1);add(2,shape,names,"",0,0,-1,true);
   add(2,shape,names,"z",256,0,-1,true);add(2,shape,names,"z",0xffffffffu,0,-1,true);
  }
 }
 std::vector<std::string> mixed={"","a","b","z","aa","ab","ba","ramfs","tmpfs"};
 for(unsigned shape=0;shape<3;shape++)for(const char *query:{"","a","aa","ab","ba","ramfs","tmpfs","ram","ramfsx","z","az"})add(3,shape,mixed,query,strlen(query));
 for(unsigned byte=1;byte<256;byte++) {
  std::string key="v";key+=char(byte);key+='x';add(4,0,{"v",key,key+"-suffix"},key,3);
 }
 for(unsigned length:{1u,7u,8u,9u,15u,16u,17u,31u,63u,127u,255u})for(unsigned alignment=0;alignment<8;alignment++) {
  std::string prefix(length-1,'x');
  add(5,0,{prefix+"a",prefix+"b",prefix+"c"},prefix+"b",length,alignment);
  add(5,1,{prefix+"a",prefix+"b",prefix+"c"},prefix+"d",length,alignment);
 }
 for(unsigned length:{3u,8u,9u,16u,17u,31u}) {
  std::string a(length,'a'),b(length,'a');a[1]=b[1]=0;a[length-1]='x';b[length-1]='y';
  add(6,0,{a,b},b,length);add(6,0,{a},b,length);
 }
 add(7,0,{},"",0xffffffffu,0,-1,true);
 return out;
}
struct Answer {U64 result;int selected;unsigned queryOffset;std::vector<unsigned> visited;};
static Answer initialize(Store &s,const Plan &p,U64 base) {
 s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;s.frame[2]=p.length;
 unsigned cursor=TEXT_OFFSET;std::vector<unsigned> text;
 for(unsigned i=0;i<p.names.size();i++) {
  cursor+=p.alignment;text.push_back(cursor);
  if(cursor+p.names[i].size()+1>=QUERY_OFFSET)std::abort();
  U64 pointer=base+cursor;memcpy(s.input+ROW_OFFSET+i*ROW_BYTES+NAME_OFFSET,&pointer,8);
  s.input[ROW_OFFSET+i*ROW_BYTES+NAMELEN_OFFSET]=p.names[i].size();
  memcpy(s.input+cursor,p.names[i].c_str(),p.names[i].size()+1);cursor+=p.names[i].size()+9;
 }
 unsigned queryOffset=p.alias>=0?text[p.alias]:QUERY_OFFSET+p.alignment;
 memcpy(s.input+QUERY_OFFSET+p.alignment,p.query.c_str(),p.query.size()+1);s.frame[1]=p.nullQuery?0:base+queryOffset;
 std::vector<int> order;for(unsigned i=0;i<p.names.size();i++)order.push_back(i);
 std::stable_sort(order.begin(),order.end(),[&](int a,int b){return compare(p.names[a],p.names[b])<0;});
 std::vector<std::array<int,2>> child(p.names.size(),std::array<int,2>{-1,-1});
 auto make=[&](auto &&self,int first,int last)->int {
  if(first>=last)return -1;
  int middle=p.shape==1?first:p.shape==2?last-1:(first+last)/2,index=order[middle];
  child[index][0]=self(self,first,middle);child[index][1]=self(self,middle+1,last);return index;
 };
 int root=make(make,0,order.size());
 for(unsigned i=0;i<p.names.size();i++)for(unsigned branch=0;branch<2;branch++) {
  int next=child[i][branch];U64 pointer=next<0?0:base+ROW_OFFSET+next*ROW_BYTES+NODE_OFFSET;
  memcpy(s.input+ROW_OFFSET+i*ROW_BYTES+(branch?RIGHT_OFFSET:LEFT_OFFSET),&pointer,8);
 }
 s.frame[0]=root<0?0:base+ROW_OFFSET+root*ROW_BYTES+NODE_OFFSET;
 const auto &query=p.alias>=0?p.names[p.alias]:p.query;int selected=-1,index=root;std::vector<unsigned> visited;
 while(index>=0) {
  visited.push_back(index);int result;
  if(p.length!=p.names[index].size())result=p.length<p.names[index].size()?-1:1;
  else {if(p.nullQuery && p.length)std::abort();result=compare(query.substr(0,p.length),p.names[index]);}
  if(!result){selected=index;break;}index=child[index][result>0];
 }
 return {selected<0?0:base+ROW_OFFSET+selected*ROW_BYTES,selected,queryOffset,visited};
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,kind,shape,nodes,length,alignment,query_bytes,alias,null_query,selected,result,traced,expected,events,visits,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p,(U64)s.input);std::vector<unsigned char> before(s.input,s.input+INPUT_BYTES);observed=&s;
   const char *query=(const char *)s.frame[1];void *root=(void *)s.frame[0];U64 original=normalize((U64)proc_subdir_native(root,query,p.length));
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   U64 traced=normalize((U64)proc_subdir_traced(root,query,p.length));inputErrors+=!std::equal(before.begin(),before.end(),s.input);
   U64 expected=normalize(ref.result);
   unsigned bad=original!=expected || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.kind<<','<<p.shape<<','<<p.names.size()<<','<<p.length<<','<<p.alignment<<','<<p.query.size()<<','<<p.alias<<','<<p.nullQuery<<','<<ref.selected<<','<<original<<','<<traced<<','<<expected<<','<<s.control[1]<<','<<ref.visited.size()<<','<<inputErrors<<','<<bad<<'\n';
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
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;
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
    else {prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;}
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;
   unsigned accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;
   for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted==2?0:5;
}
