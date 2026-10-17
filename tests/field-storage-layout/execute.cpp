// SPDX-License-Identifier: GPL-2.0-only
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cerrno>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
#else
extern "C" unsigned char fixture_storage[8192];
extern "C" int fixture_run(void *);
#endif
int main(int argc,char **argv) {
#ifndef NATIVE
 if(argc!=2)return 2;std::vector<char> log(8<<20);bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
 auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);if(!error)error=bpf_object__load(object);std::ofstream("effect.verifier")<<log.data();if(error){printf("LOAD_FAILED %d\n",error);return 3;}
 auto *program=bpf_object__find_program_by_name(object,"fixture_run");if(!program)return 4;int fd=bpf_program__fd(program),mapfd=-1;bpf_map *map;
 bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map)&&bpf_map__value_size(map)==8192)mapfd=bpf_map__fd(map);if(mapfd<0)return 5;
#endif
 uint64_t random=0x849abc1978fe8001ULL;
 for(unsigned i=0;i<256;++i) {
  alignas(8) unsigned char bytes[8192],before[8192];for(auto &byte:bytes){random^=random<<13;random^=random>>7;random^=random<<17;byte=random;}
  const uint64_t periods[]={0,1,2,15,16,31,32,33,63,64,65,INT64_MAX,UINT64_MAX};if(i<156) {
   const uint32_t bounds[]={0,1,16,32,0x7fffffffU,0xffffffffU};uint32_t bound=bounds[(i/2)%6];
   for(unsigned offset=0;offset<760;offset+=4)memcpy(bytes+offset,&bound,4);
   memset(bytes+1024,(i&1)?255:0,sizeof(bytes)-1024);
   uint64_t period=periods[(i/12)%(sizeof(periods)/sizeof(*periods))];memcpy(bytes+768,&period,8);
  }
  memcpy(before,bytes,sizeof(bytes));
#ifdef NATIVE
  memcpy(fixture_storage,bytes,sizeof(bytes));if(fixture_run(nullptr))return 6;memcpy(bytes,fixture_storage,sizeof(bytes));
#else
  unsigned key=0;if(bpf_map_update_elem(mapfd,&key,bytes,BPF_ANY))return 7;bpf_test_run_opts run={};run.sz=sizeof(run);int error=bpf_prog_test_run_opts(fd,&run);if(error||run.retval){printf("RUN_FAILED case=%u rc=%d errno=%d retval=%u\n",i,error,errno,run.retval);return 8;}
  if(bpf_map_lookup_elem(mapfd,&key,bytes)){printf("LOOKUP_FAILED case=%u errno=%d\n",i,errno);return 8;}
#endif
  memcpy(before+768,bytes+768,8);if(memcmp(before,bytes,sizeof(bytes)))return 9;
  printf("CASE %u ",i);for(auto byte:bytes)printf("%02x",byte);puts("");
 }
 puts("COMPLETED cases=256 errors=0");
#ifndef NATIVE
 bpf_object__close(object);
#endif
}
