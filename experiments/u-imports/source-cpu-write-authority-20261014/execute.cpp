// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#ifdef NATIVE
struct timespec64 { long tv_sec,tv_nsec; };
extern "C" void store_words(timespec64 *,unsigned long);
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
#include "../../../tools/componentizer/idioms/field_authority.h"
struct Fields { const btf *types;ebpfos_field_authority *authority; };
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long cookie) {
 auto *f=reinterpret_cast<Fields *>(cookie);opts->prog_flags|=BPF_F_SLEEPABLE;
 return ebpfos_field_authority_prepare(f->types,opts,f->authority);
}
#endif
int main(int argc,char **argv) {
#ifndef NATIVE
 if(argc!=3)return 2;Fields fields{};
 if(ebpfos_field_authority_open(argv[2],&fields.authority))return 3;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.cookie=reinterpret_cast<long>(&fields),.prog_prepare_load_fn=prepare);
 if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 4;
 std::vector<char> log(8<<20);LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 auto *object=bpf_object__open_file(argv[1],&open);if(!object||libbpf_get_error(object))return 5;
 fields.types=bpf_object__btf(object);int rc=bpf_object__load(object);std::ofstream("/output/words.verifier")<<log.data();
 if(rc)return 6;auto *program=bpf_object__find_program_by_name(object,"words_entry");if(!program)return 7;
#endif
 puts("case,a,b,result,output0,output1");
 for(unsigned i=0;i<2048;++i) {
  uint64_t input[2]={uint64_t(i)*0x9e3779b97f4a7c15ULL,uint64_t(i^0x155)*0xd6e8feb86659fd93ULL};
  if(i<4){input[0]=i==0?0:i==1?~0ULL:i==2?0x8000000000000000ULL:0x7fffffffffffffffULL;input[1]=i&1?0:~0ULL;}
  unsigned result;uint64_t observed[2];
#ifdef NATIVE
  timespec64 value{(long)input[0],(long)input[1]};store_words(&value,input[0]^input[1]);uint64_t got_a=value.tv_sec,got_b=value.tv_nsec;result=unsigned(got_a^got_b^(got_a>>32)^(got_b>>32));observed[0]=got_a;observed[1]=got_b;
#else
  uint64_t frame[38]={};memcpy(frame,input,16);
  LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));if(bpf_prog_test_run_opts(bpf_program__fd(program),&run))return 8;result=run.retval;observed[0]=frame[22];observed[1]=frame[23];
#endif
  // Reconstruct every touched byte and the untouched neighbor independently.
  uint8_t bytes[16];memcpy(bytes,input,16);uint64_t word=input[0]^input[1];bytes[0]=uint8_t(word);uint16_t half=word;uint32_t narrow=word;memcpy(bytes+2,&half,2);memcpy(bytes+4,&narrow,4);memcpy(bytes+8,&word,8);uint64_t a,b;memcpy(&a,bytes,8);memcpy(&b,bytes+8,8);
  if(result!=unsigned(a^b^(a>>32)^(b>>32)) || observed[0]!=a || observed[1]!=b)return 9;
  printf("%u,%llu,%llu,%u,%llu,%llu\n",i,(unsigned long long)input[0],(unsigned long long)input[1],result,(unsigned long long)observed[0],(unsigned long long)observed[1]);
 }
 return 0;
}
