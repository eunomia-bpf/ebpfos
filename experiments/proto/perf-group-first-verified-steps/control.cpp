// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include <algorithm>
#include <climits>
#include "fixture.h"
// The original LTO signature takes the promoted root, CPU and optional PMU.
extern "C" void *lookup_native(void *,int,void *);
extern "C" void *lookup_traced(void *,int,void *);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 base=(U64)observed->input,offset=address-base,value=0;
 if((width!=4 && width!=8) || offset>sizeof(observed->input)-width){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 count=observed->control[1]++;
 if(count<TRACE_EVENTS){observed->trace[count][0]=offset;observed->trace[count][1]=width|(pointer<<8);observed->trace[count][2]=pointer && value?value-base:value;}return value;
}
struct Plan {unsigned id,nodes,profile,repeat,placement;int cpu,pmu;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(int pmu:{-1,0})out.push_back({unsigned(out.size()),0,0,1,0,0,pmu});
 for(unsigned nodes:{1u,3u,7u,31u,127u,255u})for(unsigned profile:{0u,1u})
 for(unsigned repeat=1;repeat<=(profile?4u:1u);repeat*=4)for(unsigned placement:{0u,1u})
 for(int cpu:{INT_MIN,-2,-1,0,1,2,INT_MAX})for(int pmu=-1;pmu<6;pmu++)
  out.push_back({unsigned(out.size()),nodes,profile,repeat,placement,cpu,pmu});
 return out;
}
static unsigned nodeWord(unsigned ordinal){return NODE_WORD+NODE_WORDS*((ordinal*73)%MAX_NODES);}
static unsigned contextWord(unsigned ordinal){return CONTEXT_WORD+CONTEXT_WORDS*((ordinal*89)%MAX_NODES);}
static unsigned pmuWord(unsigned rank,unsigned placement){return PMU_WORD+PMU_WORDS*(placement?5-rank:rank);}
struct Key {unsigned ordinal,pmu;int cpu;};
static std::vector<Key> keys(const Plan &p) {
 const int cpus[]={INT_MIN,-2,-1,0,1,2,INT_MAX};std::vector<Key> out;
 for(unsigned i=0;i<p.nodes;i++){unsigned key=i/p.repeat;out.push_back({i,p.profile?key%5:0,p.profile?cpus[(key/5)%7]:0});}
 std::sort(out.begin(),out.end(),[&](const Key &a,const Key &b){
  if(a.cpu!=b.cpu)return a.cpu<b.cpu;
  if(a.pmu!=b.pmu)return pmuWord(a.pmu,p.placement)<pmuWord(b.pmu,p.placement);
  return a.ordinal<b.ordinal;
 });return out;
}
static U64 initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base;s.frame[2]=(unsigned)p.cpu;s.frame[3]=p.pmu<0?0:base+pmuWord(p.pmu,p.placement)*8;s.frame[5]=~0ULL;
 auto ordered=keys(p);
 for(const auto &key:ordered) {
  unsigned at=nodeWord(key.ordinal),context=contextWord(key.ordinal);
  for(unsigned j=0;j<NODE_WORDS;j++)s.input[at+j]=0xdeadbeefdeadbeefULL^((U64)key.ordinal<<16)^j;
  for(unsigned j=0;j<CONTEXT_WORDS;j++)s.input[context+j]=0xabcdefabcdef1234ULL^key.ordinal^j;
  s.input[at+9]=(1ULL<<63)+key.ordinal; // increasing within each duplicate tuple
  s.input[at+73]=base+context*8;s.input[context]=base+pmuWord(key.pmu,p.placement)*8;
  memcpy((unsigned char *)s.input+at*8+668,&key.cpu,4);
 }
 // Perfect all-black trees have equal black height and source tuple/index order.
 auto build=[&](auto &&self,unsigned lo,unsigned hi,U64 parent)->U64 {
  if(lo==hi)return 0;
  unsigned mid=(lo+hi)/2,at=nodeWord(ordered[mid].ordinal)+RB_WORD;U64 node=base+at*8;
  s.input[at]=parent|1;s.input[at+2]=self(self,lo,mid,node);s.input[at+1]=self(self,mid+1,hi,node);return node;
 };
 s.input[0]=build(build,0,p.nodes,0);s.input[1]=p.nodes;s.frame[1]=s.input[0];
 // Linear equality over complete tuple/index order, independent of the tree walk.
 for(const auto &key:ordered)if(key.cpu==p.cpu && (p.pmu<0 || key.pmu==(unsigned)p.pmu))return nodeWord(key.ordinal)*8;
 return 0;
}
static U64 normalized(void *pointer,U64 base){return pointer?(U64)pointer-base:0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,reads;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,nodes,profile,repeat,placement,cpu,pmu,result,traced_result,expected,reads,input_errors,errors");
  for(const auto &p:cases) {
   U64 base=(U64)s.input,expected=initialize(s,p,base);std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   U64 original=normalized(lookup_native((void *)s.frame[1],p.cpu,(void *)s.frame[3]),base);
   observed=&s;U64 traced=normalized(lookup_traced((void *)s.frame[1],p.cpu,(void *)s.frame[3]),base);
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=expected || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   printf("%u,%u,%u,%u,%u,%d,%d,%llu,%llu,%llu,%llu,%u,%u\n",p.id,p.nodes,p.profile,p.repeat,p.placement,p.cpu,p.pmu,original,traced,expected,s.control[1],inputErrors,bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;
  o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,nodes,profile,repeat,placement,cpu,pmu,result,oracle,reads,calls,pending,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();if(!q)return 5;
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
   if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  s={};s.frame[4]=88;unsigned key=0;
  if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY) || run()!=3 || bpf_map_lookup_elem(mapfd,&key,&s))return 7;
  U64 base=s.frame[0];if(!base)return 7;
  for(const auto &p:cases) {
   U64 ref=initialize(s,p,base);if(ref!=expected[p.id].result)return 3;std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   unsigned calls=0,pending=0,status=0,runErrors=0,pendingResultErrors=0,prefixErrors=0;
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned rv=run();if(rv==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return rv;};
   while(!status && calls<8192){
    status=enter();U64 observedReads=s.control[1];auto &oracleCase=expected[p.id];
    if(observedReads>oracleCase.reads || observedReads>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(oracleCase.trace.begin(),oracleCase.trace.begin()+observedReads*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=~0ULL;
     if(s.frame[4]!=1)prefixErrors++;
    }
   }
   U64 result=s.frame[5]?s.frame[5]-base:0,reads=s.control[1],readErrors=s.control[0];auto &n=expected[p.id];
   unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(reads!=n.reads),inputErrors=!std::equal(before.begin(),before.end(),s.input);
   if(reads<=TRACE_EVENTS && reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   Store completed=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=pendingResultErrors+resultErrors+traceErrors+inputErrors+readErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%u,%u,%u,%d,%d,%llu,%llu,%llu,%u,%u,%u,%u,%u,%llu,%u,%u,%u,%u\n",q,p.id,p.nodes,p.profile,p.repeat,p.placement,p.cpu,p.pmu,result,n.result,reads,calls,pending,traceErrors,inputErrors,resultErrors,readErrors,doneErrors,invalidErrors,runErrors,pendingResultErrors);
  }bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
