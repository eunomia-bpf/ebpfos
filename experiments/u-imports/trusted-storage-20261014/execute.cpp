// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <sched.h>
#include <cstdint>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include "tools/componentizer/idioms/field_authority.h"
static const btf *types;
static int prepare(bpf_program *,bpf_prog_load_opts *options,long)
{
 options->prog_flags|=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
 return 0;
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;std::vector<char> log(8<<20);
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler_options,.prog_prepare_load_fn=prepare);
 int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler_options);
 if(handler<0)return 3;
 auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
 bpf_map *map;
 if(!error)bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map))
  if(bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE))return 4;
 if(error)return 5;
 types=bpf_object__btf(object);int var=btf__find_by_name_kind(types,"storage_record",BTF_KIND_VAR);
 int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC),offset=-1;unsigned bytes=0;bpf_map *recordMap=nullptr;
 if(var>0 && section>0){auto *t=btf__type_by_id(types,section);auto *vars=btf_var_secinfos(t);
  for(unsigned n=0;n<btf_vlen(t);++n)if(vars[n].type==unsigned(var))offset=vars[n].offset;}
 bpf_object__for_each_map(map,object)if(std::strstr(bpf_map__name(map),".bss")){recordMap=map;bytes=bpf_map__value_size(map);}
 if(!recordMap || offset<0 || unsigned(offset+72)>bytes)return 6;
 std::vector<unsigned char> data(bytes);uint64_t initial[9]={0x123456789abcdef0ULL,0,0,0,0,0,0,0xfedcba9876543210ULL,0};
 std::memcpy(data.data()+offset,initial,72);
 if(bpf_map__set_initial_value(recordMap,data.data(),bytes))return 8;
 error=bpf_object__load(object);std::ofstream("/output/verifier.log")<<log.data();
 if(error){std::printf("LOAD_FAILED,%d\n",error);return 5;}
 int fd=bpf_program__fd(bpf_object__next_program(object,nullptr)),mapfd=bpf_map__fd(recordMap);unsigned key=0;
 // The observed userspace-write refusal remains enforced after ownership.
 uint64_t bad=123;std::memcpy(data.data()+offset+64,&bad,8);
 if(bpf_map_update_elem(mapfd,&key,data.data(),0)!=-1 || errno!=EPERM)return 12;
 if(bpf_map_lookup_elem(mapfd,&key,data.data()))return 13;
 std::memcpy(&bad,data.data()+offset+64,8);if(bad)return 13;
 std::puts("OWNERSHIP,userspace_write_refused,1");
 for(unsigned i=0;i<512;++i){cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(i/128,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 7;
  uint64_t input[9]={0x123456789abcdef0ULL,i*0x9e3779b97f4a7c15ULL,0,0,0,0,0,0xfedcba9876543210ULL,i+1};
  LIBBPF_OPTS(bpf_test_run_opts,run);if(bpf_prog_test_run_opts(fd,&run)||run.retval)return 9;
  if(bpf_map_lookup_elem(mapfd,&key,data.data()))return 10;uint64_t output[9];std::memcpy(output,data.data()+offset,72);
  if(output[0]!=input[0]||output[1]!=input[1]||output[7]!=input[7]||output[8]!=input[8]||output[4]!=i/128||output[5]!=i/128||
      output[6]!=(input[1]^output[3]^(output[2]<<32)^(output[4]<<48)))return 11;
  std::printf("RESULT,%u,%llu,%llu,%llu,%llu,%llu,%llu\n",i,(unsigned long long)output[1],(unsigned long long)output[2],
      (unsigned long long)output[3],(unsigned long long)output[4],(unsigned long long)output[5],(unsigned long long)output[6]);
 }
 std::puts("COMPLETED,512,errors,0");bpf_object__close(object);libbpf_unregister_prog_handler(handler);return 0;
}
