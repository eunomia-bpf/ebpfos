// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <vector>
#include <cstring>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <fstream>
#else
extern "C" uint32_t iter_div_u64_rem(uint64_t, uint32_t, uint64_t *);
#endif
struct Input {uint64_t dividend;uint32_t divisor,padding;uint64_t left,remainder,right,quotient;};
int main(int argc,char **argv) {
  if(argc!=2)return 2;
#ifndef NATIVE
  std::vector<char> log(2<<20);bpf_object_open_opts options={};options.sz=sizeof(options);
  options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
  auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
  if(!error)error=bpf_object__load(object);
  std::ofstream("/output/verifier.log")<<log.data();
  if(error){printf("LOAD_FAILED %d\n",error);return 3;}
  int fd=bpf_program__fd(bpf_object__next_program(object,nullptr)),mapfd=-1;unsigned bytes=0;
  bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);}
  const btf *types=bpf_object__btf(object);int var=btf__find_by_name_kind(types,"division_input",BTF_KIND_VAR);
  int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC),offset=-1;
  if(var>=0 && section>=0){auto *type=btf__type_by_id(types,section);auto *items=btf_var_secinfos(type);
    for(unsigned i=0;i<btf_vlen(type);++i)if(items[i].type==unsigned(var))offset=items[i].offset;}
  if(mapfd<0 || offset<0 || unsigned(offset+sizeof(Input))>bytes)return 4;
  std::vector<unsigned char> image(bytes);unsigned key=0;
#else
  (void)argv;
#endif
  for(unsigned i=0;i<2050;++i) {
    const uint32_t divisors[]={1,2,3,7,0x7fffffff,0x80000000,0xffffffff};
    Input input={};input.divisor=divisors[i%7];input.dividend=uint64_t(i%1024)*input.divisor+i%input.divisor;
    if(i==2048){input.divisor=1;input.dividend=(1ULL<<32)+3;}
    if(i==2049){input.divisor=0xffffffff;input.dividend=~0ULL;}
    input.left=0x13579bdf2468ace0ULL;input.right=0xfedcba9876543210ULL;
    input.remainder=0xdeadbeefcafef00dULL;input.quotient=~0ULL;
    auto original=input;
#ifdef NATIVE
    input.quotient=iter_div_u64_rem(input.dividend,input.divisor,&input.remainder);
#else
    memcpy(image.data()+offset,&input,sizeof(input));
    if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY))return 5;
    unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);test.ctx_in=context;test.ctx_size_in=sizeof(context);
    error=bpf_prog_test_run_opts(fd,&test);if(error || test.retval)return 6;
    if(bpf_map_lookup_elem(mapfd,&key,image.data()))return 7;
    memcpy(&input,image.data()+offset,sizeof(input));
#endif
    if(input.dividend!=original.dividend || input.divisor!=original.divisor || input.padding!=original.padding ||
       input.left!=original.left || input.right!=original.right ||
       input.quotient!=uint32_t(original.dividend/original.divisor) || input.remainder!=original.dividend%original.divisor)return 8;
    printf("RESULT,%u,%llu,%u,%llu,%llu,%llu,%llu\n",i,(unsigned long long)input.dividend,input.divisor,
        (unsigned long long)input.quotient,(unsigned long long)input.remainder,(unsigned long long)input.left,(unsigned long long)input.right);
  }
#ifndef NATIVE
  bpf_object__close(object);
#endif
  printf("COMPLETED,2050,errors,0\n");return 0;
}
