// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <vector>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <fstream>
static int offset(const btf *types,const char *name) {
  int id=btf__find_by_name_kind(types,name,BTF_KIND_VAR);
  int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC);
  const btf_type *type=section>0?btf__type_by_id(types,section):nullptr;
  if(id<0 || !type)return -1;
  auto *items=btf_var_secinfos(type);
  for(unsigned i=0;i<btf_vlen(type);++i)if(items[i].type==unsigned(id))return items[i].offset;
  return -1;
}
#else
extern "C" volatile uint64_t effects,capture;
extern "C" uint64_t guarded(uint64_t*,uint64_t),parent(uint64_t*,uint64_t),joined(uint64_t*,uint64_t*,uint64_t);
#endif
int main(int argc,char **argv) {
  if(argc!=2)return 2;
#ifndef NATIVE
  std::vector<char> log(2<<20);
  bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
  auto *object=bpf_object__open_file(argv[1],&options);
  int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);
  std::ofstream("/output/verifier.log")<<log.data();
  if(rc){printf("LOAD_FAILED %d\n",rc);return 3;}
  int fd=bpf_program__fd(bpf_object__next_program(object,nullptr)),mapfd=-1;unsigned bytes=0;
  bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);}
  const btf *types=bpf_object__btf(object);
  int input=offset(types,"resume_input"),effect=offset(types,"effects"),captured=offset(types,"capture");
  if(mapfd<0 || input<0 || effect<0 || captured<0 || unsigned(input+1064)>bytes || unsigned(effect+8)>bytes || unsigned(captured+8)>bytes)return 4;
  std::vector<unsigned char> image(bytes);unsigned key=0,pending=0,entries=0;
  auto store=[&](unsigned at,uint64_t value){memcpy(image.data()+at,&value,8);};
  auto load=[&](unsigned at){uint64_t value;memcpy(&value,image.data()+at,8);return value;};
  auto run=[&](){
    if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY))return 3u;
    unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);test.ctx_in=context;test.ctx_size_in=sizeof(context);
    int error=bpf_prog_test_run_opts(fd,&test);if(error){printf("TEST_RUN_FAILED %d\n",error);return 3u;}
    if(bpf_map_lookup_elem(mapfd,&key,image.data()))return 3u;
    ++entries;return test.retval;
  };
#else
  (void)argv;
#endif
  for(unsigned i=0;i<2048;++i) {
    uint64_t n=i%129,mode=(i/3)%5,which=i%3;
    uint64_t words[2]={uint64_t(i)*0x9e3779b97f4a7c15ULL+19,23},result,ee,ec;
#ifdef NATIVE
    uint64_t *p=mode==1 || mode==3?nullptr:words,*q=mode==2 || mode==3?nullptr:words+(mode!=4);
    effects=7;capture=11;result=which==0?guarded(p,n):which==1?parent(p,n):joined(p,q,n);ee=effects;ec=capture;
#else
    std::fill(image.begin(),image.end(),0);store(effect,7);store(captured,11);
    store(input,n);store(input+8,mode);store(input+16,which);store(input+24,words[0]);store(input+32,words[1]);
    unsigned status=0,calls=0;while(!status && ++calls<1024){status=run();pending+=!status;}
    if(status!=1)return 5;
    result=load(input+48);ee=load(effect);ec=load(captured);words[0]=load(input+24);words[1]=load(input+32);
    auto saved=image;if(run()!=1 || image!=saved)return 6;
#endif
    printf("RESULT,%u,%llu,%llu,%llu,%llu,%llu\n",i,(unsigned long long)result,(unsigned long long)words[0],(unsigned long long)words[1],(unsigned long long)ee,(unsigned long long)ec);
  }
  uint64_t result,word=19,ee,ec;
#ifdef NATIVE
  effects=7;capture=11;result=guarded(&word,11);ee=effects;ec=capture;
#else
  std::fill(image.begin(),image.end(),0);store(effect,7);store(captured,11);
  store(input,11);store(input+16,3);store(input+24,19);store(input+48,0xdeadbeef);
  if(run()!=0)return 7;
  store(input+8,1);auto saved=image;
  for(unsigned i=0;i<128;++i)if(run()!=2 || image!=saved)return 8;
  store(input+8,0);unsigned status=0,calls=0;while(!status && ++calls<1024){status=run();pending+=!status;}
  if(status!=1)return 9;
  result=load(input+48);word=load(input+24);ee=load(effect);ec=load(captured);
  printf("INVALID_NULL_RESUMES,128,source_effects,0,record_changes,0\n");
  printf("COMPLETED,2049,pending,%u,entries,%u,errors,0\n",pending,entries);bpf_object__close(object);
#endif
  printf("RESULT,2048,%llu,%llu,23,%llu,%llu\n",(unsigned long long)result,(unsigned long long)word,(unsigned long long)ee,(unsigned long long)ec);return 0;
}
