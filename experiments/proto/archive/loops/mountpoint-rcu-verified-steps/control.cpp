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
extern "C" bool mountpoint_native(void *,void *,void *,void *);
extern "C" bool mountpoint_traced(void *,void *,void *,void *);
static Store *observed;
static U64 normalized(U64 value){return value?value-(U64)observed->input+ADDRESS_BASE:0;}
static U64 word(const Store &s,unsigned offset,unsigned width=8){U64 value=0;memcpy(&value,s.input+offset,width);return value;}
static void event(U64 offset,U64 width,U64 pointer,U64 value,bool write) {
 U64 n=observed->control[13]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(pointer?512:0)|(write?256:0);observed->trace[n][2]=pointer?normalized(value):value;}
 else observed->control[12]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input,value=0;
 if((width!=4 && width!=8) || offset>INPUT_BYTES-width){observed->control[12]++;return 0;}
 writer_before(observed,offset,width);memcpy(&value,observed->input+offset,width);event(offset,width,pointer,value,false);return value;
}
extern "C" void native_write(U64 address,U64 value,U64 width,U64 pointer) {
 U64 offset=address-(U64)observed->input;
 if((width!=4 && width!=8) || offset>INPUT_BYTES-width){observed->control[12]++;return;}
 memcpy(observed->input+offset,&value,width);event(offset,width,pointer,value,true);
}
struct Plan {unsigned id,depth;int candidate,boundary;bool match;unsigned hold;};
static bool success(const Plan &p){return p.candidate>=0 && (!p.match || p.boundary<0 || p.candidate<p.boundary);}
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(unsigned depth:{0u,1u,2u,8u,33u,128u}) {
  std::set<int> positions={-1};if(depth){positions.insert(0);positions.insert(depth/2);positions.insert(depth-1);}
  for(int candidate:positions)for(int boundary:positions)for(bool match:{false,true}) {
   Plan p={unsigned(out.size()),depth,candidate,boundary,match,0};out.push_back(p);
   if(success(p))for(unsigned hold:{1u,17u,257u}){p.id=out.size();p.hold=hold;out.push_back(p);}
  }
 }return out;
}
static unsigned mount(unsigned i){return MOUNTS+i*MOUNT_STRIDE;}
static unsigned point(const Plan &p,unsigned i){return p.candidate==int(i)?CANDIDATE_DENTRY:ROOT_DENTRIES+(i+1)*16;}
static U32 finalSequence(const Plan &p){return p.hold?2:p.id%3==0?0:p.id%3==1?2:0xfffffffeu;}
static void initialize(Store &s,const Plan &p,U64 base) {
 s={};memset(s.input,0xa7,INPUT_BYTES);
 s.frame[0]=base+mount(0);s.frame[1]=base+ROOT_PATH;s.frame[2]=base+OUTPUT_PATH;s.frame[3]=base+OUTPUT_SEQ;s.frame[5]=RESULT_SENTINEL;
 s.control[0]=p.hold;s.control[1]=finalSequence(p);
 for(unsigned i=0;i<=p.depth;i++) {
  put64(&s,mount(i)+MOUNT_PARENT,base+mount(i<p.depth?i+1:i));
  put64(&s,mount(i)+MOUNT_POINT,base+(i<p.depth?point(p,i):ROOT_DENTRIES+i*16));
  put64(&s,mount(i)+MOUNT_VFS,base+ROOT_DENTRIES+i*16);
 }
 put64(&s,ROOT_PATH,base+mount(p.match && p.boundary>=0?p.boundary+1:0)+MOUNT_VFS);
 put64(&s,ROOT_PATH+8,base+(p.boundary>=0?point(p,p.boundary):ROOT_DENTRIES+200*16));
 put64(&s,OUTPUT_PATH,base+ROOT_DENTRIES);put64(&s,OUTPUT_PATH+8,base+ROOT_DENTRIES+16);put32(&s,OUTPUT_SEQ,0xdeadbeefu);
 put32(&s,CANDIDATE_DENTRY+DENTRY_SEQ,p.hold?1:finalSequence(p));
}
static std::array<unsigned char,INPUT_BYTES> image(Store &s,const Plan &p) {
 std::array<unsigned char,INPUT_BYTES> bytes;memcpy(bytes.data(),s.input,INPUT_BYTES);
 auto normalize=[&](unsigned offset){U64 value=normalized(word(s,offset));memcpy(bytes.data()+offset,&value,8);};
 for(unsigned offset:{ROOT_PATH,ROOT_PATH+8,OUTPUT_PATH,OUTPUT_PATH+8})normalize(offset);
 for(unsigned i=0;i<=p.depth;i++)for(unsigned field:{MOUNT_PARENT,MOUNT_POINT,MOUNT_VFS})normalize(mount(i)+field);
 return bytes;
}
static unsigned outputErrors(const Store &s,const Plan &p,U64 base) {
 return word(s,OUTPUT_PATH)!=(success(p)?base+mount(p.candidate+1)+MOUNT_VFS:base+ROOT_DENTRIES)
  || word(s,OUTPUT_PATH+8)!=(success(p)?base+CANDIDATE_DENTRY:base+ROOT_DENTRIES+16)
  || word(s,OUTPUT_SEQ,4)!=(success(p)?finalSequence(p):0xdeadbeefu);
}
static unsigned stableOriginal(const Plan &p) {
 static Store original;initialize(original,p,(U64)original.input);
 put32(&original,CANDIDATE_DENTRY+DENTRY_SEQ,finalSequence(p));
 auto before=original;bool result=mountpoint_native(original.input+mount(0),original.input+ROOT_PATH,original.input+OUTPUT_PATH,original.input+OUTPUT_SEQ);
 unsigned bad=result!=success(p) || outputErrors(original,p,(U64)original.input);
 memcpy(before.input+OUTPUT_PATH,original.input+OUTPUT_PATH,16);memcpy(before.input+OUTPUT_SEQ,original.input+OUTPUT_SEQ,4);
 return bad || memcmp(&before,&original,sizeof(original));
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::array<unsigned char,INPUT_BYTES> final;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,depth,candidate,boundary,root_match,hold,result,expected,events,sequence_reads,writes,original_errors,errors");
  for(const auto &p:cases) {
   initialize(s,p,(U64)s.input);observed=&s;unsigned originalErrors=stableOriginal(p);
   bool result=mountpoint_traced(s.input+mount(0),s.input+ROOT_PATH,s.input+OUTPUT_PATH,s.input+OUTPUT_SEQ);
   auto final=image(s,p);unsigned writes=0;for(U64 i=0;i<s.control[13] && i<TRACE_EVENTS;i++)writes+=(s.trace[i][1]&256)!=0;
   unsigned bad=result!=success(p) || outputErrors(s,p,(U64)s.input) || originalErrors || s.control[12] || s.control[13]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[13];for(U64 i=0;i<s.control[13]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];
   for(unsigned value:final)oracle<<' '<<value;oracle<<'\n';
   std::cout<<p.id<<','<<p.depth<<','<<p.candidate<<','<<p.boundary<<','<<p.match<<','<<p.hold<<','<<result<<','<<success(p)<<','<<s.control[13]<<','<<s.control[2]<<','<<writes<<','<<originalErrors<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;
  o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;
  for(auto &v:o.final){unsigned value;if(!(oracle>>value) || value>255)return 3;v=value;}expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,result,oracle,events,calls,pending,phase1,phase2,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,pending_output_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 std::ofstream odd("/output/permanent-odd.csv");odd<<"quantum,groups,status,phase,sequence_reads,events,result_untouched,path_written,sequence_untouched,errors\n";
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
   unsigned calls=0,pending=0,prefixErrors=0,pendingResultErrors=0,pendingOutputErrors=0;std::array<unsigned,2> phases={};unsigned status=0;
   while(!status && calls<32768) {
    status=enter();calls++;U64 count=s.control[13];
    if(count>n.events || count>TRACE_EVENTS)prefixErrors++;
    else {
     prefixErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);
     U64 path=ADDRESS_BASE+ROOT_DENTRIES,dentry=ADDRESS_BASE+ROOT_DENTRIES+16,sequence=0xdeadbeefu;
     for(U64 i=0;i<count;i++)if(n.trace[i*3+1]&256){U64 offset=n.trace[i*3],value=n.trace[i*3+2];if(offset==OUTPUT_PATH)path=value;else if(offset==OUTPUT_PATH+8)dentry=value;else if(offset==OUTPUT_SEQ)sequence=value;else pendingOutputErrors++;}
     pendingOutputErrors+=word(s,OUTPUT_PATH)!=path || word(s,OUTPUT_PATH+8)!=dentry || word(s,OUTPUT_SEQ,4)!=sequence;
    }
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)prefixErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],events=s.control[13];unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(events!=n.events);
   if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   unsigned inputErrors=memcmp(s.input,n.final.data(),INPUT_BYTES)!=0,accessErrors=s.control[12];
   Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));calls++;
   s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));calls++;
   errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors+pendingOutputErrors;executed++;
   std::cout<<q<<','<<p.id<<','<<result<<','<<n.result<<','<<events<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<','<<pendingOutputErrors<<'\n';
  }
  Plan forever={0,1,0,-1,false,0};initialize(s,forever,ADDRESS_BASE);put32(&s,CANDIDATE_DENTRY+DENTRY_SEQ,1);runErrors=0;unsigned status=0;
  for(unsigned i=0;i<64;i++){status=enter();if(status)break;}
  bool pathWritten=word(s,OUTPUT_PATH)==ADDRESS_BASE+mount(1)+MOUNT_VFS && word(s,OUTPUT_PATH+8)==ADDRESS_BASE+CANDIDATE_DENTRY;
  bool sequenceUntouched=word(s,OUTPUT_SEQ,4)==0xdeadbeefu;
  unsigned bad=status!=0 || s.frame[5]!=RESULT_SENTINEL || !pathWritten || !sequenceUntouched || s.control[12] || runErrors || s.control[2]!=64*q+1;
  errors+=bad;odd<<q<<",64,"<<status<<','<<s.frame[4]<<','<<s.control[2]<<','<<s.control[13]<<','<<(s.frame[5]==RESULT_SENTINEL)<<','<<pathWritten<<','<<sequenceUntouched<<','<<bad<<'\n';odd.flush();
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
