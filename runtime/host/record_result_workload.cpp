// SPDX-License-Identifier: GPL-2.0-only
// Workload-side executor for one generated native result ABI family.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <cerrno>
struct record_family_sample { unsigned long long inputs[4],output[2];unsigned operation,next; };
extern "C" unsigned record_family_count(void);
extern "C" int record_family_expected(record_family_sample *);
static int prepare(bpf_program *,bpf_prog_load_opts *options,long) {
 options->prog_flags|=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;return 0;
}
static int quiet(libbpf_print_level,const char *,va_list){return 0;}
int main(int argc,char **argv) {
 if(argc!=3 && argc!=4)return 2;
 libbpf_prog_handler_opts handler={};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;
 int registered=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,(bpf_attach_type)0,&handler);
 if(registered<0)return 3;
 char log[262144]={};bpf_object_open_opts options={};options.sz=sizeof(options);
 options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=1;
 auto print=libbpf_set_print(quiet);
 bpf_object *negative=bpf_object__open_file(argv[2],&options);
 if(libbpf_get_error(negative))return 11;
 int rejected=bpf_object__load(negative);bpf_object__close(negative);libbpf_set_print(print);
 FILE *diagnostic=std::fopen("/output/record-family-negative.log","a");if(!diagnostic)return 12;
 std::fputs(log,diagnostic);std::fclose(diagnostic);
 if(!rejected || !std::strstr(log,"stack"))return 13;
 if(argc==4) {
  std::memset(log,0,sizeof(log));libbpf_set_print(quiet);
  bpf_object *unbounded=bpf_object__open_file(argv[3],&options);
  if(libbpf_get_error(unbounded))return 14;
  int refused=bpf_object__load(unbounded);bpf_object__close(unbounded);libbpf_set_print(print);
  diagnostic=std::fopen("/output/record-family-domain-negative.log","a");if(!diagnostic)return 15;
  std::fputs(log,diagnostic);std::fclose(diagnostic);
  if(!refused || !std::strstr(log,"scalar exceeds declared maximum"))return 16;
 }
 bpf_object *object=bpf_object__open_file(argv[1],nullptr);
 if(libbpf_get_error(object)||bpf_object__load(object))return 4;
 auto *program=bpf_object__find_program_by_name(object,"compare_records");
 int map=bpf_object__find_map_fd_by_name(object,"samples");unsigned key=0,pairs=0;
 unsigned long long state=0x123456789abcdefULL;
 for(unsigned i=0;i<4096;++i)for(unsigned operation=0;operation<record_family_count();++operation) {
  record_family_sample sample={},expected={};sample.operation=operation;
  for(auto &word:sample.inputs){state^=state<<13;state^=state>>7;state^=state<<17;word=state;}
  expected=sample;if(record_family_expected(&expected))return 5;
  bpf_test_run_opts run={};run.sz=sizeof(run);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run)||run.retval)return 7;
  if(bpf_map_lookup_elem(map,&key,&sample))return 8;
  if(sample.operation!=operation || std::memcmp(sample.inputs,expected.inputs,sizeof(sample.inputs)) ||
     sample.output[0]!=expected.output[0]||sample.output[1]!=expected.output[1])return 9;
  ++pairs;
 }
 FILE *out=std::fopen("/output/record-family.csv","a");if(!out)return 10;
 std::fprintf(out,"%u,%u,0\n",record_family_count(),pairs);std::fclose(out);
 bpf_object__close(object);libbpf_unregister_prog_handler(registered);
 std::printf("scalar-record-family,%u,%u,0-different\n",record_family_count(),pairs);return 0;
}
