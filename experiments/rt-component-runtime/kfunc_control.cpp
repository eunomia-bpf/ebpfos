// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include "minmax_fixture.h"
extern "C" int native_kfunc_entry(const rt_request *);
extern "C" struct rt_observation native_observation;
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 bool native=!strcmp(argv[1],"native");
 bpf_object *object=nullptr;int fd=-1,map=-1;
 std::vector<char> log(8<<20);
 if(!native){
  std::string path="/"+std::string(argv[1])+".o";
  object=bpf_object__open_file(path.c_str(),nullptr);
  if(libbpf_get_error(object))return 3;
  auto *program=bpf_object__find_program_by_name(object,"rt_kfunc_entry");
  if(!program)return 4;
  bpf_program__set_flags(program,BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT);
  bpf_program__set_log_level(program,2);
  bpf_program__set_log_buf(program,log.data(),log.size());
  bpf_map *owned;
  bpf_object__for_each_map(owned,object){
   // libbpf's optional internal-data mapping would retain a second writer
   // while L1 acquires the component's exclusive map ownership.
   if(bpf_map__is_internal(owned) &&
      bpf_map__set_map_flags(owned,bpf_map__map_flags(owned)&~BPF_F_MMAPABLE))return 10;
   if(bpf_map__set_exclusive_program(owned,program))return 10;
  }
  int error=bpf_object__load(object);
  std::ofstream(std::string(argv[1])+".verifier")<<log.data();
  printf("LOAD case=%s admitted=%d error=%d\n",argv[1],!error,error);
  if(strcmp(argv[1],"matching")){bpf_object__close(object);return error?0:5;}
  if(error)return 6;
  fd=bpf_program__fd(program);
  auto *storage=bpf_object__find_map_by_name(object,"matching.bss");
  // Linked object filenames can change the map prefix.
  bpf_map *candidate;
  if(!storage)bpf_object__for_each_map(candidate,object)
   if(strstr(bpf_map__name(candidate),".bss"))storage=candidate;
  if(!storage || bpf_map__value_size(storage)!=sizeof(struct rt_observation))return 7;
  map=bpf_map__fd(storage);
 }
 unsigned key=0,failures=0;
 printf("call,operation,time,measurement,returned,t0,v0,t1,v1,t2,v2,calls\n");
 for(unsigned i=0;i<16384;++i){
  rt_request request={i/8192,!(i%8192),97,i%8192,(i*1103515245U+12345U)%10000};
  struct rt_observation state={};unsigned returned;
  if(native){returned=native_kfunc_entry(&request);state=native_observation;}
  else {
   bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&request;options.ctx_size_in=sizeof(request);
   if(bpf_prog_test_run_opts(fd,&options) || bpf_map_lookup_elem(map,&key,&state))return 8;
   returned=options.retval;
  }
  if(returned!=state.returned || state.calls!=i+1)++failures;
  printf("%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",i,request.operation,request.time,request.measurement,returned,
   state.state.s[0].t,state.state.s[0].v,state.state.s[1].t,state.state.s[1].v,state.state.s[2].t,state.state.s[2].v,state.calls);
 }
 printf("RESULT calls=16384 failures=%u\n",failures);
 if(object)bpf_object__close(object);
 return failures?9:0;
}
