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
#include <set>
#include "fixture.h"
extern "C" void *find_native(void *,U64);
extern "C" void *find_traced(void *,U64);
static Store *observed;
static U64 normalized(U64 value){return value>=(U64)observed->input && value<(U64)observed->input+INPUT_BYTES?value-(U64)observed->input+ADDRESS_BASE:value;}
static U64 word(const Store &s,unsigned offset,unsigned width=8){U64 value=0;memcpy(&value,s.input+offset,width);return value;}
static void event(U64 offset,U64 width,U64 pointer,U64 value,bool write) {
 U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0)|(write?256:0);observed->trace[n][2]=pointer?normalized(value):value;}
 else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if((width!=1 && width!=8) || offset>INPUT_BYTES-width){observed->control[0]++;return 0;}
 memcpy(&value,observed->input+offset,width);event(offset,width,pointer,value,false);return value;
}
extern "C" void native_write(U64 address,U64 value,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input;
 if((width!=1 && width!=8) || offset>INPUT_BYTES-width){observed->control[0]++;return;}
 memcpy(observed->input+offset,&value,width);event(offset,width,pointer,value,true);
}
struct Plan {unsigned id,height,mode,start;U64 max;unsigned pattern;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(unsigned height:{1u,2u,3u})for(unsigned mode:{0u,1u})for(unsigned start:{0u,63u})for(U64 max:{63ULL,255ULL,4159ULL,~0ULL})for(unsigned pattern=0;pattern<8;pattern++)out.push_back({unsigned(out.size()),height,mode,start,max,pattern});
 for(unsigned mode:{0u,1u,2u,3u,4u})for(U64 max:{0ULL,1ULL,~0ULL})for(unsigned pattern:{0u,1u,6u,7u})out.push_back({unsigned(out.size()),0,mode,0,max,pattern});
 for(unsigned height:{1u,2u,3u})for(unsigned mode:{2u,4u})for(U64 max:{0ULL,~0ULL})for(unsigned pattern:{0u,1u})out.push_back({unsigned(out.size()),height,mode,0,max,pattern});
 for(unsigned height:{1u,2u,3u})for(unsigned mode:{0u,1u})for(unsigned pattern:{0u,1u,6u})out.push_back({unsigned(out.size()),height,mode,63,0,pattern});
 return out;
}
static unsigned node(unsigned level){return NODE_BASE+level*NODE_STRIDE;}
static unsigned countNodes(const Plan &p){return p.height>=2?5:p.height;}
static U64 entry(unsigned pattern,U64 base){return pattern==6?1026:pattern==7?247:base+PAYLOAD;}
static int occupied(const Plan &p){if(p.pattern==0)return -1;if(p.pattern==1 || p.pattern==6 || p.pattern==7)return p.start+1;if(p.pattern==2)return 63;if(p.pattern==3)return 64;if(p.pattern==4)return 4096;return 4113;}
static void initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base+CURSOR;s.frame[1]=p.max;s.frame[5]=RESULT_SENTINEL;
 put64(&s,CURSOR,base+ROOT);put64(&s,CURSOR+8,p.start);
 s.input[CURSOR+16]=0;s.input[CURSOR+17]=0;s.input[CURSOR+18]=p.start%64;s.input[CURSOR+19]=0xa5;
 U64 initial=p.mode==0?3:p.mode==2?1:p.mode==3?0:p.mode==4?((U64(-12)<<2)|2):!p.height?0:base+node(p.height==3?2:p.height==2?1:0);
 put64(&s,CURSOR+24,initial);put64(&s,CURSOR+32,base+PAYLOAD+8);put64(&s,CURSOR+40,0);put64(&s,CURSOR+48,0);
 U64 leaf=entry(p.pattern,base);put64(&s,PAYLOAD,0x1122334455667788ULL);put64(&s,PAYLOAD+8,0x8877665544332211ULL);
 if(!p.height){put64(&s,ROOT+8,p.pattern?leaf:0);return;}
 put64(&s,ROOT+8,base+node(0)+2);
 for(unsigned level=0;level<countNodes(p);level++) {
  unsigned shift=p.height==3?(level==0?12:level==1 || level==3?6:0):p.height==2 && !level?6:0;
  unsigned offset=p.height==3?(level==3?1:0):level?level-1:0;
  int parent=p.height==3?(level==0?-1:level==2?1:level==4?3:0):level?0:-1;
  s.input[node(level)]=shift;s.input[node(level)+1]=offset;
  put64(&s,node(level)+8,parent<0?0:base+node(parent));put64(&s,node(level)+16,base+ROOT);
 }
 if(p.height==2)for(unsigned group=0;group<4;group++)put64(&s,node(0)+40+group*8,base+node(group+1)+2);
 if(p.height==3) {
  put64(&s,node(0)+40,base+node(1)+2);put64(&s,node(1)+40,base+node(2)+2);
  put64(&s,node(0)+48,base+node(3)+2);put64(&s,node(3)+40,base+node(4)+2);
 }
 int position=occupied(p);unsigned capacity=p.height==3?4160:p.height==2?256:64;
 if(position>=0 && unsigned(position)<capacity && !(p.height==3 && position>=64 && position<4096)) {
  unsigned level=p.height==3?(position>=4096?4:2):p.height==2?unsigned(position)/64+1:0,slot=unsigned(position)%64;
  put64(&s,node(level)+40+slot*8,leaf);
 }
}
static U64 model(const Plan &p) {
 if(p.mode==2 || p.mode==3 || p.mode==4 || p.start>p.max)return 0;
 if(!p.height)return p.mode==0 && p.pattern?entry(p.pattern,ADDRESS_BASE):0;
 int at=occupied(p);U64 first=p.start+(p.mode==1);unsigned capacity=p.height==3?4160:p.height==2?256:64;
 if(at<0 || unsigned(at)>=capacity || (p.height==3 && at>=64 && at<4096))return 0;
 return U64(at)>=first && U64(at)<=p.max?entry(p.pattern,ADDRESS_BASE):0;
}
static std::array<unsigned char,INPUT_BYTES> image(Store &s,const Plan &p) {
 std::array<unsigned char,INPUT_BYTES> bytes;memcpy(bytes.data(),s.input,INPUT_BYTES);
 auto normal=[&](unsigned offset){U64 value=normalized(word(s,offset));memcpy(bytes.data()+offset,&value,8);};
 normal(ROOT+8);for(unsigned field:{0u,24u,32u,40u,48u})normal(CURSOR+field);
 for(unsigned level=0;level<countNodes(p);level++) {
  for(unsigned field:{8u,16u})normal(node(level)+field);
  for(unsigned slot=0;slot<64;slot++)normal(node(level)+40+slot*8);
 }return bytes;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::array<unsigned char,INPUT_BYTES> final;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,height,mode,start,max,pattern,result,original,model,events,writes,node,offset,original_errors,errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input);observed=&s;auto before=image(s,p);
   U64 original=normalized((U64)find_native(s.input+CURSOR,p.max));auto originalFinal=image(s,p);
   auto permitted=before;memcpy(permitted.data()+CURSOR+24,originalFinal.data()+CURSOR+24,8);permitted[CURSOR+18]=originalFinal[CURSOR+18];memcpy(permitted.data()+CURSOR+8,originalFinal.data()+CURSOR+8,8);
   unsigned originalErrors=original!=model(p) || permitted!=originalFinal;
   initialize(s,p,(U64)s.input);U64 result=normalized((U64)find_traced(s.input+CURSOR,p.max));
   auto final=image(s,p);unsigned writes=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)writes+=(s.trace[i][1]&256)!=0;
   unsigned bad=result!=original || final!=originalFinal || originalErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];
   for(unsigned value:final)oracle<<' '<<value;oracle<<'\n';
   std::cout<<p.id<<','<<p.height<<','<<p.mode<<','<<p.start<<','<<p.max<<','<<p.pattern<<','<<result<<','<<original<<','<<model(p)<<','<<s.control[1]<<','<<writes<<','<<normalized(word(s,CURSOR+24))<<','<<word(s,CURSOR+18,1)<<','<<originalErrors<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;
  for(auto &v:o.final){unsigned value;if(!(oracle>>value) || value>255)return 3;v=value;}expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,events,calls,pending,phase1,phase2,phase3,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,pending_output_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(8<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?2:4;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
  admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  unsigned key=0,runErrors=0;
  auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}return status;};
  for(const auto &p:cases) {
   initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];runErrors=0;
   unsigned calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,pendingOutputErrors=0;std::array<unsigned,3> phases={};std::array<unsigned char,INPUT_BYTES> replay;memcpy(replay.data(),s.input,INPUT_BYTES);U64 applied=0;unsigned status=0;
   while(!status && calls<32768) {
    status=enter();calls++;U64 count=s.control[1];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     for(;applied<count;applied++)if(n.trace[applied*3+1]&256) {
      U64 offset=n.trace[applied*3],kind=n.trace[applied*3+1],value=n.trace[applied*3+2],width=(kind&254)>>1;
      if(offset>INPUT_BYTES-width || (width!=1 && width!=8)){pendingOutputErrors++;continue;}
      memcpy(replay.data()+offset,&value,width);
     }
     pendingOutputErrors+=memcmp(s.input,replay.data(),INPUT_BYTES)!=0;
    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>3)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[1];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=memcmp(s.input,n.final.data(),INPUT_BYTES)!=0,accessErrors=s.control[0];
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;
   s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors+pendingOutputErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<phases[2]<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<','<<pendingOutputErrors<<'\n';
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
