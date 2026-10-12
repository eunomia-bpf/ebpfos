// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <cstdarg>
#include "cases.h"
extern "C" {alignas(64) U64 clock_input[INPUT_WORDS];void clock_native(Stamp *);void clock_traced(Stamp *);}
static Store *observed;
extern "C" void native_event(U64 offset,U64 flags,U64 value) {
 U64 n=observed->control[13]++;if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=flags;observed->trace[n][2]=value;}else observed->control[12]++;
}
extern "C" U64 native_read(U64 offset,U64 width) {
 if(offset+width>sizeof(observed->input) || (width!=4 && width!=8)){observed->control[12]++;return 0;}
 writer_before(observed,offset,width);U64 value=0;memcpy(&value,(char *)observed->input+offset,width);native_event(offset,width<<1,value);writer_after(observed,offset,width);return value;
}
static constexpr Stamp sentinel={0xa55aa55aa55aa55aULL,0x1122334455667788ULL};
struct Oracle {Stamp out,fresh;U64 attempts,reads,input[INPUT_WORDS],control[16];std::vector<U64> events;};
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;libbpf_set_print(diagnostic);auto cases=plans();unsigned errors=0;
 if(native) {
  puts("id,odd_reads,retries,floor_advance,sec,nsec,held_original_sec,held_original_nsec,fresh_sec,fresh_nsec,fresh_diff,attempts,reads,floor_reads,errors");std::ofstream oracle("/output/oracle.txt");Store s;
  for(const auto &p:cases) {
   initialize(s,p);observed=&s;Stamp result=sentinel;clock_traced(&result);Stamp ref=expected(s,p),freshRef=expected(s,p,true);
   memcpy(clock_input,s.input,sizeof(clock_input));clock_input[0]=p.floor;Stamp original=sentinel;clock_native(&original);
   memcpy(clock_input,s.input,sizeof(clock_input));Stamp fresh=sentinel;clock_native(&fresh);
   bool bad=!equal(result,ref) || !equal(original,result) || !equal(fresh,freshRef) || s.control[7]!=p.retries+1 || s.control[11]!=1 || s.control[12] || s.control[13]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<result.sec<<' '<<result.nsec<<' '<<fresh.sec<<' '<<fresh.nsec<<' '<<s.control[7]<<' '<<s.control[13];for(auto v:s.input)oracle<<' '<<v;for(auto v:s.control)oracle<<' '<<v;for(U64 i=0;i<s.control[13]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   printf("%u,%u,%u,%llu,%lld,%lld,%lld,%lld,%lld,%lld,%u,%llu,%llu,%llu,%u\n",p.id,p.odd,p.retries,p.advance,(long long)result.sec,(long long)result.nsec,(long long)original.sec,(long long)original.nsec,(long long)fresh.sec,(long long)fresh.nsec,!equal(fresh,result),s.control[7],s.control[13],s.control[11],bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expectedCases;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.out.sec>>o.out.nsec>>o.fresh.sec>>o.fresh.nsec>>o.attempts>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;
  for(auto &v:o.input)if(!(oracle>>v))return 3;for(auto &v:o.control)if(!(oracle>>v))return 3;o.events.resize(o.reads*3);for(auto &v:o.events)if(!(oracle>>v))return 3;expectedCases.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 std::ifstream records("/slots.txt");unsigned slotsByQuantum[17]={};unsigned quantum,slots;while(records>>quantum>>slots){if(quantum>16 || slots<2 || slots>128)return 3;slotsByQuantum[quantum]=slots;}
 puts("quantum,id,odd_reads,retries,floor_advance,sec,nsec,attempts,reads,floor_reads,calls,pending,pending_with_output,trace_errors,input_errors,output_errors,control_errors,read_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admissions("/output/admission.csv");admissions<<"quantum,rc,errno,instructions,jit_bytes,map_bytes,record_slots\n";Store s;
 for(unsigned q:{0u,1u,16u}) {
  unsigned count=slotsByQuantum[q];if(count<8)return 3;std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string name="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(name.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admissions<<q<<','<<rc<<','<<saved<<",0,0,0,"<<count<<'\n';admissions.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admissions<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<','<<count<<'\n';admissions.flush();if(!q)return 5;
  for(const auto &p:cases) {
   initialize(s,p);s.frame[count-2]=sentinel.sec;s.frame[count-1]=sentinel.nsec;unsigned key=0,calls=0,pending=0,dirty=0,status=0,runErrors=0,traceErrors=0,outputErrors=0;auto &n=expectedCases[p.id];U64 checked=0;Stamp prefix=sentinel;
   auto run=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return test.retval;};
   while(!status && calls<20000) {
    status=run();U64 end=s.control[13];if(end>n.reads || end>TRACE_EVENTS){traceErrors++;break;}
    traceErrors+=!std::equal(n.events.begin(),n.events.begin()+end*3,(U64 *)s.trace);
    for(;checked<end;checked++){U64 tag=n.events[checked*3],flags=n.events[checked*3+1],v=n.events[checked*3+2];if(flags&256){if(tag==65536)prefix.sec=v;else if(tag==65544)prefix.nsec=v;else outputErrors++;}}
    Stamp current={s.frame[count-2],s.frame[count-1]};outputErrors+=!equal(current,prefix);if(!status){pending++;dirty+=!equal(current,sentinel);}
   }
   Stamp result={s.frame[count-2],s.frame[count-1]};U64 reads=s.control[13],attempts=s.control[7],floorReads=s.control[11],faults=s.control[12];outputErrors+=status!=1 || !equal(result,n.out);traceErrors+=reads!=n.reads;
   unsigned inputErrors=!std::equal(n.input,n.input+INPUT_WORDS,s.input),controlErrors=!std::equal(n.control,n.control+16,s.control);Store completed=s;unsigned doneErrors=run()!=1 || memcmp(&s,&completed,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=run()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=traceErrors+inputErrors+outputErrors+controlErrors+faults+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%u,%llu,%lld,%lld,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%llu,%u,%u,%u\n",q,p.id,p.odd,p.retries,p.advance,(long long)result.sec,(long long)result.nsec,attempts,reads,floorReads,calls,pending,dirty,traceErrors,inputErrors,outputErrors,controlErrors,faults,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
