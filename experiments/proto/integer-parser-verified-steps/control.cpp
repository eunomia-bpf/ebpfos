// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/bpf.h>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <fstream>
#include <cstdarg>
#include "cases.h"
extern "C" unsigned parser_native(const char *,unsigned,uint64_t *,uint64_t);
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;
 unsigned errors=0;libbpf_set_print(diagnostic);
 if(native) {
  puts("id,base,max_chars,input_bytes,returned,value,reference_returned,reference_value,errors");
  for(const auto &c:cases()) {uint64_t value=0xa5a5a5a5a5a5a5a5ULL;unsigned rv=parser_native(c.input.c_str(),c.base,&value,c.limit);auto expected=reference(c);bool bad=rv!=expected.first || value!=expected.second;errors+=bad;printf("%u,%u,%llu,%zu,%u,%llu,%u,%llu,%u\n",c.id,c.base,(unsigned long long)c.limit,c.input.size(),rv,(unsigned long long)value,expected.first,(unsigned long long)expected.second,bad);}
  return errors?3:0;
 }
 FILE *oracle=fopen("/oracle.csv","r");if(!oracle)return 3;char line[512];if(!fgets(line,sizeof(line),oracle))return 3;
 std::vector<std::pair<unsigned,uint64_t>> expected;
 for(const auto &c:cases()) {unsigned id,base,rv,referenceRv,bad;unsigned long long limit,length,value,referenceValue;
  if(!fgets(line,sizeof(line),oracle) || sscanf(line,"%u,%u,%llu,%llu,%u,%llu,%u,%llu,%u",&id,&base,&limit,&length,&rv,&value,&referenceRv,&referenceValue,&bad)!=9 || id!=c.id || base!=c.base || limit!=c.limit || length!=c.input.size() || bad || rv!=referenceRv || value!=referenceValue)return 3;
  expected.push_back({rv,value});
 }
 if(fgets(line,sizeof(line),oracle))return 3;fclose(oracle);
 puts("quantum,id,base,max_chars,input_bytes,returned,value,oracle_returned,oracle_value,calls,pending,done_errors,invalid_errors,read_errors,input_errors,result_errors,test_run_errors");
 std::ofstream admissions("/output/admission.csv"),layouts("/output/layouts.csv");admissions<<"quantum,rc,errno,instructions,jit_bytes,map_bytes,record_slots\n";layouts<<"quantum,record_bytes,members\n";
 for(unsigned q:{0u,1u,4u,16u}) {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string name="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(name.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;
  std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admissions<<q<<','<<rc<<','<<saved<<",0,0,0,0\n";admissions.flush();if(q!=0)return 4;continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;unsigned bytes=0;bpf_map *map;
  bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss")){mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);}
  if(mapfd<0 || bytes<4152 || bytes%8)return 4;unsigned slots=(bytes-4096-8)/8;
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admissions<<q<<",0,"<<saved<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<bytes<<','<<slots<<'\n';admissions.flush();
  auto *btf=bpf_object__btf(o);int id=btf__find_by_name_kind(btf,"parser_state",BTF_KIND_STRUCT);if(id<=0)return 4;auto *ty=btf__type_by_id(btf,id);if(ty->size!=slots*8 || btf_vlen(ty)!=slots)return 4;layouts<<q<<','<<ty->size<<','<<btf_vlen(ty)<<'\n';layouts.flush();
  if(!q){fprintf(stderr,"Original admitted unexpectedly; retained admission evidence\n");return 5;}
  for(const auto &c:cases()) {
   std::vector<uint64_t> image(bytes/8);image[0]=0xa5a5a5a5a5a5a5a5ULL;image[2]=c.base;image[3]=c.limit;memcpy(reinterpret_cast<char *>(image.data()+slots),c.input.c_str(),c.input.size()+1);
   unsigned key=0,calls=0,pending=0,runErrors=0,doneErrors=0,invalidErrors=0,inputErrors=0;unsigned status=0;
   auto run=[&](){if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY)){runErrors++;return 3u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,image.data())){runErrors++;return 3u;}calls++;return test.retval;};
   while(!status && calls<8192){status=run();if(!status)pending++;}
   unsigned returned=image[5];uint64_t value=image[0],readErrors=image.back();inputErrors+=memcmp(reinterpret_cast<char *>(image.data()+slots),c.input.c_str(),c.input.size()+1)!=0;
   bool resultError=status!=1 || returned!=expected[c.id].first || value!=expected[c.id].second;
   auto completed=image;unsigned again=run();doneErrors+=again!=1 || image!=completed;
   image[4]=99;auto invalid=image;again=run();invalid[1]=image[1];invalidErrors+=again!=2 || image!=invalid;
   errors+=resultError+readErrors+inputErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%llu,%zu,%u,%llu,%u,%llu,%u,%u,%u,%u,%llu,%u,%u,%u\n",q,c.id,c.base,(unsigned long long)c.limit,c.input.size(),returned,(unsigned long long)value,expected[c.id].first,(unsigned long long)expected[c.id].second,calls,pending,doneErrors,invalidErrors,(unsigned long long)readErrors,inputErrors,resultError,runErrors);
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<expected.size()*3<<','<<errors<<'\n';return errors?6:0;
}
