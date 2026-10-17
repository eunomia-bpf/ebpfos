// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cerrno>
#ifdef NATIVE
struct load_weight {unsigned long weight;unsigned inv_weight;};
extern "C" unsigned copy_words(load_weight *,unsigned long,unsigned long);
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
static int prepare(bpf_program *,bpf_prog_load_opts *o,long){o->prog_flags|=BPF_F_SLEEPABLE;return 0;}
#endif
int main(int argc,char **argv){
#ifndef NATIVE
 if(argc!=2)return 2;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);
 if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 3;
 std::vector<char> log(8<<20);LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 auto *object=bpf_object__open_file(argv[1],&open);if(!object||libbpf_get_error(object))return 4;
 int rc=bpf_object__load(object);std::ofstream("/output/values.verifier")<<log.data();if(rc||bpf_object__btf_fd(object)<0)return 5;
 auto *program=bpf_object__find_program_by_name(object,"update_entry");if(!program)return 6;
#endif
 puts("case,first,second,selected,result,left,right,guard_before,guard_after");
 for(unsigned i=0;i<2048;++i){
  uint64_t a=uint64_t(i)*0x9e3779b97f4a7c15ULL,b=uint64_t(i^0x155)*0xd6e8feb86659fd93ULL;
  if(i<4){a=i==0?0:i==1?~0ULL:i==2?0x8000000000000000ULL:0x7fffffffffffffffULL;b=i&1?0:~0ULL;}
  unsigned selected=i&1,result;uint64_t left,right,before,after;
#ifdef NATIVE
  struct {volatile uint64_t before;load_weight cell;volatile uint64_t after;} value;
  value.before=a^0x1020304050607080ULL;value.after=b^0x8877665544332211ULL;
  uint64_t words[2]={a,b};std::memcpy(&value.cell,words,sizeof(value.cell));
  result=copy_words(selected?&value.cell:nullptr,a^b,b);std::memcpy(words,&value.cell,sizeof(value.cell));
  left=words[0];right=words[1];before=value.before;after=value.after;
#else
  uint64_t input[38]={a,b,selected};LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=input,.ctx_size_in=sizeof(input));
  int rc=bpf_prog_test_run_opts(bpf_program__fd(program),&run);if(rc){std::fprintf(stderr,"test_run case=%u rc=%d errno=%d (%s)\n",i,rc,errno,std::strerror(errno));return 7;}
  result=run.retval;left=input[22];right=input[23];before=input[24];after=input[25];
#endif
  uint64_t expected_left=a,expected_right=b;unsigned expected_result=~0U;
  if(selected){expected_left=(a^b)^0x8f42d35a09c61be7ULL;expected_right=((a^b)&2)?b^0xe19307ac5b2468dfULL:b+0x13679bdf02468aceULL;expected_result=unsigned(expected_left^unsigned(expected_right));}
  if(left!=expected_left||right!=expected_right||result!=expected_result||before!=(a^0x1020304050607080ULL)||after!=(b^0x8877665544332211ULL))return 8;
  printf("%u,%llu,%llu,%u,%u,%llu,%llu,%llu,%llu\n",i,(unsigned long long)a,(unsigned long long)b,selected,result,(unsigned long long)left,(unsigned long long)right,(unsigned long long)before,(unsigned long long)after);
 }
#ifndef NATIVE
 bpf_object__close(object);
#endif
}
