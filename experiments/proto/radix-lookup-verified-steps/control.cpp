// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include "fixture.h"
extern "C" void *radix_native(void *,U64,void **,void ***);
extern "C" void *radix_traced(void *,U64,void **,void ***);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-observed->frame[0],value=0;
 if((width!=1 && width!=8) || offset>sizeof(observed->input)-width){observed->control[0]++;return 0;}
 producer_event(observed,offset,width);memcpy(&value,(void *)address,width);
 trace_event(observed,offset,(width<<1)|pointer,pointer?normalize(observed,value):value);return value;
}
extern "C" void native_store(U64 address,U64 value,U64 output) {
 memcpy((void *)address,&value,8);trace_event(observed,output,0x111,normalize(observed,value));
}
struct Plan {unsigned id,depth,retries,kind;U64 index;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;for(unsigned depth:{1u,3u,6u,11u})for(unsigned retries:{0u,1u,16u,65u})for(unsigned kind:{0u,1u,2u,3u})for(U64 index:{0ULL,1ULL,63ULL,64ULL,~0ULL})out.push_back({unsigned(out.size()),depth,retries,kind,index});return out;
}
static U64 initialize(Store &s,const Plan &p,U64 base,unsigned outputs) {
 s={};s.frame[0]=base;s.frame[1]=base;s.frame[2]=p.index;
 U64 sentinel=base+(PAYLOAD_WORD+1)*8;s.frame[outputs]=sentinel;s.frame[outputs+1]=sentinel;
 s.control[2]=p.depth;s.control[3]=p.retries;s.control[4]=p.kind;s.control[7]=p.index;
 for(unsigned group=0;group<2;group++)for(unsigned level=0;level<p.depth;level++) {
  unsigned at=node_word(group,level),shift=(p.depth-level-1)*6,slot=(p.index>>shift)&63;
  s.input[at]=shift|(1ULL<<16);s.input[at+1]=level?base+node_word(group,level-1)*8:0;s.input[at+2]=base;
  s.input[at+5+slot]=level+1<p.depth ? (base+node_word(group,level+1)*8)|2 : p.kind==3 ? 0 : base+PAYLOAD_WORD*8;
 }
 s.input[PAYLOAD_WORD]=0x1122334455667788ULL;s.input[PAYLOAD_WORD+1]=0x8877665544332211ULL;
 s.input[1]=(base+node_word(0,0)*8)|2;
 if(!p.retries){if(p.kind==1)s.input[1]=base+PAYLOAD_WORD*8;else if(p.kind==2)s.input[1]=0;}
 return normalize(&s,sentinel);
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,node,slot,events,publications,input[INPUT_WORDS];std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,depth,retries,kind,index,result,node,slot,events,publications,stable_result,stable_node,stable_slot,stable_input_errors,errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input,6);observed=&s;
   U64 result=normalize(&s,(U64)radix_traced(s.input,p.index,(void **)&s.frame[6],(void ***)&s.frame[7]));
   U64 node=normalize(&s,s.frame[6]),slot=normalize(&s,s.frame[7]),sentinel=s.frame[0]+(PAYLOAD_WORD+1)*8;
   std::vector<U64> before(s.input,s.input+INPUT_WORDS);U64 stableNode=sentinel,stableSlot=sentinel;
   U64 stableResult=normalize(&s,(U64)radix_native(s.input,p.index,(void **)&stableNode,(void ***)&stableSlot));
   stableNode=normalize(&s,stableNode);stableSlot=normalize(&s,stableSlot);unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   bool bad=result!=stableResult || node!=stableNode || slot!=stableSlot || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<node<<' '<<slot<<' '<<s.control[1]<<' '<<s.control[6];
   for(unsigned i=0;i<INPUT_WORDS;i++)oracle<<' '<<(pointer_word(i)?normalize(&s,s.input[i]):s.input[i]);
   for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   printf("%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u\n",p.id,p.depth,p.retries,p.kind,p.index,result,node,slot,s.control[1],s.control[6],stableResult,stableNode,stableSlot,inputErrors,bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.node>>o.slot>>o.events>>o.publications) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  for(auto &v:o.input)if(!(oracle>>v))return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,depth,retries,kind,index,result,node,slot,events,publications,calls,pending,trace_errors,input_errors,result_errors,read_errors,pending_output_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes,record_slots\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  auto *btf=bpf_object__btf(o);int fid=btf__find_by_name_kind(btf,"radix_step",BTF_KIND_FUNC);if(fid<0)return 4;
  auto *fn=btf__type_by_id(btf,fid),*proto=btf__type_by_id(btf,fn->type),*ptr=btf__type_by_id(btf,btf_params(proto)[0].type);
  int recordBytes=btf__resolve_size(btf,ptr->type);if(recordBytes<64 || recordBytes>1024 || recordBytes%8)return 4;unsigned slots=recordBytes/8,outputs=slots-2;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<','<<slots<<'\n';admission.flush();if(!q)return 5;
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  s={};s.frame[4]=88;unsigned key=0;if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY) || run()!=3 || bpf_map_lookup_elem(mapfd,&key,&s))return 7;U64 base=s.frame[0];if(!base)return 7;
  for(const auto &p:cases) {
   U64 sentinel=initialize(s,p,base,outputs);unsigned calls=0,pending=0,status=0,runErrors=0,pendingOutputErrors=0;
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned rv=run();if(rv==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return rv;};
   while(!status && calls<8192){status=enter();if(!status){pending++;pendingOutputErrors+=normalize(&s,s.frame[outputs])!=sentinel || normalize(&s,s.frame[outputs+1])!=sentinel;}}
   U64 result=normalize(&s,s.frame[5]),node=normalize(&s,s.frame[outputs]),slot=normalize(&s,s.frame[outputs+1]),events=s.control[1],pubs=s.control[6],readErrors=s.control[0];auto &n=expected[p.id];
   unsigned resultErrors=status!=1 || result!=n.result || node!=n.node || slot!=n.slot || pubs!=n.publications,traceErrors=events!=n.events,inputErrors=0;
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   for(unsigned i=0;i<INPUT_WORDS;i++)inputErrors+=(pointer_word(i)?normalize(&s,s.input[i]):s.input[i])!=n.input[i];
   Store completed=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=resultErrors+traceErrors+inputErrors+readErrors+pendingOutputErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%u,%llu,%u,%u,%u,%u\n",q,p.id,p.depth,p.retries,p.kind,p.index,result,node,slot,events,pubs,calls,pending,traceErrors,inputErrors,resultErrors,readErrors,pendingOutputErrors,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
