/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <time.h>
#include <linux/ebpfos.h>
#include <cerrno>
#include <stdexcept>
#include "../include/native_entries.h"
#include "retirement_wait.h"
struct RtNativePolicy {
 bpf_object *object=nullptr;int program=-1,map=-1;rt_native_request request{};
 unsigned retirement_attempts=0;
 explicit RtNativePolicy(const char *path){
  object=bpf_object__open_file(path,nullptr);
  if(libbpf_get_error(object))throw std::runtime_error("open native manager");
  auto *p=bpf_object__find_program_by_name(object,"manage");
  if(!p)throw std::runtime_error("missing native manager");
  bpf_program__set_flags(p,BPF_F_SLEEPABLE);
  if(bpf_object__load(object))throw std::runtime_error("load native manager");
  program=bpf_program__fd(p);map=bpf_object__find_map_fd_by_name(object,"requests");
 }
 int call(unsigned operation,unsigned retirement_wait_ms=0){
  request.operation=operation;
  if(operation==5){
   // The journal fd is shared with the BPF manager. Keep retirement's
   // stack audit outside the manager's JIT frame; never waive that audit.
   auto now=[](){timespec t{};clock_gettime(CLOCK_MONOTONIC,&t);return __u64(t.tv_sec)*1000000000+t.tv_nsec;};
   request.begin=now();
   request.result=rt_retirement_wait([&](){
    int result=ioctl(request.descriptor,EBPFOS_IOC_FUNCTION_ENTRIES_RETIRE,&request.generation);
    return result?-errno:0;
   },now,[](){usleep(1000);},uint64_t(retirement_wait_ms)*1000000,retirement_attempts);
   request.end=now();return request.result;
  }
  unsigned key=0;
  if(bpf_map_update_elem(map,&key,&request,BPF_ANY))return -errno;
  LIBBPF_OPTS(bpf_test_run_opts,options);
  if(bpf_prog_test_run_opts(program,&options))return -errno;
  if(options.retval)return -EIO;
  if(bpf_map_lookup_elem(map,&key,&request))return -errno;
  return request.result;
 }
 ~RtNativePolicy(){if(object){if(request.descriptor>=0)call(2);bpf_object__close(object);}}
};
