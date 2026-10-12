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
extern "C" void *load_native(void *);
extern "C" void *load_traced(void *);
static Store *observed;
static U64 event_offset(U64 address,U64 width) {
 U64 cursor=observed->control[2],base=observed->frame[0];
 if(address>=cursor && address+width<=cursor+56)return 65536+address-cursor;
 if(address>=base && address+width<=base+sizeof(observed->input))return address-base;
 observed->control[0]++;return ~0ULL;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=event_offset(address,width),value=0;if((width!=1 && width!=8) || offset==~0ULL){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);trace_event(observed,offset,(width<<1)|pointer,value);return value;
}
extern "C" void native_store(U64 address,U64 value,U64 width,U64 pointer) {
 U64 offset=event_offset(address,width);if(offset<65536 || offset==~0ULL || (width!=1 && width!=8)){observed->control[0]++;return;}
 memcpy((void *)address,&value,width);trace_event(observed,offset,(width<<1)|pointer|256,value);
}
struct Plan {unsigned id,depth,kind,mode,wanted;U64 index;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;auto add=[&](unsigned depth,unsigned kind,unsigned mode,unsigned wanted,U64 index){out.push_back({unsigned(out.size()),depth,kind,mode,wanted,index});};
 for(unsigned depth:{1u,3u,11u})for(unsigned kind:{0u,1u,2u,3u,4u})for(unsigned wanted:{0u,6u,61u}) {
  for(U64 index:{0ULL,1ULL,63ULL,64ULL,~0ULL})for(unsigned mode:{0u,1u,2u,3u,4u})add(depth,kind,mode,wanted,index);
  add(depth,kind,5,wanted,0);
 }
 for(unsigned kind:{5u,6u,7u})for(unsigned wanted:{0u,6u,61u})for(U64 index:{0ULL,1ULL,~0ULL})for(unsigned mode:{0u,1u,4u,5u})add(0,kind,mode,wanted,index);
 return out;
}
static void initialize(Store &s,const Plan &p,U64 base,unsigned cursor) {
 s={};s.frame[0]=base;s.control[2]=(U64)(s.frame+cursor);
 U64 entry=p.kind==1 || p.kind==5 ? 0 : p.kind==2 ? 1026 : p.kind==3 ? 1030 : p.kind==4 || p.kind==7 ? 247 : base+PAYLOAD_WORD*8;
 for(unsigned level=0;level<p.depth;level++) {
  unsigned at=node_word(level),shift=(p.depth-level-1)*6,slot=(p.index>>shift)&63;
  s.input[at]=shift|(1ULL<<16);s.input[at+1]=level?base+node_word(level-1)*8:0;s.input[at+2]=base;
  s.input[at+5+slot]=level+1<p.depth ? (base+node_word(level+1)*8)|2 : entry;
 }
 s.input[1]=p.depth?(base+node_word(0)*8)|2:entry;s.input[PAYLOAD_WORD]=0x1122334455667788ULL;s.input[PAYLOAD_WORD+1]=0x8877665544332211ULL;
 U64 *x=s.frame+cursor;x[0]=base;x[1]=p.index;unsigned level=p.mode==3?p.depth-1:0;
 unsigned offset=p.depth?((p.index>>((p.depth-level-1)*6))&63):0;
 x[2]=p.wanted|(0x5aULL<<8)|(U64(offset)<<16)|(0xa5ULL<<24)|(0x55aa55aaULL<<32);
 x[3]=p.mode==0?3:p.mode==1?1:p.mode==4?((U64(-12)<<2)|2):p.mode==5?0:base+node_word(level)*8;
 x[4]=base+(PAYLOAD_WORD+1)*8;x[5]=0;x[6]=0;
}
static bool cursorPointer(unsigned word){return word==0 || word>=3;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events,cursor[7];std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,depth,kind,mode,wanted,index,result,original_result,events,xa,xa_index,packed,node,alloc,update,lru,cursor_errors,input_errors,errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input,120);std::vector<U64> input(s.input,s.input+INPUT_WORDS);U64 original=normalize(&s,(U64)load_native(s.frame+120)),cursor[7];memcpy(cursor,s.frame+120,56);
   unsigned inputErrors=!std::equal(input.begin(),input.end(),s.input);
   initialize(s,p,(U64)s.input,120);observed=&s;U64 result=normalize(&s,(U64)load_traced(s.frame+120));
   unsigned cursorErrors=memcmp(cursor,s.frame+120,56)!=0;inputErrors+=!std::equal(input.begin(),input.end(),s.input);
   bool bad=result!=original || cursorErrors || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   for(unsigned i=0;i<7;i++)cursor[i]=cursorPointer(i)?normalize(&s,s.frame[120+i]):s.frame[120+i];
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(auto value:cursor)oracle<<' '<<value;for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   printf("%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u\n",p.id,p.depth,p.kind,p.mode,p.wanted,p.index,result,original,s.control[1],cursor[0],cursor[1],cursor[2],cursor[3],cursor[4],cursor[5],cursor[6],cursorErrors,inputErrors,bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  for(auto &v:o.cursor)if(!(oracle>>v))return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,depth,kind,mode,wanted,index,result,events,calls,pending,xa,xa_index,packed,node,alloc,update,lru,trace_errors,cursor_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes,record_slots\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  auto *btf=bpf_object__btf(o);int fid=btf__find_by_name_kind(btf,"load_step",BTF_KIND_FUNC);if(fid<0)return 4;
  auto *fn=btf__type_by_id(btf,fid),*proto=btf__type_by_id(btf,fn->type),*ptr=btf__type_by_id(btf,btf_params(proto)[0].type);
  int bytes=btf__resolve_size(btf,ptr->type);if(bytes<104 || bytes>1024 || bytes%8)return 4;unsigned slots=bytes/8,cursor=slots-7;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<','<<slots<<'\n';admission.flush();if(!q)return 5;
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  s={};s.frame[4]=88;unsigned key=0;if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY) || run()!=3 || bpf_map_lookup_elem(mapfd,&key,&s))return 7;U64 base=s.frame[0];if(!base)return 7;
  for(const auto &p:cases) {
   initialize(s,p,base,cursor);std::vector<U64> input(s.input,s.input+INPUT_WORDS);unsigned calls=0,pending=0,status=0,runErrors=0;
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned rv=run();if(rv==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return rv;};
   while(!status && calls<8192){status=enter();if(!status)pending++;}
   U64 result=normalize(&s,s.frame[5]),events=s.control[1],readErrors=s.control[0],state[7];auto &n=expected[p.id];
   unsigned resultErrors=status!=1 || result!=n.result,traceErrors=events!=n.events,inputErrors=!std::equal(input.begin(),input.end(),s.input),cursorErrors=0;
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   for(unsigned i=0;i<7;i++){state[i]=cursorPointer(i)?normalize(&s,s.frame[cursor+i]):s.frame[cursor+i];cursorErrors+=state[i]!=n.cursor[i];}
   Store completed=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=resultErrors+traceErrors+inputErrors+cursorErrors+readErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%llu,%u,%u,%u\n",q,p.id,p.depth,p.kind,p.mode,p.wanted,p.index,result,events,calls,pending,state[0],state[1],state[2],state[3],state[4],state[5],state[6],traceErrors,cursorErrors,inputErrors,resultErrors,readErrors,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
