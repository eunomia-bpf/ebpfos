// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <asm/prctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <memory>
#include <cstdarg>
#include <algorithm>
#include "cases.h"
extern "C" {alignas(64) U64 cyc2ns[8];extern int __use_tsc;alignas(64) extern U64 jiffies_64;U64 clock_native();U64 clock_observed();}
int __use_tsc;alignas(64) U64 jiffies_64;
static Store *observed;
extern "C" void native_before(U64 offset,U64 width){writer_before(observed,offset,width);}
extern "C" void native_event(U64 tag,U64 flags,U64 value){event(observed,tag,flags,value);}
static U64 counter(){unsigned low,high;asm volatile("lfence; rdtsc; lfence":"=a"(low),"=d"(high)::"memory");return ((U64)high<<32)|low;}
struct Oracle {U64 result,tsc,reads,attempts,area[8],control[16];std::vector<U64> events;};
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);auto storage=std::make_unique<Store>();auto snapshot=std::make_unique<Store>();Store &s=*storage;observed=&s;
 if(native) {
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 7;U64 oldGS=0;if(syscall(SYS_arch_prctl,ARCH_GET_GS,&oldGS))return 7;U64 delta=(U64)s.area-(U64)cyc2ns;if(syscall(SYS_arch_prctl,ARCH_SET_GS,delta)){perror("set private GS relocation delta");return 7;}
  std::ofstream("/output/gs.csv")<<"origin_address,area_address,gs_delta,source_bytes,cpu\n"<<(U64)cyc2ns<<','<<(U64)s.area<<','<<delta<<",40,0\n";
  puts("id,key,sequence,mult,shift,offset,retries,delta,jiffies,counter,result,expected,fresh_original,before_counter,after_counter,fresh_diff,attempts,reads,tsc_reads,generations,input_errors,bracket_errors,errors");std::ofstream oracle("/output/oracle.bin",std::ios::binary);
  for(const auto &p:cases) {
   initialize(s,p);__use_tsc=p.key;jiffies_64=p.jiffies;U64 result=clock_observed(),expected=model(s,s.globals[2]),tsc=s.globals[2],reads=s.control[8],attempts=s.control[6];*snapshot=s;
   U64 before=counter(),fresh=clock_native(),after=counter();unsigned input=memcmp(s.area,snapshot->area,sizeof(s.area))!=0 || __use_tsc!=p.key || jiffies_64!=p.jiffies;unsigned bracket=0;
   if(p.key>0){auto lo=model_wide(s,before),hi=model_wide(s,after);bracket=after<before || hi<lo || (unsigned __int128)(fresh-(U64)lo)>hi-lo;}else bracket=fresh!=expected;
   bool bad=result!=expected || attempts!=(p.key>0?p.retries+1:0) || s.control[7]!=(p.key>0?1u:0u) || s.control[10]!=p.retries || s.control[9] || reads>TRACE_EVENTS || input || bracket;errors+=bad;
   U64 h[5]={p.id,result,tsc,reads,attempts};oracle.write((char *)h,sizeof(h));oracle.write((char *)s.area,sizeof(s.area));oracle.write((char *)s.control,sizeof(s.control));oracle.write((char *)s.trace,reads*3*8);
   printf("%u,%d,%u,%u,%u,%llu,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%llu,%llu,%llu,%llu,%u,%u,%u\n",p.id,p.key,p.sequence,p.mult,p.shift,p.offset,p.retries,p.delta,p.jiffies,tsc,result,expected,fresh,before,after,fresh!=result,attempts,reads,s.control[7],s.control[10],input,bracket,bad);
  }
  if(syscall(SYS_arch_prctl,ARCH_SET_GS,oldGS))return 7;return errors?3:0;
 }
 std::ifstream oracle("/oracle.bin",std::ios::binary);std::vector<Oracle> expected;for(const auto &p:cases) {
  U64 h[5];if(!oracle.read((char *)h,sizeof(h)) || h[0]!=p.id || h[3]>TRACE_EVENTS)return 3;Oracle n={h[1],h[2],h[3],h[4],{}, {},std::vector<U64>(h[3]*3)};if(!oracle.read((char *)n.area,sizeof(n.area)) || !oracle.read((char *)n.control,sizeof(n.control)) || !oracle.read((char *)n.events.data(),n.events.size()*8))return 3;expected.push_back(std::move(n));
 }char extra;if(oracle.read(&extra,1))return 3;
 puts("quantum,id,key,sequence,mult,shift,offset,retries,delta,jiffies,counter,result,oracle,attempts,reads,tsc_reads,generations,calls,pending,pending_result_errors,pending_tsc_errors,pending_attempt_errors,trace_errors,area_errors,global_errors,control_errors,result_errors,provider_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";std::ofstream actual("/output/events.bin",std::ios::binary);
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;std::string name="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(name.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();if(!q)return 5;
  for(const auto &p:cases) {
   const auto &n=expected[p.id];initialize(s,p);s.globals[2]=n.tsc;unsigned key=0,calls=0,pending=0,status=0,runErrors=0,pendingResult=0,pendingTsc=0,pendingAttempt=0,traceErrors=0;U64 checked=0;
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return test.retval;};
   while(!status && calls<8192) {
    status=enter();U64 end=s.control[8];if(end>n.reads || end>TRACE_EVENTS){traceErrors++;break;}for(;checked<end;checked++)for(unsigned j=0;j<3;j++)traceErrors+=s.trace[checked][j]!=n.events[checked*3+j];
    if(!status){pending++;pendingResult+=s.frame[5]!=0xdeadbeef;pendingTsc+=s.control[7]!=1 || s.globals[2]!=n.tsc;pendingAttempt+=s.control[5]!=2*s.control[6] || s.control[6]!=s.control[10] || s.control[6]>p.retries;}
   }
   U64 result=s.frame[5],reads=s.control[8],attempts=s.control[6],tscReads=s.control[7],generations=s.control[10],faults=s.control[9];traceErrors+=reads!=n.reads;unsigned area=memcmp(s.area,n.area,sizeof(s.area))!=0,global=s.globals[0]!=(unsigned)p.key || s.globals[1]!=p.jiffies || s.globals[2]!=n.tsc,control=memcmp(s.control,n.control,sizeof(s.control))!=0,resultErrors=status!=1 || result!=n.result;
   U64 h[4]={p.id,result,reads,n.tsc};actual.write((char *)h,sizeof(h));if(reads<=TRACE_EVENTS)actual.write((char *)s.trace,reads*3*8);*snapshot=s;unsigned done=enter()!=1 || memcmp(&s,snapshot.get(),sizeof(s));s.frame[4]=99;*snapshot=s;unsigned invalid=enter()!=2 || memcmp(&s,snapshot.get(),sizeof(s));
   errors+=pendingResult+pendingTsc+pendingAttempt+traceErrors+area+global+control+resultErrors+faults+done+invalid+runErrors;
   printf("%u,%u,%d,%u,%u,%u,%llu,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%u,%u,%u\n",q,p.id,p.key,p.sequence,p.mult,p.shift,p.offset,p.retries,p.delta,p.jiffies,n.tsc,result,n.result,attempts,reads,tscReads,generations,calls,pending,pendingResult,pendingTsc,pendingAttempt,traceErrors,area,global,control,resultErrors,faults,done,invalid,runErrors);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
