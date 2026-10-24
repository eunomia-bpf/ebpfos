/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_NATIVE_BTF_H
#define RT_NATIVE_BTF_H
// Both native entry and object linkers resolve a loaded module's split BTF.
static btf *rt_module_btf(const std::string &module,btf *base,int &descriptor){
 __u32 id=0;
 while(!bpf_btf_get_next_id(id,&id)){
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  char name[256]{};bpf_btf_info info{};__u32 size=sizeof(info);
  info.name=(__u64)(uintptr_t)name;info.name_len=sizeof(name);
  int error=bpf_obj_get_info_by_fd(fd,&info,&size);
  if(!error&&info.kernel_btf&&module==name){
   auto *types=btf__load_from_kernel_by_id_split(id,base);
   if(libbpf_get_error(types)){close(fd);throw std::runtime_error("read module BTF: "+module);}
   descriptor=fd;return types;
  }
  close(fd);
 }
 throw std::runtime_error("kernel module BTF unavailable: "+module);
}
#endif
