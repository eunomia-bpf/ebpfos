// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <cstdarg>
#include <array>
#include "cases.h"
extern "C" {alignas(64) U64 expiry_input[INPUT_WORDS];bool expiry_native(U32,long long,U64 *);bool expiry_traced(U32,long long,U64 *);}
static Store *observed;
extern "C" void native_event(U64 offset,U64 flags,U64 value) {
 U64 n=observed->control[13]++;if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=flags;observed->trace[n][2]=value;}else observed->control[12]++;
}
extern "C" U64 native_read(U64 offset,U64 width) {
 if(offset>sizeof(observed->input)-8 || (width!=4 && width!=8)){observed->control[12]++;return 0;}
 writer_before(observed,offset,width);U64 value=0;memcpy(&value,(char *)observed->input+offset,width);native_event(offset,width<<1,value);return value;
}
struct Oracle {U64 valid,out,reads,input[INPUT_WORDS],control[16];std::vector<U64> events;};
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 libbpf_set_print(diagnostic);auto cases=plans();unsigned errors=0;
 if(native) {
  puts("id,odd_reads,retries,mode,mult,shift,maxns,expiry,valid,output,initial_valid,initial_output,final_valid,final_output,attempts,validations,events,errors");std::ofstream oracle("/output/oracle.txt");Store s;
  for(const auto &p:cases) {
   initialize(s,p);Store initial=s;Answer initialRef=model(s,p);memcpy(expiry_input,s.input,sizeof(expiry_input));U64 initialOut=SENTINEL;
   bool initialValid=expiry_native(7,(long long)s.frame[2],&initialOut);bool bad=initialValid!=initialRef.valid || initialOut!=initialRef.cycles || memcmp(expiry_input,s.input,sizeof(expiry_input));
   observed=&s;U64 out=SENTINEL;bool valid=expiry_traced(7,(long long)s.frame[2],&out);Answer ref=model(s,p);
   memcpy(expiry_input,s.input,sizeof(expiry_input));U64 finalOut=SENTINEL;bool finalValid=expiry_native(7,(long long)s.frame[2],&finalOut);
   unsigned attempts=p.mode==1?0:p.retries+1,validations=p.mode==1?0:p.retries+(p.mode==0);
   bad=bad || valid!=ref.valid || out!=ref.cycles || finalValid!=valid || finalOut!=out || memcmp(expiry_input,s.input,sizeof(expiry_input)) || s.control[7]!=attempts || s.control[10]!=validations || s.control[12] || s.control[13]>TRACE_EVENTS;errors+=bad;
   oracle<<p.id<<' '<<valid<<' '<<out<<' '<<s.control[13];for(auto v:s.input)oracle<<' '<<v;for(auto v:s.control)oracle<<' '<<v;for(U64 i=0;i<s.control[13]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   printf("%u,%u,%u,%u,%u,%u,%llu,%llu,%u,%llu,%u,%llu,%u,%llu,%llu,%llu,%llu,%u\n",p.id,p.odd,p.retries,p.mode,p.mult,p.shift,p.maximum,initial.frame[2],valid,out,initialValid,initialOut,finalValid,finalOut,s.control[7],s.control[10],s.control[13],bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;
 for(const auto &p:cases) {
  unsigned id;Oracle o={};if(!(oracle>>id>>o.valid>>o.out>>o.reads) || id!=p.id || o.reads>TRACE_EVENTS)return 3;
  for(auto &v:o.input)if(!(oracle>>v))return 3;for(auto &v:o.control)if(!(oracle>>v))return 3;
  o.events.resize(o.reads*3);for(auto &v:o.events)if(!(oracle>>v))return 3;expected.push_back(std::move(o));
 }U64 extra;if(oracle>>extra)return 3;
 std::ifstream records("/slots.txt");unsigned slotsByQuantum[17]={};unsigned quantum,slots;
 while(records>>quantum>>slots){if(quantum>16 || slots<7 || slots>128)return 3;slotsByQuantum[quantum]=slots;}
 puts("quantum,id,mode,valid,output,events,calls,pending,phase1,phase2,pending_writes,trace_errors,input_errors,result_errors,control_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");
 std::ofstream admissions("/output/admission.csv");admissions<<"quantum,rc,errno,instructions,jit_bytes,map_bytes,record_slots\n";Store s;
 for(unsigned q:{0u,1u,16u}) {
  unsigned count=slotsByQuantum[q];if(count<7)return 3;std::vector<char> log(1<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;
  std::string name="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(name.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admissions<<q<<','<<rc<<','<<saved<<",0,0,0,"<<count<<'\n';admissions.flush();bpf_object__close(o);if(q)return 4;continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admissions<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<','<<count<<'\n';admissions.flush();
  for(const auto &p:cases) {
   initialize(s,p);s.frame[count-1]=SENTINEL;unsigned key=0,calls=0,pending=0,dirty=0,status=0,runErrors=0,traceErrors=0,pendingResultErrors=0;auto &n=expected[p.id];std::array<unsigned,2> phases={};
   auto run=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return test.retval;};
   while(!status && calls<20000) {
    status=run();U64 end=s.control[13];if(end>n.reads || end>TRACE_EVENTS){traceErrors++;break;}
    traceErrors+=!std::equal(n.events.begin(),n.events.begin()+end*3,(U64 *)s.trace);
    unsigned writes=0;for(U64 i=0;i<end;i++)writes+=(s.trace[i][1]&256)!=0;
    if(!status){pending++;dirty+=writes || s.frame[count-1]!=SENTINEL;pendingResultErrors+=s.frame[5]!=SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)traceErrors++;else phases[s.frame[4]-1]++;}
   }
   U64 result=s.frame[5],out=s.frame[count-1],events=s.control[13],faults=s.control[12];unsigned resultErrors=status!=1 || result!=n.valid || out!=n.out;
   traceErrors+=events!=n.reads;
   unsigned inputErrors=!std::equal(n.input,n.input+INPUT_WORDS,s.input),controlErrors=!std::equal(n.control,n.control+16,s.control);
   if(q==1)traceErrors+=phases[0]!=p.retries*(p.mode!=1) || phases[1]!=(p.mode!=1)*(p.retries+1)*(p.odd?p.odd-1:0);
   Store complete=s;unsigned doneErrors=run()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=run()!=2 || memcmp(&s,&invalid,sizeof(s));
   errors+=dirty+traceErrors+inputErrors+resultErrors+controlErrors+faults+doneErrors+invalidErrors+runErrors+pendingResultErrors;
   printf("%u,%u,%u,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%u,%u,%u,%u\n",q,p.id,p.mode,result,out,events,calls,pending,phases[0],phases[1],dirty,traceErrors,inputErrors,resultErrors,controlErrors,faults,doneErrors,invalidErrors,runErrors,pendingResultErrors);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
