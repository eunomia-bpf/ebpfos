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
extern "C" U64 zero_area_native(U64 *,U64,U64,U64,U64,U64 *,U64 *);
extern "C" U64 zero_area_traced(U64 *,U64,U64,U64,U64,U64 *,U64 *);
static Store *observed;
static void event(U64 offset,U64 flags,U64 value) {
 U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=flags;observed->trace[n][2]=value;}
 else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if(offset>sizeof(observed->input)-8 || (offset&7) || width!=8 || pointer){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,8);event(offset,16,value);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value) {
 U64 offset=address-(U64)observed->input;
 if(width==8 && (offset==OFF_OFFSET || offset==BITS_OFFSET))memcpy((void *)address,&value,8);
 else observed->control[0]++;
 event(offset,272,value);
}
static void put(Store &s,unsigned offset,U64 value){memcpy((char *)s.input+offset,&value,8);}
struct Plan {unsigned id,size,pattern,request,alignment,start,best;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned size,unsigned pattern,unsigned request,unsigned alignment,unsigned start,unsigned best){out.push_back({unsigned(out.size()),size,pattern,request,alignment,start,best});};
 for(unsigned size:{0u,1u,63u,64u,65u,257u,1024u})for(unsigned pattern=0;pattern<9;pattern++)
  for(auto pair:{std::pair<unsigned,unsigned>{1,1},{4,1},{17,8},{129,64}})for(unsigned start:{0u,size/2})for(unsigned best=0;best<6;best++)
   add(size,pattern,pair.first,pair.second,start,best);
 for(unsigned pattern:{0u,1u,5u,6u})for(unsigned best:{0u,3u})add(65536,pattern,257,512,0,best);
 for(unsigned start:{64u,65u,66u})add(65,3,4,1,start,1);
 return out;
}
struct Answer {
 U64 result,off,bits;unsigned retries=0,larger=0,zero_ties=0,better_ties=0,kept_ties=0,smaller=0;
 std::vector<std::pair<U64,U64>> writes;
};
static unsigned alignmentPower(U64 off){unsigned n=0;while(off && off%2==0){n++;off/=2;}return n;}
static Answer initialize(Store &s,const Plan &p) {
 s={};s.frame[0]=p.size;s.frame[1]=p.start;s.frame[2]=p.request;s.frame[3]=p.alignment-1;s.frame[5]=RESULT_SENTINEL;
 // Mark padding occupied, so scans near a partial final word must clamp.
 for(unsigned i=0;i<OFF_OFFSET/4;i++)s.input[i]=~0u;
 std::vector<unsigned char> free(p.size,0);
 for(unsigned i=0;i<p.size;i++) {
  switch(p.pattern) {
   case 0:break;
   case 1:free[i]=1;break;
   case 2:free[i]=i%8>=1 && i%8<=3;break;
   case 3:free[i]=(i>=1 && i<4)||(i>=8 && i<11)||(i>=16 && i<19)||(i>=32 && i<35);break;
   case 4:free[i]=i<3||(i>=8 && i<11)||(i>=16 && i<19);break;
   case 5:free[i]=i<4096 || i+17>=p.size;break;
   case 6:free[i]=i>=4096;break;
   case 7:free[i]=i%128>=17 && i%128<24;break;
   case 8:free[i]=(i>=1 && i<4)||(i>=8 && i<11)||i>=32;break;
  }
  if(free[i])s.input[i/32]&=~(1u<<(i%32));
 }
 const U64 initial[][2]={{0,0},{1,3},{4,3},{8,3},{0,3},{16,4096}};
 put(s,OFF_OFFSET,initial[p.best][0]);put(s,BITS_OFFSET,initial[p.best][1]);
 Answer a={0,initial[p.best][0],initial[p.best][1],0,0,0,0,0,0,{}};
 // Independent bit-by-bit model: enumerate an aligned candidate and its
 // first occupied bit, then rank that skipped interval by size/alignment.
 U64 cursor=p.start;
 for (;;) {
  U64 first=std::min<U64>(cursor,p.size);while(first<p.size && !free[first])first++;
  U64 candidate=((first+p.alignment-1)/p.alignment)*p.alignment;
  U64 end=candidate+p.request;
  if(end>p.size){a.result=end;return a;}
  U64 occupied=candidate;while(occupied<end && free[occupied])occupied++;
  if(occupied==end){a.result=candidate;return a;}
  U64 length=occupied-candidate;bool replace=false;
  if(length>a.bits){a.larger++;replace=true;}
  else if(length==a.bits) {
   if(a.off && !candidate){a.zero_ties++;replace=true;}
   else if(a.off && candidate && alignmentPower(candidate)>alignmentPower(a.off)){a.better_ties++;replace=true;}
   else a.kept_ties++;
  }else a.smaller++;
  if(replace){a.off=candidate;a.bits=length;a.writes.push_back({OFF_OFFSET,a.off});a.writes.push_back({BITS_OFFSET,a.bits});}
  cursor=occupied+1;a.retries++;
 }
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
static void replay(Store &s,const Oracle &n,U64 count) {
 for(U64 i=0;i<count;i++)if(n.trace[i*3+1]==272)put(s,n.trace[i*3],n.trace[i*3+2]);
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,size,pattern,request,alignment,start,best,result,traced,expected,off,bits,retries,larger,zero_ties,better_ties,kept_ties,smaller,events,writes,input_errors,errors");
  for(const auto &p:cases) {
   Answer ref=initialize(s,p);Store initial=s;
   auto call=[&](bool traced){auto *base=(U64 *)s.input;return traced?zero_area_traced(base,p.size,p.start,p.request,p.alignment-1,base+OFF_OFFSET/8,base+BITS_OFFSET/8):zero_area_native(base,p.size,p.start,p.request,p.alignment-1,base+OFF_OFFSET/8,base+BITS_OFFSET/8);};
   U64 original=call(false);std::vector<U32> final(s.input,s.input+INPUT_WORDS);Store expectedImage=initial;put(expectedImage,OFF_OFFSET,ref.off);put(expectedImage,BITS_OFFSET,ref.bits);
   unsigned inputErrors=!std::equal(final.begin(),final.end(),expectedImage.input);
   s=initial;observed=&s;U64 traced=call(true);inputErrors+=!std::equal(final.begin(),final.end(),s.input);
   std::vector<std::pair<U64,U64>> writes;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(s.trace[i][1]==272)writes.push_back({s.trace[i][0],s.trace[i][2]});
   bool bad=original!=ref.result || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS || writes!=ref.writes;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.size<<','<<p.pattern<<','<<p.request<<','<<p.alignment<<','<<p.start<<','<<p.best<<','<<original<<','<<traced<<','<<ref.result<<','<<ref.off<<','<<ref.bits<<','<<ref.retries<<','<<ref.larger<<','<<ref.zero_ties<<','<<ref.better_ties<<','<<ref.kept_ties<<','<<ref.smaller<<','<<s.control[1]<<','<<writes.size()<<','<<inputErrors<<','<<bad<<'\n';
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
   Answer ref=initialize(s,p);const auto &n=expected[p.id];if(ref.result!=n.result)return 3;
   Store initial=s;unsigned runErrors=0,calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,inputErrors=0;std::array<unsigned,8> phases={};
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};
   unsigned status=0;
   while(!status && calls<8192) {
    status=enter();U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     Store prefix=initial;replay(prefix,n,count);inputErrors+=memcmp(prefix.input,s.input,sizeof(s.input))!=0;
    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   Store final=initial;put(final,OFF_OFFSET,ref.off);put(final,BITS_OFFSET,ref.bits);inputErrors+=memcmp(final.input,s.input,sizeof(s.input))!=0;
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
