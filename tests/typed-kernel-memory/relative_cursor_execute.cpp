// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <vector>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <fstream>
#else
extern "C" uint64_t native_length(const char *,uint64_t) __asm__("__u_native_strnlen");
extern "C" int native_compare(const char *,const char *) __asm__("__u_native_strcmp");
#endif
struct Input {uint64_t n,which,left;unsigned char a[257],b[257];uint64_t right,packet[2],record[128];};
int main(int argc,char **argv) {
  if(argc!=2)return 2;
#ifndef NATIVE
  std::vector<char> log(2<<20);bpf_object_open_opts options={};options.sz=sizeof(options);
  options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
  auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
  if(!error)error=bpf_object__load(object);std::ofstream("/output/verifier.log")<<log.data();
  if(error){printf("LOAD_FAILED %d\n",error);return 3;}
  int fd=bpf_program__fd(bpf_object__next_program(object,nullptr)),mapfd=-1;unsigned bytes=0;
  bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);}
  const btf *types=bpf_object__btf(object);int var=btf__find_by_name_kind(types,"relative_input",BTF_KIND_VAR);
  int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC),offset=-1;
  if(var>=0 && section>=0){auto *type=btf__type_by_id(types,section);auto *items=btf_var_secinfos(type);
    for(unsigned i=0;i<btf_vlen(type);++i)if(items[i].type==unsigned(var))offset=items[i].offset;}
  if(mapfd<0 || offset<0 || unsigned(offset+sizeof(Input))>bytes)return 4;
  std::vector<unsigned char> image(bytes);unsigned key=0,pending=0,entries=0;
  auto run=[&](){
    if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY))return 3u;
    unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);test.ctx_in=context;test.ctx_size_in=sizeof(context);
    int rc=bpf_prog_test_run_opts(fd,&test);if(rc || bpf_map_lookup_elem(mapfd,&key,image.data()))return 3u;
    ++entries;return test.retval;
  };
#else
  (void)argv;
#endif
  for(unsigned i=0;i<2048;++i) {
    Input input={};unsigned length=(i*17)%257,mode=(i/2)%8;
    input.which=(i%2)+mode*2;input.left=0x13579bdf2468ace0ULL;input.right=0xfedcba9876543210ULL;
    for(unsigned j=0;j<length;++j)input.a[j]=input.b[j]=(j*37+i*13)%255+1;
    if(length && mode>=1 && mode<=3){unsigned at=mode==1?0:mode==2?length/2:length-1;input.b[at]=input.b[at]==255?1:255;}
    if(mode==4)input.b[length/3]=0;
    if(mode==5 && length<256)input.b[length]=71;
    if(mode==6 && length){input.a[0]=i%255+1;input.b[0]=255-i%255;}
    const uint64_t limits[]={0,1,length?length-1:0,length,uint64_t(length)+1,256,512,~0ULL};input.n=limits[(i/16)%8];
    auto original=input;uint64_t result;
#ifdef NATIVE
    result=(input.which&1)?uint32_t(native_compare((char*)input.a,mode==7?(char*)input.a:(char*)input.b)):
        native_length((char*)input.a,input.n);
#else
    memcpy(image.data()+offset,&input,sizeof(input));unsigned status=0,calls=0;
    while(!status && ++calls<1024){status=run();pending+=!status;}
    if(status!=1)return 5;
    memcpy(&input,image.data()+offset,sizeof(input));result=input.record[1];
    auto saved=image;if(run()!=1 || image!=saved)return 6;
#endif
    if(input.n!=original.n || input.which!=original.which || input.left!=original.left || input.right!=original.right ||
        memcmp(input.a,original.a,sizeof(input.a)) || memcmp(input.b,original.b,sizeof(input.b)))return 7;
    printf("RESULT,%u,%llu,%llu,%llu\n",i,(unsigned long long)result,(unsigned long long)input.left,(unsigned long long)input.right);
  }
#ifndef NATIVE
  printf("COMPLETED,2048,pending,%u,entries,%u,errors,0\n",pending,entries);bpf_object__close(object);
#else
  printf("COMPLETED,2048,errors,0\n");
#endif
  return 0;
}
