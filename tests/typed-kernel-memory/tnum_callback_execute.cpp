// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <fstream>
#endif
struct Input {
 uint64_t size,value,mask;unsigned char bytes[80];int32_t result;uint32_t pad;
 uint64_t prefix,left,right;
};
#ifdef NATIVE
extern "C" {extern Input tnum_callback_input;void tnum_compare_complete(void);}
#endif
static uint64_t random_word(uint64_t &s) {s^=s<<13;s^=s>>7;s^=s<<17;return s;}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
#ifndef NATIVE
 std::vector<char> log(8<<20);bpf_object_open_opts options={};options.sz=sizeof(options);
 options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
 auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
 if(!error)error=bpf_object__load(object);
 std::ofstream("/output/verifier.log")<<log.data();
 if(error){printf("LOAD_FAILED %d\n",error);return 3;}
 auto *program=bpf_object__find_program_by_name(object,"tnum_callback_entry");if(!program)return 4;
 int fd=bpf_program__fd(program),mapfd=-1,offset=-1;unsigned bytes=0;bpf_map *map;
 bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){
  mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);
 }
 const btf *types=bpf_object__btf(object);int var=btf__find_by_name_kind(types,"tnum_callback_input",BTF_KIND_VAR);
 int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC);
 if(var>=0 && section>=0){auto *type=btf__type_by_id(types,section);
  for(unsigned i=0;i<btf_vlen(type);++i)if(btf_var_secinfos(type)[i].type==unsigned(var))offset=btf_var_secinfos(type)[i].offset;
 }
 if(mapfd<0 || offset<0 || offset+sizeof(Input)>bytes)return 4;
 std::vector<unsigned char> image(bytes);unsigned key=0;
#else
 (void)argv;
#endif
 uint64_t state=0x326abe91572361ULL;
 const uint64_t sizes[]={0,1,2,7,32,63,64,65,79,80,~0ULL};
 for(unsigned i=0;i<2048;++i) {
  Input input={};input.size=sizes[i%11];input.value=i%4==0?0:i%4==1?~0ULL:random_word(state);
  input.mask=i%5==0?0:i%5==1?~0ULL:random_word(state);
  for(auto &byte:input.bytes)byte=random_word(state);
  input.result=-123;input.pad=0x76ab3291;input.prefix=random_word(state);
  input.left=random_word(state);input.right=random_word(state);
  Input expected=input;++expected.prefix;expected.result=64;
  for(unsigned pos=0;pos<64;++pos)if(pos+1<input.size){
   unsigned bit=63-pos;expected.bytes[pos]=(input.mask>>bit&1)?'x':(input.value>>bit&1)?'1':'0';
  }
  expected.bytes[input.size-1<64?input.size-1:64]=0;
#ifdef NATIVE
  tnum_callback_input=input;tnum_compare_complete();input=tnum_callback_input;
#else
  memcpy(image.data()+offset,&input,sizeof(input));if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY))return 5;
  unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);test.ctx_in=context;test.ctx_size_in=sizeof(context);
  int rc=bpf_prog_test_run_opts(fd,&test);if(rc || test.retval){printf("EXECUTION_FAILED,%u,%d,%u\n",i,rc,test.retval);return 6;}
  if(bpf_map_lookup_elem(mapfd,&key,image.data()))return 6;memcpy(&input,image.data()+offset,sizeof(input));
#endif
  if(memcmp(&input,&expected,sizeof(input))){printf("MISMATCH,%u\n",i);return 7;}
  printf("RESULT,%u,%llu,%llu,%llu,%d,%u,%llu,%llu,%llu,",i,
   (unsigned long long)input.size,(unsigned long long)input.value,(unsigned long long)input.mask,
   input.result,input.pad,(unsigned long long)input.prefix,(unsigned long long)input.left,(unsigned long long)input.right);
  for(unsigned char byte:input.bytes)printf("%02x",byte);puts("");
 }
 puts("COMPLETED,2048,errors,0");
#ifndef NATIVE
 bpf_object__close(object);
#endif
 return 0;
}
