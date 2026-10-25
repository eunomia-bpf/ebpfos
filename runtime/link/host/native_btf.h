/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_NATIVE_BTF_H
#define RT_NATIVE_BTF_H
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
/* Native entry, task and object linkers share loaded-module BTF lookup. */
static inline struct btf *rt_module_btf_open(const char *module,struct btf *base,int *descriptor){
 __u32 id=0;
 while(!bpf_btf_get_next_id(id,&id)){
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  char name[256]={};struct bpf_btf_info info={};__u32 size=sizeof(info);
  info.name=(__u64)(uintptr_t)name;info.name_len=sizeof(name);
  int error=bpf_obj_get_info_by_fd(fd,&info,&size);
  if(!error&&info.kernel_btf&&!strcmp(module,name)){
   struct btf *types=btf__load_from_kernel_by_id_split(id,base);
   long failure=libbpf_get_error(types);
   if(!types||failure){close(fd);errno=failure?-failure:EINVAL;return NULL;}
   *descriptor=fd;return types;
  }
  close(fd);
 }
 errno=ENOENT;return NULL;
}
#ifdef __cplusplus
#include <stdexcept>
#include <string>
static btf *rt_module_btf(const std::string &module,btf *base,int &descriptor){
 auto *types=rt_module_btf_open(module.c_str(),base,&descriptor);
 if(!types)throw std::runtime_error("kernel module BTF unavailable: "+module);
 return types;
}
#endif
#endif
