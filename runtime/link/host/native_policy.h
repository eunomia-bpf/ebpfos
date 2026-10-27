/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <time.h>
#include <linux/ebpfos.h>
#include <cerrno>
#include <atomic>
#include <cstddef>
#include <cstring>
#include <stdexcept>
#include <string>
#include "../include/native_entries.h"
#include "retirement_wait.h"
struct RtNativePolicy {
 bpf_object *object=nullptr;int program=-1,map=-1;rt_native_request request{};
 unsigned retirement_attempts=0;
 unsigned long long manager_calls=0,request_bytes=0,response_bytes=0;
#ifdef RT_NATIVE_MAPPED_CONTROL
 rt_native_request *mapped=nullptr;size_t mapped_size=0;
#endif
 explicit RtNativePolicy(const char *path){
  object=bpf_object__open_file(path,nullptr);
  if(libbpf_get_error(object))throw std::runtime_error("open native manager");
  auto *p=bpf_object__find_program_by_name(object,"manage");
  if(!p)throw std::runtime_error("missing native manager");
  bpf_program__set_flags(p,BPF_F_SLEEPABLE);
  if(bpf_object__load(object))throw std::runtime_error("load native manager");
  program=bpf_program__fd(p);map=bpf_object__find_map_fd_by_name(object,"requests");
#ifdef RT_NATIVE_MAPPED_CONTROL
  size_t page=size_t(sysconf(_SC_PAGESIZE));
  mapped_size=(sizeof(request)+page-1)/page*page;
  void *memory=mmap(nullptr,mapped_size,PROT_READ|PROT_WRITE,MAP_SHARED,map,0);
  if(memory==MAP_FAILED){int error=errno;bpf_object__close(object);object=nullptr;throw std::runtime_error("mmap native request: "+std::to_string(error));}
  mapped=static_cast<rt_native_request *>(memory);
#endif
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
#ifdef RT_NATIVE_MAPPED_CONTROL
  // These operations use only the scalar header. Preparation, append and
  // native-view requests still transfer the complete current entry array.
  size_t bytes=(operation==1||operation==2||operation==3||operation==8)?
   offsetof(rt_native_request,entries):sizeof(request);
  memcpy(mapped,&request,bytes);request_bytes+=bytes;
  std::atomic_signal_fence(std::memory_order_release);
#else
  unsigned key=0;
  if(bpf_map_update_elem(map,&key,&request,BPF_ANY))return -errno;
  request_bytes+=sizeof(request);
#endif
  LIBBPF_OPTS(bpf_test_run_opts,options);
  if(bpf_prog_test_run_opts(program,&options))return -errno;
  if(options.retval)return -EIO;
#ifdef RT_NATIVE_MAPPED_CONTROL
  std::atomic_signal_fence(std::memory_order_acquire);
  memcpy(&request,mapped,bytes);response_bytes+=bytes;
#else
  if(bpf_map_lookup_elem(map,&key,&request))return -errno;
  response_bytes+=sizeof(request);
#endif
  ++manager_calls;
  return request.result;
 }
 ~RtNativePolicy(){if(object){if(request.descriptor>=0)call(2);
#ifdef RT_NATIVE_MAPPED_CONTROL
  if(mapped)munmap(mapped,mapped_size);
#endif
  bpf_object__close(object);}}
};
