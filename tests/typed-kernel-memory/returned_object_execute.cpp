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
struct Record {uint64_t left;void *pointer;uint64_t marker,right;};
struct Input {uint64_t choose,value,result,prefix;};
#ifdef NATIVE
extern "C" {
extern Record writer_record;
extern Input writer_input;
void returned_compare_complete(void);
}
#else
static int variable_offset(const btf *types,const char *name) {
 int var=btf__find_by_name_kind(types,name,BTF_KIND_VAR);
 int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC);
 if(var<0 || section<0)return -1;
 const auto *type=btf__type_by_id(types,section);
 for(unsigned i=0;i<btf_vlen(type);++i)
  if(btf_var_secinfos(type)[i].type==unsigned(var))return btf_var_secinfos(type)[i].offset;
 return -1;
}
#endif
static uint64_t random_word(uint64_t &s) {s^=s<<13;s^=s>>7;s^=s<<17;return s;}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
#ifndef NATIVE
 std::vector<char> log(8<<20);
 bpf_object_open_opts options={};options.sz=sizeof(options);
 options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=1;
 auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
 if(!error)error=bpf_object__load(object);
 std::ofstream("/output/verifier.log")<<log.data();
 if(error){printf("LOAD_FAILED %d\n",error);return 3;}
 auto *program=bpf_object__find_program_by_name(object,"returned_object_entry");
 if(!program)return 4;
 int fd=bpf_program__fd(program),mapfd=-1;unsigned bytes=0;bpf_map *map;
 bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){
  mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);
 }
 int inputOffset=variable_offset(bpf_object__btf(object),"writer_input");
 int recordOffset=variable_offset(bpf_object__btf(object),"writer_record");
 if(mapfd<0 || inputOffset<0 || recordOffset<0 ||
    inputOffset+sizeof(Input)>bytes || recordOffset+sizeof(Record)>bytes)return 4;
 std::vector<unsigned char> image(bytes);unsigned key=0;
#else
 (void)argv;
#endif
 uint64_t state=0x9b247612f13ac9ULL;
 for(unsigned i=0;i<2048;++i) {
  Input input={i%5==0?0:random_word(state),random_word(state),random_word(state),random_word(state)};
  Record record={random_word(state),nullptr,random_word(state),random_word(state)};
  Input expectedInput=input;Record expectedRecord=record;
  ++expectedInput.prefix;
  expectedInput.result=input.choose?input.value:~0ULL;
  if(input.choose)expectedRecord.marker=input.value;
#ifdef NATIVE
  writer_record=record;writer_input=input;returned_compare_complete();
  input=writer_input;record=writer_record;
#else
  memcpy(image.data()+inputOffset,&input,sizeof(input));
  memcpy(image.data()+recordOffset,&record,sizeof(record));
  if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY))return 5;
  unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);
  test.ctx_in=context;test.ctx_size_in=sizeof(context);
  int rc=bpf_prog_test_run_opts(fd,&test);
  if(rc || test.retval){printf("EXECUTION_FAILED,%u,%d,%u\n",i,rc,test.retval);return 6;}
  if(bpf_map_lookup_elem(mapfd,&key,image.data()))return 6;
  memcpy(&input,image.data()+inputOffset,sizeof(input));
  memcpy(&record,image.data()+recordOffset,sizeof(record));
#endif
  if(memcmp(&input,&expectedInput,sizeof(input)) || memcmp(&record,&expectedRecord,sizeof(record))){
   printf("MISMATCH,%u\n",i);return 7;
  }
  printf("RESULT,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",i,
   (unsigned long long)input.choose,(unsigned long long)input.value,
   (unsigned long long)input.result,(unsigned long long)input.prefix,
   (unsigned long long)record.left,(unsigned long long)(uintptr_t)record.pointer,
   (unsigned long long)record.marker,(unsigned long long)record.right);
 }
 puts("COMPLETED,2048,errors,0");
#ifndef NATIVE
 bpf_object__close(object);
#endif
 return 0;
}
