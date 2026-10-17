// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include "fixture.h"
extern "C" void *lookup_native(void *,U64,U64);
extern "C" void *lookup_traced(void *,U64,U64);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 base=(U64)observed->input,offset=address-base,value=0;
 if(width!=8 || offset>sizeof(observed->input)-8){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,8);U64 count=observed->control[1]++;
 if(count<TRACE_EVENTS){observed->trace[count][0]=offset;observed->trace[count][1]=pointer;U64 bits=pointer==2?value&~3ULL:value;U64 normalized=pointer && bits?bits-base:bits;observed->trace[count][2]=pointer==2?normalized|(value&3):normalized;}return value;
}
struct Plan {unsigned id,nodes,length,duplicates,position,red_leaves,profile;U64 base,first,last;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(unsigned nodes:{1u,3u,7u,31u,127u,1023u}) {
  std::vector<unsigned> positions;
  if(nodes<=7)for(unsigned i=0;i<nodes;i++)positions.push_back(i);
  else positions={0,nodes/4,nodes/2,nodes-2,nodes-1};
  for(unsigned length:{1u,3u,31u,4096u})for(unsigned duplicates:{0u,1u})
  for(unsigned red_leaves:{0u,1u})for(U64 base:{0ULL,1ULL<<48,~0ULL-100000})
  for(unsigned position:positions)for(unsigned profile=0;profile<((length==4096 && nodes>=31)?3U:1U);++profile)for(unsigned query=0;query<5;++query) {
   U64 start=base+(position/(duplicates?2:1))*4,end=start+length-1;
   U64 first=query==1?end:query==2?base:query==3?start+(length-1)/2:start;
   U64 last=query==2?base+((nodes-1)/(duplicates?2:1))*4+length-1:
            query==3?first+13:query==4?first+8192:first;
   out.push_back({unsigned(out.size()),nodes,length,duplicates,position,red_leaves,profile,base,first,last});
  }
 }
 return out;
}
static unsigned nodeWord(unsigned position){return NODE_WORD+NODE_WORDS*((position*73)%MAX_NODES);}
static unsigned vmaWord(unsigned position){return VMA_WORD+VMA_WORDS*((position*89)%MAX_NODES);}
static U64 intervalStart(const Plan &p,unsigned position){return p.base+(position/(p.duplicates?2:1))*4;}
static U64 intervalLength(const Plan &p,unsigned position){
 if(!p.profile || position==p.position)return p.length;
 return position%(p.profile==1?2:16)==0?p.length:1;
}
static U64 intervalEnd(const Plan &p,unsigned position){return intervalStart(p,position)+intervalLength(p,position)-1;}

static U64 initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base;s.frame[1]=base+nodeWord(p.position)*8;s.frame[2]=p.first;s.frame[3]=p.last;s.frame[5]=~0ULL;
 auto nodeAddress=[&](unsigned i){return base+(nodeWord(i)+RB_WORD)*8;};
 // Perfect balanced search trees: all-black nodes have equal black height.
 auto build=[&](auto &&self,unsigned lo,unsigned hi,U64 parent)->U64 {
  if(lo==hi)return 0;
  unsigned mid=(lo+hi)/2,at=nodeWord(mid);U64 node=nodeAddress(mid);
  unsigned va=vmaWord(mid);
  s.input[at]=base+va*8;
  s.input[at+2]=s.input[at+3]=base+(at+2)*8;
  s.input[va]=0x100000000ULL+(U64)mid*8192;
  s.input[va+1]=s.input[va]+intervalLength(p,mid)*4096;
  s.input[va+10]=intervalStart(p,mid);
  s.input[at+4]=parent|((p.red_leaves && hi-lo==1 && parent)?0:1);
  s.input[at+6]=self(self,lo,mid,node);
  s.input[at+5]=self(self,mid+1,hi,node);
  U64 maximum=intervalEnd(p,mid);
  for(unsigned child:{at+5,at+6})if(s.input[child]){
   U64 childWord=(s.input[child]-base)/8;maximum=std::max(maximum,s.input[childWord+3]);
  }
  s.input[at+7]=maximum;
  return node;
 };
 s.input[0]=build(build,0,p.nodes,0);s.input[1]=p.nodes?nodeAddress(0):0;
 U64 result=0;
 for(unsigned i=p.position+1;i<p.nodes;i++)if(intervalStart(p,i)<=p.last && intervalEnd(p,i)>=p.first){result=nodeWord(i)*8;break;}
 return result;
}
static U64 normalized(void *pointer,U64 base){return pointer?(U64)pointer-base:0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,reads;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,nodes,length,duplicates,position,red_leaves,profile,base,first,last,result,traced_result,expected,reads,input_errors,errors");
  for(const auto &p:cases) {
   U64 base=(U64)s.input,expected=initialize(s,p,base);std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   U64 original=normalized(lookup_native((void *)(base+nodeWord(p.position)*8),p.first,p.last),base);
   observed=&s;U64 traced=normalized(lookup_traced((void *)(base+nodeWord(p.position)*8),p.first,p.last),base);
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=expected || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   printf("%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u\n",p.id,p.nodes,p.length,p.duplicates,p.position,p.red_leaves,p.profile,p.base,p.first,p.last,original,traced,expected,s.control[1],inputErrors,bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;
  o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,nodes,length,duplicates,position,red_leaves,profile,base,first,last,result,oracle,reads,calls,pending,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,outer_pending,parent_pending,descent_pending");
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
   unsigned calls=0,pending=0,status=0,runErrors=0,pendingResultErrors=0,prefixErrors=0,phases[4]={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned rv=run();if(rv==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return rv;};
   while(!status && calls<8192){
    status=enter();U64 observedReads=s.control[1];auto &oracleCase=expected[p.id];
    if(observedReads>oracleCase.reads || observedReads>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(oracleCase.trace.begin(),oracleCase.trace.begin()+observedReads*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=~0ULL;
     if(s.frame[4]>=1 && s.frame[4]<=3)phases[s.frame[4]]++;else prefixErrors++;
    }
   }
   U64 result=s.frame[5]?s.frame[5]-base:0,reads=s.control[1],readErrors=s.control[0];auto &n=expected[p.id];
   unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(reads!=n.reads),inputErrors=!std::equal(before.begin(),before.end(),s.input);
   if(reads<=TRACE_EVENTS && reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   Store completed=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=pendingResultErrors+resultErrors+traceErrors+inputErrors+readErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%u,%llu,%u,%u,%u,%u,%u,%u,%u\n",q,p.id,p.nodes,p.length,p.duplicates,p.position,p.red_leaves,p.profile,p.base,p.first,p.last,result,n.result,reads,calls,pending,traceErrors,inputErrors,resultErrors,readErrors,doneErrors,invalidErrors,runErrors,pendingResultErrors,phases[1],phases[2],phases[3]);
  }bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
