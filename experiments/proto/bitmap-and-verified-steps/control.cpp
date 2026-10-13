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
extern "C" U64 bitmap_native(const U64 *,const U64 *,U64);
extern "C" U64 bitmap_traced(const U64 *,const U64 *,U64);
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,index=offset>>3,value=0;
 if(width!=8 || pointer || (offset&7) || index>=INPUT_WORDS){observed->control[0]++;return 0;}
 memcpy(&value,observed->input+index,8);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=index;observed->trace[n][1]=value;}
 else observed->control[0]++;
 return value;
}
struct Plan {unsigned id,pattern;U64 bits,position;bool alias;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(U64 bits:{0ULL,1ULL,2ULL,31ULL,32ULL,33ULL,63ULL,64ULL,65ULL,66ULL,127ULL,128ULL,129ULL,255ULL,256ULL,257ULL,511ULL,512ULL,513ULL,1023ULL,1024ULL,1025ULL,4095ULL,4096ULL,4097ULL,16383ULL,16384ULL,16385ULL,65535ULL,65536ULL})
  for(unsigned pattern=0;pattern<13;pattern++)out.push_back({unsigned(out.size()),pattern,bits,0,pattern==12});
 for(U64 bits:{129ULL,130ULL,1024ULL})for(U64 pos=0;pos<129;pos++)out.push_back({unsigned(out.size()),13,bits,pos,false});
 for(U64 pos:{4094ULL,4095ULL,4096ULL,16382ULL,16383ULL,16384ULL,65533ULL,65534ULL,65535ULL})
  out.push_back({unsigned(out.size()),13,65536,pos,false});
 return out;
}
static void initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base;s.frame[1]=p.alias?base:base+BITMAP_WORDS*8;s.frame[2]=p.bits;s.frame[5]=RESULT_SENTINEL;
 auto set=[&](unsigned array,U64 bit){if(bit<BITMAP_WORDS*64)s.input[array*BITMAP_WORDS+bit/64]|=1ULL<<(bit%64);};
 if(p.pattern==1)std::fill(std::begin(s.input),std::end(s.input),~0ULL);
 if(p.pattern==5)std::fill(std::begin(s.input)+BITMAP_WORDS,std::end(s.input),~0ULL);
 if(p.pattern==6)std::fill(std::begin(s.input),std::begin(s.input)+BITMAP_WORDS,~0ULL);
 if(p.pattern==7)for(U64 i=0;i<BITMAP_WORDS;i++){s.input[i]=0x5555555555555555ULL;s.input[BITMAP_WORDS+i]=0xaaaaaaaaaaaaaaaaULL;}
 if(p.bits) {
  if(p.pattern==2){set(0,0);set(1,0);}
  if(p.pattern==3){set(0,p.bits-1);set(1,p.bits-1);}
  if(p.pattern==4){set(0,0);if(p.bits>1)set(1,p.bits-1);}
  if(p.pattern==8){std::fill(std::begin(s.input),std::begin(s.input)+BITMAP_WORDS,~0ULL);for(U64 bit=5;bit<p.bits;bit+=17)set(1,bit);}
  if(p.pattern==9){set(0,p.bits/2);std::fill(std::begin(s.input)+BITMAP_WORDS,std::end(s.input),~0ULL);s.input[BITMAP_WORDS+(p.bits/2)/64]&=~(1ULL<<((p.bits/2)%64));}
  if(p.pattern==12){set(0,p.bits-1);set(1,0);}
 }
 if(p.pattern==10 || p.pattern==11)for(U64 bit=p.bits;bit<((p.bits+63)/64)*64;bit++){set(0,bit);set(1,bit);}
 if(p.pattern==11 && p.bits){set(0,0);set(1,0);}
 if(p.pattern==13){set(0,p.position);set(1,p.position);}
}
static U64 model(const Store &s,U64 bits,bool alias) {
 for(U64 bit=0;bit<bits;bit++)if((s.input[bit/64]>>(bit%64))&1)
  if((s.input[(alias?0:BITMAP_WORDS)+bit/64]>>(bit%64))&1)return bit;
 return bits;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,bits,pattern,position,alias,result,traced_result,model,reads,errors,input_errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input);observed=&s;std::array<U64,INPUT_WORDS> before;std::copy(std::begin(s.input),std::end(s.input),before.begin());
   const U64 *second=s.input+(p.alias?0:BITMAP_WORDS);U64 expected=model(s,p.bits,p.alias),result=bitmap_native(s.input,second,p.bits),traced=bitmap_traced(s.input,second,p.bits);
   unsigned changed=!std::equal(before.begin(),before.end(),std::begin(s.input));
   unsigned bad=result!=expected || traced!=result || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad+changed;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*2 && i<TRACE_EVENTS*2;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.bits<<','<<p.pattern<<','<<p.position<<','<<p.alias<<','<<result<<','<<traced<<','<<expected<<','<<s.control[1]<<','<<bad<<','<<changed<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*2);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,bits,pattern,position,alias,result,oracle,reads,calls,pending,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");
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
   std::array<U64,INPUT_WORDS> before;std::copy(std::begin(s.input),std::end(s.input),before.begin());
   unsigned calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,status=0;
   while(!status && calls<4096) {
    status=enter();calls++;U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*2,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]!=1)prefixErrors++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=!std::equal(before.begin(),before.end(),std::begin(s.input)),accessErrors=s.control[0];
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;
   s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<p.bits<<','<<p.pattern<<','<<p.position<<','<<p.alias<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted==2?0:5;
}
