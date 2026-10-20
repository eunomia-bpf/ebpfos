// SPDX-License-Identifier: GPL-2.0-only
// KVM test driver, not an OS runtime.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include "fixture.h"
extern "C" int native_sha_entry(const rt_sha_request *);
extern "C" rt_sha_state native_sha_owned;
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 bool compiled=!strcmp(argv[1],"compiled");
 if(!compiled && strcmp(argv[1],"native"))return 2;
 bpf_object *object=nullptr;int entry=-1,state=-1;
 if(compiled) {
  static char log[16<<20];bpf_object_open_opts options={};options.sz=sizeof(options);
  options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=2;
  object=bpf_object__open_file("/component.o",&options);
  if(libbpf_get_error(object))return 3;
  int rc=bpf_object__load(object);
  std::ofstream("/output/verifier.log")<<log;
  std::ofstream("/output/admission.csv")<<"error\n"<<rc<<'\n';
  if(rc)return 4;
  auto *program=bpf_object__find_program_by_name(object,"rt_sha_entry");
  if(!program)return 5;entry=bpf_program__fd(program);
  bpf_map *map;bpf_object__for_each_map(map,object)
   if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(rt_sha_state))state=bpf_map__fd(map);
  if(state<0)return 6;
  bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_prog_get_info_by_fd(entry,&info,&size))return 7;
  std::ofstream("/output/program.csv")<<"instructions,jit_bytes,functions\n"
   <<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.nr_jited_func_lens<<'\n';
 }
 printf("call,algorithm,seed,result,state_bytes\n");
 for(unsigned i=0;i<4096;++i) {
  rt_sha_request request={i%3,i*31337U};rt_sha_state result={};int rc;
  if(compiled) {
   bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
   if(bpf_prog_test_run_opts(entry,&run)){fprintf(stderr,"run errno=%d\n",errno);return 8;}
   rc=(int)run.retval;unsigned key=0;if(bpf_map_lookup_elem(state,&key,&result))return 9;
  } else {rc=native_sha_entry(&request);result=native_sha_owned;}
  if(rc!=(request.algorithm==2?-22:0))return 10;
  printf("%u,%u,%u,%d,",i,request.algorithm,request.seed,rc);
  for(unsigned char byte:reinterpret_cast<unsigned char (&)[sizeof(result)]>(result))printf("%02x",byte);
  putchar('\n');
 }
 if(object)bpf_object__close(object);
 return 0;
}
