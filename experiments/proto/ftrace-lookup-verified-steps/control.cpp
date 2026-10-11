// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include "fixture.h"
extern "C" void *lookup_native(void *,U64);
extern "C" void *lookup_traced(void *,U64);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 base=(U64)observed->input,offset=address-base,value=0;
 if(width!=8 || offset>sizeof(observed->input)-8){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,8);U64 count=observed->control[1]++;
 if(count<TRACE_EVENTS){observed->trace[count][0]=offset;observed->trace[count][1]=pointer;observed->trace[count][2]=pointer && value ? value-base : value;}return value;
}
struct Plan {unsigned id,bits,nodes,mode;U64 query,count,flags;bool nullHash;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned bits,unsigned nodes,unsigned mode,U64 query,U64 count,U64 flags,bool nullHash){out.push_back({unsigned(out.size()),bits,nodes,mode,query,count,flags,nullHash});};
 for(unsigned bits:{0u,1u,3u,8u})for(U64 query:{0ULL,1ULL,~0ULL,1ULL<<63})for(unsigned nodes:{0u,1u,2u,17u,64u}) {
  unsigned modes=nodes?5:1;for(unsigned mode=0;mode<modes;mode++)add(bits,nodes,mode,query,nodes+(bits>0),0,false);
 }
 for(unsigned nodes:{257u,1024u,2048u})for(unsigned mode:{0u,1u,3u,4u})add(0,nodes,mode,123,nodes,0,false);
 for(U64 query:{0ULL,1ULL,~0ULL,1ULL<<63}) {
  add(1,17,3,query,17,0,true);add(1,17,3,query,0,0,false);
  add(1,17,3,query,0,1,false);add(1,17,3,query,0,2,false);
 }
 for(unsigned nodes:{17u,2048u})for(unsigned mode:{0u,3u})add(0,nodes,mode,123,1,0,false);
 return out;
}
static U64 hashKey(U64 ip,unsigned bits){return bits ? (ip*7046029254386353131ULL)>>(64-bits) : 0;}
static unsigned nodeWord(unsigned position){return NODE_WORD+4*((position*73)%MAX_NODES);}
static U64 initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base;s.frame[1]=p.nullHash?0:base;s.frame[2]=p.query;
 s.input[0]=p.bits;s.input[1]=base+48;s.input[2]=p.count;s.input[3]=p.flags;
 unsigned key=hashKey(p.query,p.bits),position=0;U64 result=0,candidate=0;
 if(p.nodes) {
  position=p.mode==1?0:p.mode==2?p.nodes/2:p.mode==3?p.nodes-1:p.nodes/3;
  if(p.mode && !p.nullHash && (p.count || (p.flags&1)))result=nodeWord(position)*8;
  s.input[6+key]=base+nodeWord(0)*8;
 }
 for(unsigned i=0;i<p.nodes;i++) {
  unsigned at=nodeWord(i);while(candidate==p.query || hashKey(candidate,p.bits)!=key)candidate++;
  s.input[at]=i+1<p.nodes?base+nodeWord(i+1)*8:0;
  s.input[at+1]=base+(i?nodeWord(i-1):6+key)*8;
  s.input[at+2]=p.mode && (i==position || (p.mode==4 && i==p.nodes-1))?p.query:candidate++;
  s.input[at+3]=0x1122334455667788ULL^i;
 }
 if(p.bits && p.nodes<MAX_NODES) {
  unsigned other=key^1,at=nodeWord(p.nodes);U64 ip=p.query+1;
  while(hashKey(ip,p.bits)!=other)ip++;
  s.input[6+other]=base+at*8;s.input[at+1]=base+(6+other)*8;s.input[at+2]=ip;
 }
 return result;
}
static U64 normalized(void *pointer,U64 base){return pointer?(U64)pointer-base:0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,reads;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,bits,nodes,mode,query,count,flags,null_hash,result,traced_result,expected,reads,input_errors,errors");
  for(const auto &p:cases) {
   U64 base=(U64)s.input,expected=initialize(s,p,base);std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   U64 original=normalized(lookup_native(p.nullHash?nullptr:s.input,p.query),base);
   observed=&s;U64 traced=normalized(lookup_traced(p.nullHash?nullptr:s.input,p.query),base);
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=expected || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   printf("%u,%u,%u,%u,%llu,%llu,%llu,%u,%llu,%llu,%llu,%llu,%u,%u\n",p.id,p.bits,p.nodes,p.mode,p.query,p.count,p.flags,p.nullHash,original,traced,expected,s.control[1],inputErrors,bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;
  o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,bits,nodes,mode,query,count,flags,null_hash,result,oracle,reads,calls,pending,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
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
   unsigned calls=0,pending=0,status=0,runErrors=0;
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned rv=run();if(rv==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return rv;};
   while(!status && calls<8192){status=enter();if(!status)pending++;}
   U64 result=s.frame[5]?s.frame[5]-base:0,reads=s.control[1],readErrors=s.control[0];auto &n=expected[p.id];
   unsigned resultErrors=status!=1 || result!=n.result,traceErrors=reads!=n.reads,inputErrors=!std::equal(before.begin(),before.end(),s.input);
   if(reads<=TRACE_EVENTS && reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   Store completed=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=resultErrors+traceErrors+inputErrors+readErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%u,%u,%llu,%llu,%llu,%u,%llu,%llu,%llu,%u,%u,%u,%u,%u,%llu,%u,%u,%u\n",q,p.id,p.bits,p.nodes,p.mode,p.query,p.count,p.flags,p.nullHash,result,n.result,reads,calls,pending,traceErrors,inputErrors,resultErrors,readErrors,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
