// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include "fixture.h"
extern "C" void *lookup_native(const char *);
extern "C" void *lookup_traced(const char *);
// Define the selected source's actual external list head, not a substitute function.
extern "C" {U64 ftrace_trace_arrays[2];}
static Store *observed;
static U64 normalizeAddress(U64 address,U64 base) {
 U64 head=(U64)ftrace_trace_arrays;
 if(address>=head && address<head+16)return address-head;
 return address-base;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 base=(U64)observed->input,offset=address-base,value=0,head=(U64)ftrace_trace_arrays;
 bool global=address>=head && address<head+16 && width<=head+16-address;
 if((width!=1 && width!=8) || (!global && offset>sizeof(observed->input)-width)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 count=observed->control[1]++;
 if(count<TRACE_EVENTS){observed->trace[count][0]=normalizeAddress(address,base);observed->trace[count][1]=width|(pointer<<8);observed->trace[count][2]=pointer && value?normalizeAddress(value,base):value;}
 return value;
}
struct Plan {unsigned id,nodes,length,mode,alphabet;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned nodes,unsigned length,unsigned mode,unsigned alphabet){out.push_back({unsigned(out.size()),nodes,length,mode,alphabet});};
 for(unsigned nodes:{0u,1u,2u,7u,31u,127u,257u})for(unsigned length:{0u,1u,3u,31u})
 for(unsigned mode=0;mode<8;mode++)for(unsigned alphabet:{97u,128u,255u})add(nodes,length,mode,alphabet);
 for(unsigned nodes:{1u,2u,7u})for(unsigned length:{127u,511u,2047u,4095u})if(nodes*(length+1)<=6144)
 for(unsigned mode=0;mode<8;mode++)for(unsigned alphabet:{97u,128u,255u})add(nodes,length,mode,alphabet);
 return out;
}
static unsigned nodeWord(unsigned position){return NODE_WORD+NODE_WORDS*((position*73)%MAX_NODES);}
static U64 initialize(Store &s,const Plan &p,U64 base,U64 head) {
 s={};s.frame[0]=base;s.frame[1]=base+QUERY_WORD*8;s.frame[2]=base;s.frame[5]=~0ULL;
 auto *bytes=(unsigned char *)s.input;auto *query=bytes+QUERY_WORD*8;
 for(unsigned j=0;j<p.length;j++)query[j]=(unsigned char)p.alphabet;query[p.length]=0;
 s.input[0]=p.nodes?base+nodeWord(0)*8:head;s.input[1]=p.nodes?base+nodeWord(p.nodes-1)*8:head;
 unsigned cursor=STRING_WORD*8;
 unsigned position=p.mode==1?0:p.mode==2 || p.mode==4?p.nodes/2:p.nodes?p.nodes-1:0;
 for(unsigned i=0;i<p.nodes;i++) {
  unsigned at=nodeWord(i);
  for(unsigned j=0;j<NODE_WORDS;j++)s.input[at+j]=0xdeadbeefdeadbeefULL^((U64)i<<16)^j;
  s.input[at]=i+1<p.nodes?base+nodeWord(i+1)*8:head;
  s.input[at+1]=i?base+nodeWord(i-1)*8:head;
  bool absent=p.mode==5 || (p.mode==6 && i!=position && i%3==1);
  if(absent){s.input[at+2]=0;continue;}
  bool match=p.mode>=1 && p.mode<=4 && (i==position || (p.mode==4 && i==p.nodes-1));
  match|=p.mode==6 && i==position;
  unsigned size=p.length;
  if(!match && !size)size=1;
  if(p.mode==7)size=p.length && i%2?p.length-1:p.length+1;
  if(cursor+size+1>QUERY_WORD*8)return ~0ULL;
  s.input[at+2]=base+cursor;
  for(unsigned j=0;j<size;j++)bytes[cursor+j]=(unsigned char)p.alphabet;
  if(!match && p.mode!=7 && size)bytes[cursor+size-1]=(unsigned char)(p.alphabet==255?128:p.alphabet+1);
  bytes[cursor+size]=0;cursor+=size+1;
 }
 // Independent equality scan over fixture bytes; never substitutes for the source helper.
 for(unsigned i=0;i<p.nodes;i++) {
  unsigned at=nodeWord(i);if(!s.input[at+2])continue;
  const auto *name=bytes+(s.input[at+2]-base);unsigned j=0;
  while(name[j] && query[j] && name[j]==query[j])j++;
  if(name[j]==query[j])return at*8;
 }
 return 0;
}
static U64 normalized(void *pointer,U64 base){return pointer?(U64)pointer-base:0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,reads;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,nodes,length,mode,alphabet,result,traced_result,expected,reads,input_errors,errors");
  for(const auto &p:cases) {
   U64 base=(U64)s.input,expected=initialize(s,p,base,(U64)ftrace_trace_arrays);ftrace_trace_arrays[0]=s.input[0];ftrace_trace_arrays[1]=s.input[1];std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   U64 original=normalized(lookup_native((const char *)(base+QUERY_WORD*8)),base);
   observed=&s;U64 traced=normalized(lookup_traced((const char *)(base+QUERY_WORD*8)),base);
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input) || ftrace_trace_arrays[0]!=before[0] || ftrace_trace_arrays[1]!=before[1];
   bool bad=original!=expected || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   printf("%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%u,%u\n",p.id,p.nodes,p.length,p.mode,p.alphabet,original,traced,expected,s.control[1],inputErrors,bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;
  o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,nodes,length,mode,alphabet,result,oracle,reads,calls,pending,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,list_pending,string_pending");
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
   U64 ref=initialize(s,p,base,base);if(ref!=expected[p.id].result)return 3;std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   unsigned calls=0,pending=0,status=0,runErrors=0,pendingResultErrors=0,prefixErrors=0,phases[3]={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned rv=run();if(rv==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return rv;};
   while(!status && calls<16384){
    status=enter();U64 observedReads=s.control[1];auto &oracleCase=expected[p.id];
    if(observedReads>oracleCase.reads || observedReads>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(oracleCase.trace.begin(),oracleCase.trace.begin()+observedReads*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=~0ULL;
     if(s.frame[4]>=1 && s.frame[4]<=2)phases[s.frame[4]]++;else prefixErrors++;
    }
   }
   U64 result=s.frame[5]?s.frame[5]-base:0,reads=s.control[1],readErrors=s.control[0];auto &n=expected[p.id];
   unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(reads!=n.reads),inputErrors=!std::equal(before.begin(),before.end(),s.input);
   if(reads<=TRACE_EVENTS && reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   Store completed=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=pendingResultErrors+resultErrors+traceErrors+inputErrors+readErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%u,%u,%u,%u,%u,%llu,%u,%u,%u,%u,%u,%u\n",q,p.id,p.nodes,p.length,p.mode,p.alphabet,result,n.result,reads,calls,pending,traceErrors,inputErrors,resultErrors,readErrors,doneErrors,invalidErrors,runErrors,pendingResultErrors,phases[1],phases[2]);
  }bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
