// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <zlib.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include <algorithm>
#include <climits>
#include <iostream>
#include "fixture.h"
extern "C" unsigned lookup_native(void *,void *,U64,unsigned,unsigned);
extern "C" unsigned lookup_traced(void *,void *,U64,unsigned,unsigned);
extern "C" {extern U64 vmemmap_base;}
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 kind) {
 U64 base=(U64)observed->input,offset=address-base,value=0;
 if(width!=8 || (kind!=3 && offset>sizeof(observed->input)-8) || (kind==3 && address!=(U64)&vmemmap_base)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,8);U64 count=observed->control[1]++;
 if(count<TRACE_EVENTS){observed->trace[count][0]=kind==3?~0ULL:offset;observed->trace[count][1]=width|(kind<<8);observed->trace[count][2]=kind==3?value-base:value;}return value;
}
struct Plan {unsigned id,order,offset,start,maximum,pattern,kind,flags,folio;U64 pfn;};
static std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned order,unsigned offset,unsigned start,unsigned maximum,unsigned pattern,unsigned kind,unsigned flags,unsigned folio,U64 pfn=0x1000ULL){
  out.push_back({unsigned(out.size()),order,offset,start,maximum,pattern,kind,flags,folio,pfn});
 };
 for(unsigned folio:{0u,1u})for(unsigned maximum:{0u,1u,2u,512u,0xffffffffu})for(unsigned flags:{0u,1u,2u,4u,5u,7u,0xffffffffu})
  add(0,0,0,maximum,0,0,flags,folio);
 for(unsigned order:{1u,4u,9u}) {
  unsigned size=1u<<order;
  for(unsigned offset:{0u,size-1})for(unsigned start:{0u,511u}) {
   std::vector<unsigned> maxima={1,std::min(17u,512-start),512-start};std::sort(maxima.begin(),maxima.end());maxima.erase(std::unique(maxima.begin(),maxima.end()),maxima.end());
   for(unsigned maximum:maxima)for(unsigned pattern=0;pattern<9;pattern++)for(unsigned kind:{0u,2u})for(unsigned flags:{0u,1u,2u,4u,5u,7u})
    add(order,offset,start,maximum,pattern,kind,flags,2);
  }
 }
 for(unsigned flags:{0u,1u,2u,4u,5u,7u})for(unsigned kind:{0u,2u}) {
  add(9,0,0,512,8,kind,flags,2,(1ULL<<40)-1024);
  add(9,0,0,0,0,kind,flags,2);
 }
 for(unsigned policy:{0u,1u,4u,5u})for(unsigned ignored:{2u,0x80000000u,0xfffffffau})for(unsigned pattern:{0u,2u,3u,4u,8u})for(unsigned kind:{0u,2u})add(9,0,0,17,pattern,kind,policy|ignored,2);
 return out;
}
static constexpr U64 pfnMask=((1ULL<<40)-1)<<12,dirty=64,savedDirty=1ULL<<58,writeBit=2,young=32;
static U64 flags(const Plan &p){return (p.kind==2?256|4:1|4)|writeBit|dirty|young;}
static U64 pteValue(const Plan &p,unsigned i){U64 pfn=(p.pfn+p.offset+i)<<12;return (p.kind==2?~pfn&pfnMask:pfn)|flags(p);}
static U64 pageNumber(U64 value) {return ((value && !(value&1)?~value:value)&pfnMask)>>12;}
static bool sameAttributes(U64 a,U64 b,unsigned policy) {
 // A separate flag model: invariant attributes, requested write equality,
 // and dirty representation before or after write protection.
 if((a&~(pfnMask|dirty|savedDirty|writeBit|young))!=(b&~(pfnMask|dirty|savedDirty|writeBit|young)))return false;
 if(policy&4) {
  if(bool(a&writeBit)!=bool(b&writeBit))return false;
  if((policy&1) && (a&(dirty|savedDirty))!=(b&(dirty|savedDirty)))return false;
 }else if((policy&1) && bool(a&(dirty|savedDirty))!=bool(b&(dirty|savedDirty)))return false;
 return true;
}
static U64 initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base;s.frame[1]=p.folio?base:0;s.frame[2]=p.folio==2?base+(PTE_WORD+p.start)*8:0;s.frame[5]=~0ULL;
 s.control[4]=p.maximum;s.control[5]=base-p.pfn*64;s.control[7]=p.flags;
 s.input[0]=p.folio==2?64:0;s.input[8]=p.order;
 for(unsigned i=0;i<512;i++)s.input[PTE_WORD+i]=0x12345678abcdef00ULL^i;
 if(p.folio!=2){s.frame[3]=0xfedcba9876543210ULL;return 1;}
 unsigned extent=std::min(p.maximum,(1u<<p.order)-p.offset),stop=extent>1?1+(extent-1)/2:1;
 for(unsigned i=0;i<std::max(extent,1u);i++) {
  U64 value=pteValue(p,i);
  if(p.pattern==1 && i)value^=young;
  if(i==stop) {
   if(p.pattern==2)value^=dirty;
   if(p.pattern==3)value^=writeBit;
   if(p.pattern==4)value^=savedDirty;
   if(p.pattern==5)value^=1ULL<<12;
   if(p.pattern==6)value^=4;
   if(p.pattern==7)value^=1ULL<<63;
   if(p.pattern==8)value=(value&~(writeBit|dirty))|savedDirty;
  }
  s.input[PTE_WORD+p.start+i]=value;
 }
 s.frame[3]=s.input[PTE_WORD+p.start];
 U64 count=extent?1:0;
 while(count<extent) {
  U64 value=s.input[PTE_WORD+p.start+count];
  if(pageNumber(value)!=p.pfn+p.offset+count || !sameAttributes(value,s.frame[3],p.flags))break;
  count++;
 }
 return count;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,reads;std::vector<U64> trace;};
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 auto cases=plans();unsigned errors=0,executed=0;libbpf_set_print(diagnostic);static Store s;
 if(native) {
  std::ofstream oracle("/output/oracle.txt");puts("id,order,offset,start,maximum,pattern,kind,pfn,flags,folio,result,traced_result,expected,reads,input_errors,errors");
  for(const auto &p:cases) {
   U64 base=(U64)s.input,expected=initialize(s,p,base);std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   vmemmap_base=s.control[5];U64 original=lookup_native((void *)s.frame[1],(void *)s.frame[2],s.frame[3],p.maximum,p.flags);
   observed=&s;U64 traced=lookup_traced((void *)s.frame[1],(void *)s.frame[2],s.frame[3],p.maximum,p.flags);
   unsigned inputErrors=!std::equal(before.begin(),before.end(),s.input);
   bool bad=original!=expected || traced!=original || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<original<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.order<<','<<p.offset<<','<<p.start<<','<<p.maximum<<','<<p.pattern<<','<<p.kind<<','<<p.pfn<<','<<p.flags<<','<<p.folio<<','<<original<<','<<traced<<','<<expected<<','<<s.control[1]<<','<<inputErrors<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;
  o.trace.resize(o.reads*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 unsigned phaseForPolicy[8]={};std::ifstream phaseFile("/phases.txt");unsigned policyId,phaseId;while(phaseFile>>policyId>>phaseId){if(policyId>=8 || phaseId<1 || phaseId>4)return 3;phaseForPolicy[policyId]=phaseId;}for(unsigned policy:{0u,1u,4u,5u})if(!phaseForPolicy[policy])return 3;
 puts("variant,id,order,offset,start,maximum,pattern,kind,pfn,flags,folio,result,oracle,reads,calls,pending,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,input_prefix_errors,scratch_errors,staging_changes");
 std::ofstream admission("/output/admission.csv");admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";
 gzFile snapshots=gzopen("/output/pending.bin.z","wb"),histories=gzopen("/output/histories.bin.z","wb");if(!snapshots || !histories)return 4;
 for(unsigned q:{0u,1u,2u}) {
  std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();if(!q)return 5;
  auto run=[&](){bpf_test_run_opts test={};test.sz=sizeof(test);if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  s={};s.frame[4]=88;unsigned key=0;
  if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY) || run()!=3 || bpf_map_lookup_elem(mapfd,&key,&s))return 7;
  U64 base=s.frame[0];if(!base || (base&4095))return 7;
  for(const auto &p:cases) {
   U64 ref=initialize(s,p,base);if(ref!=expected[p.id].result)return 3;std::vector<U64> before(s.input,s.input+INPUT_WORDS);
   unsigned calls=0,pending=0,status=0,runErrors=0,pendingResultErrors=0,prefixErrors=0,inputPrefixErrors=0,scratchErrors=0,changedStaging=0;
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned rv=run();if(rv==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return rv;};
   while(!status && calls<8192){
    status=enter();U64 observedReads=s.control[1];auto &oracleCase=expected[p.id];
    if(observedReads>oracleCase.reads || observedReads>TRACE_EVENTS)prefixErrors++;
    else prefixErrors+=!std::equal(oracleCase.trace.begin(),oracleCase.trace.begin()+observedReads*3,(U64 *)s.trace);
    if(!status){pending++;pendingResultErrors+=s.frame[5]!=~0ULL;
     unsigned policy=p.flags&5,phase=q==1?1:phaseForPolicy[policy];if(s.frame[4]!=phase)prefixErrors++;
     U64 scratch=0;for(U64 i=0;i<observedReads && i<TRACE_EVENTS;i++)if(s.trace[i][0]>=PTE_WORD*8 && s.trace[i][0]<INPUT_WORDS*8 && s.trace[i][1]==8)scratch=s.trace[i][2];scratchErrors+=s.control[6]!=scratch;
     inputPrefixErrors+=!std::equal(before.begin(),before.end(),s.input);U64 h[4]={q,p.id,observedReads,base};gzwrite(snapshots,h,sizeof(h));gzwrite(snapshots,s.frame,sizeof(s.frame));gzwrite(snapshots,s.input,sizeof(s.input));gzwrite(snapshots,s.control,sizeof(s.control));
     U64 replacement=p.flags^(pending%3==1?1:pending%3==2?4:5);changedStaging+=s.control[7]!=replacement;s.control[7]=replacement;
    }
   }
   U64 result=s.frame[5],reads=s.control[1],readErrors=s.control[0];U64 h[4]={q,p.id,reads,base};gzwrite(histories,h,sizeof(h));gzwrite(histories,s.trace,std::min<U64>(reads,TRACE_EVENTS)*24);gzwrite(histories,s.input,sizeof(s.input));auto &n=expected[p.id];
   unsigned resultErrors=status!=1 || result!=n.result,traceErrors=prefixErrors+(reads!=n.reads),inputErrors=!std::equal(before.begin(),before.end(),s.input);
   if(reads<=TRACE_EVENTS && reads==n.reads)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;
   Store completed=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=inputPrefixErrors+scratchErrors+pendingResultErrors+resultErrors+traceErrors+inputErrors+readErrors+doneErrors+invalidErrors+runErrors;
   executed++;
   std::cout<<q<<','<<p.id<<','<<p.order<<','<<p.offset<<','<<p.start<<','<<p.maximum<<','<<p.pattern<<','<<p.kind<<','<<p.pfn<<','<<p.flags<<','<<p.folio<<','<<result<<','<<n.result<<','<<reads<<','<<calls<<','<<pending<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<readErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors<<','<<inputPrefixErrors<<','<<scratchErrors<<','<<changedStaging<<'\n';
  }bpf_object__close(o);
 }
 gzclose(snapshots);gzclose(histories);std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<executed<<','<<errors<<'\n';return errors?6:0;
}
