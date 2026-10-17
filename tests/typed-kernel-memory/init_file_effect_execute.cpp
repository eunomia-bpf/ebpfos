// SPDX-License-Identifier: GPL-2.0-only
// Separate-guest byte comparison, not execution at the original kernel entry.
#include <cstdio>
#include <cstdint>
#include <cstring>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
#else
extern "C" unsigned char fixture_storage[512];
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
 int fd=bpf_program__fd(program),mapfd=-1; bpf_map *map;
 bpf_object__for_each_map(map,object)
  if(bpf_map__is_internal(map)&&bpf_map__value_size(map)==512)mapfd=bpf_map__fd(map);
 if(mapfd<0)return 5;
#endif
 uint64_t random=0x83bf00bad7821921ULL;
 for(unsigned i=0;i<1024;++i) {
  alignas(8) unsigned char bytes[512];
  for(unsigned j=0;j<512;++j){random^=random<<13;random^=random>>7;random^=random<<17;bytes[j]=random;}
  uint32_t flags=(i*2654435761U)&0x3fffffffU,mode=i&1;
  memcpy(bytes,&flags,4);memcpy(bytes+4,&mode,4);
  uint64_t before=0;memcpy(&before,bytes+256,8);
#ifdef NATIVE
  memcpy(fixture_storage,bytes,512);if(fixture_run(nullptr))return 6;memcpy(bytes,fixture_storage,512);
#else
  unsigned key=0;if(bpf_map_update_elem(mapfd,&key,bytes,BPF_ANY))return 7;
  bpf_test_run_opts run={};run.sz=sizeof(run);
  if(bpf_prog_test_run_opts(fd,&run)||run.retval||bpf_map_lookup_elem(mapfd,&key,bytes))return 8;
#endif
  uint64_t after=0,relation=0;memcpy(&after,bytes+256,8);memcpy(&relation,bytes+8,8);
  if(after!=before+(mode?0:1)||relation!=1)return 9;
  printf("CASE %u ",i);for(unsigned char value:bytes)printf("%02x",value);puts("");
 }
 puts("COMPLETED cases=1024 errors=0");
#ifndef NATIVE
 bpf_object__close(object);
#endif
 return 0;
}
