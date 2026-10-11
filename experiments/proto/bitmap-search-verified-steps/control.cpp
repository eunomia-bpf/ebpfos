// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <sstream>
#include <cstdarg>
#include "cases.h"
extern "C" uint64_t find_next_native(const uint64_t *,uint64_t,uint64_t);
extern "C" uint64_t find_next_traced(const uint64_t *,uint64_t,uint64_t);
static const uint64_t *nativeBase=nullptr;static std::vector<uint64_t> nativeReads;
extern "C" uint64_t trace_read_word(uint64_t address){auto *p=reinterpret_cast<const uint64_t *>(address);nativeReads.push_back((address-reinterpret_cast<uint64_t>(nativeBase))/8);return *p;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
static std::vector<std::string> fields(const std::string &line){std::vector<std::string> out;std::istringstream s(line);std::string field;while(std::getline(s,field,','))out.push_back(field);return out;}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;unsigned errors=0;libbpf_set_print(diagnostic);
 if(native) {
  puts("id,bits,start,words,result,traced_result,reference,read_count,read_indices,errors");
  for(const auto &c:cases()) {auto expected=reference(c);nativeBase=c.words.data();nativeReads.clear();
   uint64_t rv=find_next_native(c.words.data(),c.bits,c.start),traced=find_next_traced(c.words.data(),c.bits,c.start);
   bool bad=rv!=expected.result || traced!=rv || nativeReads!=expected.reads;errors+=bad;
   printf("%u,%llu,%llu,%zu,%llu,%llu,%llu,%zu,%s,%u\n",c.id,(unsigned long long)c.bits,(unsigned long long)c.start,c.words.size(),(unsigned long long)rv,(unsigned long long)traced,(unsigned long long)expected.result,nativeReads.size(),encodeReads(nativeReads).c_str(),bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.csv");std::string line;if(!std::getline(oracle,line))return 3;std::vector<Expected> expected;
 for(const auto &c:cases()){if(!std::getline(oracle,line))return 3;auto f=fields(line);auto ref=reference(c);
  if(f.size()!=10 || std::stoul(f[0])!=c.id || std::stoull(f[1])!=c.bits || std::stoull(f[2])!=c.start || std::stoull(f[3])!=c.words.size() || std::stoull(f[4])!=ref.result || std::stoull(f[5])!=ref.result || std::stoull(f[6])!=ref.result || std::stoull(f[7])!=ref.reads.size() || f[8]!=encodeReads(ref.reads) || f[9]!="0")return 3;expected.push_back(ref);
 }if(std::getline(oracle,line))return 3;
 puts("quantum,id,bits,start,words,result,oracle,calls,pending,read_count,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admissions("/output/admission.csv");admissions<<"quantum,rc,errno,instructions,jit_bytes,map_bytes,record_slots\n";
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string name="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(name.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;
  std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admissions<<q<<','<<rc<<','<<saved<<",0,0,0,0\n";admissions.flush();if(q!=0)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;unsigned bytes=0;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss")){mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);}
  if(mapfd<0 || bytes<16448 || bytes%8)return 4;unsigned slots=bytes/8-2050;
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admissions<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<bytes<<','<<slots<<'\n';admissions.flush();if(!q)return 5;
  for(const auto &c:cases()) {
   if(c.words.size()>1024)return 7;std::vector<uint64_t> image(bytes/8);image[2]=c.bits;image[3]=c.start;std::copy(c.words.begin(),c.words.end(),image.begin()+slots);
   unsigned key=0,calls=0,pending=0,status=0,runErrors=0,doneErrors=0,invalidErrors=0;
   auto run=[&](){if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY)){runErrors++;return 3u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,image.data())){runErrors++;return 3u;}calls++;return test.retval;};
   while(!status && calls<4096){status=run();if(!status)pending++;}
   uint64_t result=image[5],readErrors=image[slots+1024],readCount=image[slots+1025];
   unsigned inputErrors=!std::equal(c.words.begin(),c.words.end(),image.begin()+slots),traceErrors=readCount!=expected[c.id].reads.size(),resultErrors=status!=1 || result!=expected[c.id].result;
   if(readCount<=1024 && readCount==expected[c.id].reads.size())traceErrors+=!std::equal(expected[c.id].reads.begin(),expected[c.id].reads.end(),image.begin()+slots+1026);else traceErrors++;
   auto completed=image;doneErrors+=run()!=1 || image!=completed;
   image[4]=99;auto invalid=image;unsigned again=run();invalid[0]=image[0];invalidErrors+=again!=2 || image!=invalid;
   errors+=inputErrors+traceErrors+resultErrors+readErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%llu,%llu,%zu,%llu,%llu,%u,%u,%llu,%u,%u,%u,%llu,%u,%u,%u\n",q,c.id,(unsigned long long)c.bits,(unsigned long long)c.start,c.words.size(),(unsigned long long)result,(unsigned long long)expected[c.id].result,calls,pending,(unsigned long long)readCount,traceErrors,inputErrors,resultErrors,(unsigned long long)readErrors,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<expected.size()*2<<','<<errors<<'\n';return errors?6:0;
}
