// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <cstdarg>
#include <fstream>
#include "cases.h"
extern "C" char *strrchr_native(const char *,int);
extern "C" char *strrchr_traced(const char *,int);
static std::vector<uint32_t> observed;
extern "C" unsigned char trace_read_byte(uint64_t address,uint64_t index) {
 unsigned char value=*reinterpret_cast<const unsigned char*>(address);observed.push_back(event(index,value));return value;
}
static int64_t normalized(char *p,const char *base){return p?int64_t(p-base):-1;}
static void writeEvents(std::ofstream &f,unsigned id,const std::vector<uint32_t> &events) {
 uint32_t header[2]={id,unsigned(events.size())};f.write(reinterpret_cast<const char*>(header),sizeof(header));f.write(reinterpret_cast<const char*>(events.data()),events.size()*4);
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 unsigned errors=0;libbpf_set_print(diagnostic);auto inputs=cases();
 if(native) {
  puts("id,bytes,needle,result,traced_result,reference,read_count,errors");std::ofstream traces("/output/events.bin",std::ios::binary);
  for(const auto &c:inputs){auto ref=reference(c);observed.clear();auto before=c.s;
   int64_t rv=normalized(strrchr_native(c.s.c_str(),c.needle),c.s.c_str()),traced=normalized(strrchr_traced(c.s.c_str(),c.needle),c.s.c_str());
   bool bad=rv!=ref.result || traced!=rv || observed!=ref.events || before!=c.s;errors+=bad;writeEvents(traces,c.id,observed);
   printf("%u,%zu,%d,%lld,%lld,%lld,%zu,%u\n",c.id,c.s.size(),c.needle,(long long)rv,(long long)traced,(long long)ref.result,observed.size(),bad);
  }return errors?3:0;
 }
 FILE *oracle=fopen("/oracle.csv","r");if(!oracle)return 3;char line[512];if(!fgets(line,sizeof(line),oracle))return 3;
 std::ifstream traces("/oracle.bin",std::ios::binary);std::vector<Expected> expected;
 for(const auto &c:inputs){unsigned id,bad;unsigned long bytes,count;int needle;long long rv,traced,ref;
  if(!fgets(line,sizeof(line),oracle) || sscanf(line,"%u,%lu,%d,%lld,%lld,%lld,%lu,%u",&id,&bytes,&needle,&rv,&traced,&ref,&count,&bad)!=8 || id!=c.id || bytes!=c.s.size() || needle!=c.needle || bad || rv!=traced || rv!=ref)return 3;
  uint32_t header[2];traces.read(reinterpret_cast<char*>(header),sizeof(header));if(header[0]!=id || header[1]!=count || count>8192)return 3;
  Expected e={rv,std::vector<uint32_t>(count)};traces.read(reinterpret_cast<char*>(e.events.data()),count*4);auto model=reference(c);if(!traces || rv!=model.result || e.events!=model.events)return 3;expected.push_back(std::move(e));
 }if(fgets(line,sizeof(line),oracle) || traces.peek()!=std::char_traits<char>::eof())return 3;fclose(oracle);
 puts("quantum,id,bytes,needle,result,oracle,calls,pending,read_count,trace_errors,input_errors,result_errors,read_errors,pending_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admissions("/output/admission.csv");admissions<<"quantum,rc,errno,instructions,jit_bytes,map_bytes,record_slots\n";std::ofstream actualTraces("/output/events.bin",std::ios::binary);
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string name="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(name.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admissions<<q<<','<<rc<<','<<saved<<",0,0,0,0\n";admissions.flush();if(q!=0)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;unsigned bytes=0;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss")){mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);}
  if(mapfd<0 || bytes<8768 || bytes%8)return 4;unsigned slots=bytes/8-1090;bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admissions<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<bytes<<','<<slots<<'\n';admissions.flush();if(!q)return 5;
  for(const auto &c:inputs) {
   if(c.s.size()>=8192)return 7;std::vector<uint64_t> image(bytes/8);image[2]=uint32_t(c.needle);image[5]=UINT64_MAX;memcpy(image.data()+slots,c.s.c_str(),c.s.size()+1);
   unsigned key=0,calls=0,pending=0,status=0,runErrors=0,pendingErrors=0,doneErrors=0,invalidErrors=0;observed.clear();
   auto resetTrace=[&](){image[slots+1025]=0;std::fill(image.begin()+slots+1026,image.end(),0);};
   auto run=[&](){if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY)){runErrors++;return 3u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,image.data())){runErrors++;return 3u;}calls++;return test.retval;};
   while(!status && calls<20000){resetTrace();status=run();if(!status){pending++;pendingErrors+=image[5]!=UINT64_MAX;}if(image[slots+1025]>64){runErrors++;break;}for(unsigned i=0;i<image[slots+1025];i++)observed.push_back(uint32_t(image[slots+1026+i]));}
   int64_t result=image[5]?int64_t(image[5]-image[1]):-1;uint64_t readErrors=image[slots+1024];unsigned traceErrors=observed!=expected[c.id].events,inputErrors=memcmp(image.data()+slots,c.s.c_str(),c.s.size()+1)!=0,resultErrors=status!=1 || result!=expected[c.id].result;
   writeEvents(actualTraces,c.id,observed);resetTrace();auto completed=image;doneErrors+=run()!=1 || image!=completed;
   image[4]=99;auto invalid=image;unsigned again=run();invalid[1]=image[1];invalidErrors+=again!=2 || image!=invalid;
   errors+=traceErrors+inputErrors+resultErrors+readErrors+pendingErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%zu,%d,%lld,%lld,%u,%u,%zu,%u,%u,%u,%llu,%u,%u,%u,%u\n",q,c.id,c.s.size(),c.needle,(long long)result,(long long)expected[c.id].result,calls,pending,observed.size(),traceErrors,inputErrors,resultErrors,(unsigned long long)readErrors,pendingErrors,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<expected.size()*2<<','<<errors<<'\n';return errors?6:0;
}
