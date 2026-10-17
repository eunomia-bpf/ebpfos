// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include "tools/componentizer/idioms/field_authority.h"
static ebpfos_field_authority *authority;
static bpf_object *object;
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long) {
 opts->prog_flags|=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
 return ebpfos_field_authority_prepare(bpf_object__btf(object),opts,authority);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 if(ebpfos_field_authority_open(argv[2],&authority))return 3;
 std::vector<char> log(8<<20);
 LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);
 if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 4;
 object=bpf_object__open_file(argv[1],&opts);if(libbpf_get_error(object))return 5;
 bpf_map *map; bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map))bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE);
 int rc=bpf_object__load(object);std::ofstream(std::string("/output/")+argv[4]+".verifier")<<log.data();
 std::printf("LOAD,%s,%d\n",argv[4],rc);if(rc)return std::strcmp(argv[3],"reject")==0?0:6;
 if(std::strcmp(argv[3],"reject")==0)return 7;
 int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));
 bpf_map *record=nullptr;bpf_object__for_each_map(map,object)if(std::strstr(bpf_map__name(map),".bss.context"))record=map;
 if(!record || bpf_map__value_size(record)!=96)return 8;
 for(unsigned n=0;n<256;++n) {
  LIBBPF_OPTS(bpf_test_run_opts,run);if(bpf_prog_test_run_opts(fd,&run)||run.retval)return 9;
  unsigned key=0;unsigned long long words[12];if(bpf_map_lookup_elem(bpf_map__fd(record),&key,words))return 10;
  if(words[0]!=n+1||words[1]!=0x123456789abcdef0ULL||words[11]!=0xfedcba9876543210ULL)return 11;
  std::printf("RESULT,%s,%u",argv[4],n);for(unsigned i=2;i<11;++i)std::printf(",%llu",words[i]);std::puts("");
 }
 std::printf("COMPLETED,%s,256\n",argv[4]);bpf_object__close(object);ebpfos_field_authority_close(authority);return 0;
}
