// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <cstdarg>
#ifdef NATIVE
extern "C" uint64_t merge_read(void *,void *,uint64_t);
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
static const char *loadLog;
static int prepare(bpf_program *,bpf_prog_load_opts *options,long) {
 std::ofstream("/output/fixture.btf-log")<<loadLog;
 options->prog_flags|=BPF_F_SLEEPABLE;return 0;
}
static int diagnostic(enum libbpf_print_level,const char *format,va_list args) {
 return std::vfprintf(stderr,format,args);
}
#endif
int main(int argc,char **argv) {
#ifdef NATIVE
 if(argc!=3)return 2;unsigned offset=std::strtoul(argv[1],nullptr,0),size=std::strtoul(argv[2],nullptr,0);
 if(offset>size || size-offset<4)return 3;
 std::vector<unsigned char> area[4];
 for(unsigned i=0;i<4;++i){area[i].resize(size);std::memcpy(area[i].data()+offset,&i,4);}
#else
 if(argc!=2)return 2;
 libbpf_set_print(diagnostic);
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);
 if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 3;
 std::vector<char> log(8<<20);LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 loadLog=log.data();
 auto *object=bpf_object__open_file(argv[1],&open);if(!object || libbpf_get_error(object))return 4;
 int rc=bpf_object__load(object);std::ofstream("/output/fixture.verifier")<<log.data();if(rc || bpf_object__btf_fd(object)<0)return 5;
 auto *program=bpf_object__find_program_by_name(object,"cpu_entry");if(!program)return 6;
#endif
 puts("case,first_cpu,second_cpu,choice,result");
 const uint32_t cpus[]={0,1,2,3,4,255,~0U};
 for(unsigned i=0;i<3136;++i) {
  unsigned first=cpus[(i/4)%7],second=cpus[(i/28)%7];uint64_t choice=i%4;uint32_t result;
#ifdef NATIVE
  result=merge_read(first<4?area[first].data():nullptr,second<4?area[second].data():nullptr,choice);
#else
  uint64_t frame[38]={first,second,choice};LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run))return 7;
  if(frame[22]!=run.retval)return 8;result=run.retval;
#endif
  unsigned selected=(choice&2)?second:(choice&1)?first:second;
  uint32_t expected=selected<4?selected:~0U;if(result!=expected){std::fprintf(stderr,"case %u got %u expected %u\n",i,result,expected);return 9;}
  std::printf("%u,%u,%u,%llu,%u\n",i,first,second,(unsigned long long)choice,result);
 }
#ifndef NATIVE
 bpf_object__close(object);
#endif
 return 0;
}
