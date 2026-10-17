// SPDX-License-Identifier: GPL-2.0-only
#include <cstdio>
#include <cstdint>
#include <cstring>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
#else
extern "C" unsigned char fixture_storage[1024];
extern "C" int fixture_run(void *);
#endif
int main(int argc,char **argv) {
#ifndef NATIVE
 if(argc!=2)return 2;
 std::vector<char> log(8<<20);bpf_object_open_opts options={};options.sz=sizeof(options);
 options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
 auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
 if(!error)error=bpf_object__load(object);std::ofstream("effect.verifier")<<log.data();
 if(error){printf("LOAD_FAILED %d\n",error);return 3;}
 auto *program=bpf_object__find_program_by_name(object,"fixture_run");if(!program)return 4;
 int fd=bpf_program__fd(program),mapfd=-1;bpf_map *map;
 bpf_object__for_each_map(map,object)
  if(bpf_map__is_internal(map)&&bpf_map__value_size(map)==1024)mapfd=bpf_map__fd(map);
 if(mapfd<0)return 5;
#endif
 uint64_t random=0x849abc1978fe8001ULL;
 for(unsigned i=0;i<1024;++i) {
  alignas(8) unsigned char bytes[1024],expected[1024];
  for(unsigned j=0;j<1024;++j){random^=random<<13;random^=random>>7;random^=random<<17;bytes[j]=random;}
  // Include every index and boundary values, including all-bits-set input.
#ifdef LINUX_REPLAY
  const uint64_t periods[]={0,1,2,31,32,33,63,64,65,2015,2016,2017,UINT64_MAX};
  if(i<sizeof(periods)/sizeof(*periods))memcpy(bytes,&periods[i],8);
  memcpy(expected,bytes,1024);
#else
  if(i<16){uint64_t input=i<8?i:UINT64_MAX-(i-8);memcpy(bytes,&input,8);}
  memcpy(expected,bytes,1024);uint64_t input,word;memcpy(&input,bytes,8);input&=7;
  memcpy(&word,bytes+8+input*8,8);++word;
  memcpy(expected+8+input*8,&word,8);memcpy(expected+72,&input,8);
#endif
#ifdef NATIVE
  memcpy(fixture_storage,bytes,1024);if(fixture_run(nullptr))return 6;memcpy(bytes,fixture_storage,1024);
#else
  unsigned key=0;if(bpf_map_update_elem(mapfd,&key,bytes,BPF_ANY))return 7;
  bpf_test_run_opts run={};run.sz=sizeof(run);
  if(bpf_prog_test_run_opts(fd,&run)||run.retval||bpf_map_lookup_elem(mapfd,&key,bytes))return 8;
#endif
#ifdef LINUX_REPLAY
  // The original Linux body supplies the oracle for its result. This arm
  // checks all surrounding bytes; separate guests compare the complete buffer.
  memcpy(expected+72,bytes+72,4);
#endif
  if(memcmp(bytes,expected,1024))return 9;
  printf("CASE %u ",i);for(unsigned char value:bytes)printf("%02x",value);puts("");
 }
 puts("COMPLETED cases=1024 errors=0");
#ifndef NATIVE
 bpf_object__close(object);
#endif
 return 0;
}
