// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sys/io.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <memory>
#include <cstdarg>
#include "cases.h"
extern "C" {extern unsigned pmtmr_ioport;unsigned pm_native();unsigned pm_observed();unsigned pm_replay();}
unsigned pmtmr_ioport;
static Store *observed;
extern "C" void native_event(U64 kind,U64 site,U64 port,U64 value) {
 append_event(observed,kind,site,port,value);
 if(kind==1){U64 n=observed->control[1]++;if(n<SAMPLES)observed->samples[n]=value;else observed->control[3]++;}
}
extern "C" U64 native_global(U64 site){return replay_global(observed,site);}
extern "C" U64 native_port(U64 port,U64 site){return replay_port(observed,port,site);}
struct Oracle {U64 id,hardware,port,result,baseline,count,reads,retries;std::vector<unsigned> samples;std::vector<U64> events;};
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
static unsigned inputErrors(const Store &a,const Store &b){return a.port_word!=b.port_word || memcmp(a.samples,b.samples,sizeof(a.samples));}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;unsigned errors=0;libbpf_set_print(diagnostic);auto storage=std::make_unique<Store>();auto snapshot=std::make_unique<Store>();Store &s=*storage;observed=&s;
 if(native) {
  unsigned config[2]={};std::ifstream pci("/sys/bus/pci/devices/0000:00:01.3/config",std::ios::binary);if(!pci.read((char *)&config[0],4))return 7;pci.seekg(0x40);if(!pci.read((char *)&config[1],4))return 7;
  unsigned base=config[1]&0xffc0u;if(!base || config[0]!=0x71138086u || iopl(3)){perror("PM port preparation");return 7;}pmtmr_ioport=base+8;
  std::ofstream("/output/hardware.csv")<<"pci_vendor_device,pm_base,pm_port,native_calls,observed_calls\n"<<config[0]<<','<<base<<','<<pmtmr_ioport<<",128,128\n";
  std::ofstream oracle("/output/oracle.bin",std::ios::binary);puts("id,kind,port_word,baseline,result,replayed,expected,samples,reads,retries,input_errors,errors");
  auto save=[&](unsigned id,bool hardware,unsigned baseline,unsigned result,const std::vector<unsigned> &samples) {
   auto model=expected(samples);U64 count=s.control[1],reads=s.control[2];*snapshot=s;
   initialize(s,s.port_word,samples);unsigned replayed=pm_replay();unsigned input=inputErrors(s,*snapshot);
   bool bad=result!=model.first || replayed!=result || count!=model.second || s.control[1]!=count || reads!=count*2 || s.control[2]!=reads || s.control[3] || snapshot->control[3] || reads>TRACE_EVENTS || memcmp(s.trace,snapshot->trace,reads*4*sizeof(U64)) || input || (hardware && (baseline&~MASK));errors+=bad;
   U64 h[8]={id,hardware,s.port_word,result,baseline,count,reads,count/3-1};oracle.write((char *)h,sizeof(h));for(auto value:samples){U64 v=value;oracle.write((char *)&v,8);}oracle.write((char *)s.trace,reads*4*sizeof(U64));
   printf("%u,%s,%llu,%u,%u,%u,%u,%llu,%llu,%llu,%u,%u\n",id,hardware?"hardware":"scripted",s.port_word,baseline,result,replayed,model.first,count,reads,count/3-1,input,bad);
  };
  for(unsigned id=0;id<128;id++) {
   s={};s.port_word=pmtmr_ioport;unsigned baseline=pm_native(),result=pm_observed();std::vector<unsigned> samples(s.samples,s.samples+s.control[1]);save(id,true,baseline,result,samples);
  }
  for(const auto &p:plans(128)) {initialize(s,p.port,p.samples);unsigned result=pm_replay();save(p.id,false,0,result,p.samples);}
  return errors?3:0;
 }
 std::ifstream oracle("/oracle.bin",std::ios::binary);std::vector<Oracle> cases;U64 h[8];
 while(oracle.read((char *)h,sizeof(h))) {
  if(h[0]!=cases.size() || h[5]>SAMPLES || h[6]>TRACE_EVENTS || h[6]!=2*h[5])return 3;Oracle o={h[0],h[1],h[2],h[3],h[4],h[5],h[6],h[7],{},std::vector<U64>(h[6]*4)};
  for(U64 i=0;i<h[5];i++){U64 v;if(!oracle.read((char *)&v,8) || v>0xffffffffULL)return 3;o.samples.push_back(v);}if(!oracle.read((char *)o.events.data(),o.events.size()*8))return 3;cases.push_back(std::move(o));
 }if(!oracle.eof() || oracle.gcount() || cases.size()!=128+plans(128).size())return 3;
 puts("quantum,id,kind,port_word,result,oracle,samples,reads,retries,calls,pending,pending_result_errors,pending_group_errors,trace_errors,input_errors,result_errors,provider_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";std::ofstream actual("/output/events.bin",std::ios::binary);
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;std::string path="/"+std::to_string(q)+".o";
  auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();if(!q)return 5;
  for(const auto &n:cases) {
   initialize(s,n.port,n.samples);*snapshot=s;unsigned key=0,calls=0,pending=0,status=0,runErrors=0,pendingErrors=0,groupErrors=0,traceErrors=0;U64 checked=0;
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return test.retval;};
   while(!status && calls<8192) {
    status=enter();U64 end=s.control[2];if(end>n.reads || end>TRACE_EVENTS){traceErrors++;break;}
    for(;checked<end;checked++)for(unsigned j=0;j<4;j++)traceErrors+=s.trace[checked][j]!=n.events[checked*4+j];
    if(!status){pending++;pendingErrors+=s.frame[5]!=0xdeadbeef;U64 consumed=s.control[1];groupErrors+=consumed<3 || consumed%3 || end!=2*consumed;if(consumed>=3 && consumed<=n.samples.size())groupErrors+=!retry(n.samples[consumed-3],n.samples[consumed-2],n.samples[consumed-1]);}
   }
   U64 result=s.frame[5],reads=s.control[2],count=s.control[1],faults=s.control[3];traceErrors+=reads!=n.reads;unsigned input=inputErrors(s,*snapshot),resultErrors=status!=1 || result!=n.result || count!=n.count;
   U64 header[4]={n.id,result,count,reads};actual.write((char *)header,sizeof(header));if(reads<=TRACE_EVENTS)actual.write((char *)s.trace,reads*4*8);
   *snapshot=s;unsigned doneErrors=enter()!=1 || memcmp(&s,snapshot.get(),sizeof(s));s.frame[4]=99;*snapshot=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,snapshot.get(),sizeof(s));
   errors+=pendingErrors+groupErrors+traceErrors+input+resultErrors+faults+doneErrors+invalidErrors+runErrors;
   printf("%u,%llu,%s,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%llu,%u,%u,%u\n",q,n.id,n.hardware?"hardware":"scripted",n.port,result,n.result,count,reads,count/3-1,calls,pending,pendingErrors,groupErrors,traceErrors,input,resultErrors,faults,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
