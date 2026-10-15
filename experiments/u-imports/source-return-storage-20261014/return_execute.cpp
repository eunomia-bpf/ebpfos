// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
#include "../../../tools/componentizer/idioms/field_authority.h"
struct Fields {const btf *types;ebpfos_field_authority *authority;};
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long cookie) {
  auto *fields=reinterpret_cast<Fields *>(cookie);opts->prog_flags|=BPF_F_SLEEPABLE;
  return ebpfos_field_authority_prepare(fields->types,opts,fields->authority);
}
#else
extern "C" unsigned scalar_entry(unsigned long *);
#endif
int main(int argc,char **argv) {
#ifndef NATIVE
  if(argc!=3)return 1;Fields fields{};
  if(ebpfos_field_authority_open(argv[2],&fields.authority))return 2;
  LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.cookie=reinterpret_cast<long>(&fields),.prog_prepare_load_fn=prepare);
  if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 3;
  std::vector<char> log(8<<20);LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file(argv[1],&open);if(!object||libbpf_get_error(object))return 4;
  fields.types=bpf_object__btf(object);int rc=bpf_object__load(object);
  std::ofstream("/output/effects.verifier")<<log.data();if(rc)return 5;
  auto *program=bpf_object__find_program_by_name(object,"scalar_entry");if(!program)return 6;
#endif
  puts("case,a,b,result,union_word,flags,counter,zeroed");
  for(unsigned i=0;i<2048;++i) {
    uint64_t a=uint64_t(i)*0x9e3779b97f4a7c15ULL,b=uint64_t(i^0x155)*0xd6e8feb86659fd93ULL;
    if(i<4){a=i==0?0:i==1?~0ULL:i==2?1ULL<<63:(1ULL<<63)-1;b=i&1?0:~0ULL;}
    unsigned long frame[38]={};frame[0]=a;frame[1]=b;unsigned result;
#ifdef NATIVE
    result=scalar_entry(frame);
#else
    LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));
    if(bpf_prog_test_run_opts(bpf_program__fd(program),&run))return 7;result=run.retval;
#endif
    uint64_t word=(a&1)?0xa5a5a5a5U:(uint16_t(a)|(uint32_t(uint16_t(b))<<16));
    uint64_t flags=0xa5a5a5a5U,count=0xa5a5a5a5a5a5a5a5ULL;
    unsigned expected=unsigned(word);
    if(frame[22]!=word || frame[23]!=flags || frame[24]!=count || frame[25]!=uint64_t(!(a&1)) || result!=expected)return 8;
    printf("%u,%llu,%llu,%u,%llu,%llu,%llu,%lu\n",i,(unsigned long long)a,(unsigned long long)b,result,
        (unsigned long long)frame[22],(unsigned long long)frame[23],(unsigned long long)frame[24],frame[25]);
  }
  puts("EFFECTS_COMPLETE records=2048");return 0;
}
