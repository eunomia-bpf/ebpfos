// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cerrno>
#ifdef NATIVE
struct timespec64 { long tv_sec,tv_nsec; };
extern "C" unsigned update_cell(timespec64 *,unsigned long,unsigned long);
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
static int prepare(bpf_program *,bpf_prog_load_opts *options,long) {options->prog_flags|=BPF_F_SLEEPABLE;return 0;}
#endif
int main(int argc,char **argv) {
#ifndef NATIVE
 if(argc!=2)return 2;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 3;
 std::vector<char> log(8<<20);LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);auto *object=bpf_object__open_file(argv[1],&open);if(!object||libbpf_get_error(object))return 4;
 int rc=bpf_object__load(object);std::ofstream("/output/values.verifier")<<log.data();if(rc||bpf_object__btf_fd(object)<0)return 5;
 auto *program=bpf_object__find_program_by_name(object,"update_entry");if(!program)return 6;
#endif
 puts("case,first,second,selected,result,left,right,guard_before,guard_after");
 for(unsigned i=0;i<2048;++i) {
  uint64_t a=uint64_t(i)*0x9e3779b97f4a7c15ULL,b=uint64_t(i^0x155)*0xd6e8feb86659fd93ULL;
  if(i<4){a=i==0?0:i==1?~0ULL:i==2?0x8000000000000000ULL:0x7fffffffffffffffULL;b=i&1?0:~0ULL;}
#ifdef FORCE_VALID
  unsigned selected=1,result;
#else
  unsigned selected=i&1,result;
#endif
  uint64_t left,right,before,after;
#ifdef NATIVE
  struct {volatile uint64_t before;timespec64 cell;volatile uint64_t after;} value={a^0x1020304050607080ULL,{(long)a,(long)b},b^0x8877665544332211ULL};
  timespec64 * volatile saved=&value.cell;if(!selected)saved=nullptr;timespec64 *p=saved;result=~0U;if(p)result=update_cell(p,a^b,b);left=value.cell.tv_sec;right=value.cell.tv_nsec;before=value.before;after=value.after;
#else
  uint64_t frame[38]={a,b,selected};LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));int rc=bpf_prog_test_run_opts(bpf_program__fd(program),&run);if(rc){std::fprintf(stderr,"test_run case=%u rc=%d errno=%d (%s)\n",i,rc,errno,std::strerror(errno));return 7;}result=run.retval;left=frame[22];right=frame[23];before=frame[24];after=frame[25];
#endif
  uint64_t expected_left=a,expected_right=b;unsigned expected_result=~0U;
  if(selected){unsigned char bytes[8];std::memcpy(bytes,&a,8);bytes[0]=(unsigned char)(a^b);bytes[2]=(unsigned char)b;bytes[3]=(unsigned char)(b>>8);std::memcpy(&expected_left,bytes,8);expected_right=b+b;expected_result=unsigned(expected_left^expected_right);}
  if(result!=expected_result||left!=expected_left||right!=expected_right||before!=(a^0x1020304050607080ULL)||after!=(b^0x8877665544332211ULL))return 8;
  std::printf("%u,%llu,%llu,%u,%u,%llu,%llu,%llu,%llu\n",i,(unsigned long long)a,(unsigned long long)b,selected,result,(unsigned long long)left,(unsigned long long)right,(unsigned long long)before,(unsigned long long)after);
 }
#ifndef NATIVE
 bpf_object__close(object);
#endif
 return 0;
}
