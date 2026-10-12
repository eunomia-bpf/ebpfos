// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <cstdarg>
#include <fstream>
#include "cases.h"
extern "C" int strncasecmp_native(const char *,const char *,uint64_t);
extern "C" int strncasecmp_traced(const char *,const char *,uint64_t);
static std::vector<uint32_t> observed;
extern "C" unsigned char trace_read_byte(uint64_t address,uint64_t kind,uint64_t index) {
 unsigned char value=*reinterpret_cast<const unsigned char*>(address);observed.push_back(event(unsigned(kind),index,value));return value;
}
static bool sameModel(const std::vector<uint32_t> &actual,const std::vector<uint32_t> &expected) {
 if(actual.size()!=expected.size())return false;
 for(unsigned i=0;i<actual.size();i++) {
  uint32_t token=actual[i];if((token&3)>=2)token=(token&~1020u)|(((token>>2)&1)<<2);
  if(token!=expected[i])return false;
 }return true;
}
static void writeEvents(std::ofstream &f,unsigned id,const std::vector<uint32_t> &events) {
 uint32_t header[2]={id,unsigned(events.size())};f.write(reinterpret_cast<const char*>(header),sizeof(header));f.write(reinterpret_cast<const char*>(events.data()),events.size()*4);
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 unsigned errors=0;libbpf_set_print(diagnostic);auto inputs=cases();
 if(native) {
  puts("id,limit,a_bytes,b_bytes,result,traced_result,reference,read_count,errors");std::ofstream traces("/output/events.bin",std::ios::binary);
  for(const auto &c:inputs){auto ref=reference(c);observed.clear();auto a=c.a,b=c.b;int rv=strncasecmp_native(c.a.c_str(),c.b.c_str(),c.limit),traced=strncasecmp_traced(c.a.c_str(),c.b.c_str(),c.limit);
   bool bad=rv!=ref.result || traced!=rv || !sameModel(observed,ref.events) || a!=c.a || b!=c.b;errors+=bad;writeEvents(traces,c.id,observed);
   printf("%u,%llu,%zu,%zu,%d,%d,%d,%zu,%u\n",c.id,(unsigned long long)c.limit,c.a.size(),c.b.size(),rv,traced,ref.result,observed.size(),bad);
  }return errors?3:0;
 }
 FILE *oracle=fopen("/oracle.csv","r");if(!oracle)return 3;char line[512];if(!fgets(line,sizeof(line),oracle))return 3;
 std::ifstream traces("/oracle.bin",std::ios::binary);std::vector<Expected> expected;
 for(const auto &c:inputs){unsigned id,bad;unsigned long a,b,count;unsigned long long limit;int rv,traced,ref;
  if(!fgets(line,sizeof(line),oracle) || sscanf(line,"%u,%llu,%lu,%lu,%d,%d,%d,%lu,%u",&id,&limit,&a,&b,&rv,&traced,&ref,&count,&bad)!=9 || id!=c.id || limit!=c.limit || a!=c.a.size() || b!=c.b.size() || bad || rv!=traced || rv!=ref)return 3;
  uint32_t header[2];traces.read(reinterpret_cast<char*>(header),sizeof(header));if(header[0]!=id || header[1]!=count || count>32768)return 3;
  Expected e={rv,std::vector<uint32_t>(count)};traces.read(reinterpret_cast<char*>(e.events.data()),count*4);auto model=reference(c);if(!traces || rv!=model.result || !sameModel(e.events,model.events))return 3;expected.push_back(std::move(e));
 }if(fgets(line,sizeof(line),oracle) || traces.peek()!=std::char_traits<char>::eof())return 3;fclose(oracle);
 puts("quantum,id,limit,a_bytes,b_bytes,result,oracle,calls,pending,read_count,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admissions("/output/admission.csv");admissions<<"quantum,rc,errno,instructions,jit_bytes,map_bytes,record_slots\n";
 std::ofstream actualTraces("/output/events.bin",std::ios::binary);
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string name="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(name.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;
  std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admissions<<q<<','<<rc<<','<<saved<<",0,0,0,0\n";admissions.flush();if(q!=0)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;unsigned bytes=0;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss")){mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);}
  if(mapfd<0 || bytes<16960 || bytes%8)return 4;unsigned slots=bytes/8-2114;
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admissions<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<bytes<<','<<slots<<'\n';admissions.flush();if(!q)return 5;
  for(const auto &c:inputs) {
   if(c.a.size()>=8192 || c.b.size()>=8192)return 7;std::vector<uint64_t> image(bytes/8);image[3]=c.limit;memcpy(image.data()+slots,c.a.c_str(),c.a.size()+1);memcpy(image.data()+slots+1024,c.b.c_str(),c.b.size()+1);
   unsigned key=0,calls=0,pending=0,status=0,runErrors=0,doneErrors=0,invalidErrors=0;observed.clear();
   auto resetTrace=[&](){image[slots+2049]=0;std::fill(image.begin()+slots+2050,image.end(),0);};
   auto run=[&](){if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY)){runErrors++;return 3u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,image.data())){runErrors++;return 3u;}calls++;return test.retval;};
   while(!status && calls<20000){resetTrace();status=run();if(!status)pending++;if(image[slots+2049]>64){runErrors++;break;}for(unsigned i=0;i<image[slots+2049];i++)observed.push_back(uint32_t(image[slots+2050+i]));}
   int result=static_cast<int32_t>(image[5]);uint64_t readErrors=image[slots+2048];unsigned traceErrors=observed!=expected[c.id].events,inputErrors=memcmp(image.data()+slots,c.a.c_str(),c.a.size()+1)!=0 || memcmp(image.data()+slots+1024,c.b.c_str(),c.b.size()+1)!=0,resultErrors=status!=1 || result!=expected[c.id].result;
   writeEvents(actualTraces,c.id,observed);resetTrace();auto completed=image;doneErrors+=run()!=1 || image!=completed;
   image[4]=99;auto invalid=image;unsigned again=run();invalid[1]=image[1];invalid[2]=image[2];invalidErrors+=again!=2 || image!=invalid;
   errors+=traceErrors+inputErrors+resultErrors+readErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%llu,%zu,%zu,%d,%d,%u,%u,%zu,%u,%u,%u,%llu,%u,%u,%u\n",q,c.id,(unsigned long long)c.limit,c.a.size(),c.b.size(),result,expected[c.id].result,calls,pending,observed.size(),traceErrors,inputErrors,resultErrors,(unsigned long long)readErrors,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<expected.size()*2<<','<<errors<<'\n';return errors?6:0;
}
