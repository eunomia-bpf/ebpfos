// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic: exercise partial preparation failures through the actual L1 API.
#include "runtime/link/host/native_policy.h"
#include "runtime/link/host/native_btf.h"
#include <iostream>
#include <array>
#include <algorithm>
static unsigned function_id(btf *types,const char *name)
{
 unsigned found=0;
 for(unsigned id=1;id<btf__type_cnt(types);++id){
  auto *type=btf__type_by_id(types,id);
  if(btf_kind(type)!=BTF_KIND_FUNC || strcmp(name,btf__name_by_offset(types,type->name_off)))continue;
  if(found)throw std::runtime_error("ambiguous function");found=id;
 }
 if(!found)throw std::runtime_error("missing function");return found;
}
int main(int argc,char **argv)
{
 if(argc!=4)return 2;
 try{
  auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
  if(libbpf_get_error(native))throw std::runtime_error("native BTF unavailable");
  int descriptor=-1;auto *module=rt_module_btf("rt_sched_versions",native,descriptor);
  const char *roots[]={"task_tick_stop","update_curr_stop","wakeup_preempt_stop"};
  std::array<ebpfos_native_function_link,3> entries;
  for(unsigned i=0;i<3;++i){auto target=function_id(module,argv[i+1]);entries[i]={function_id(native,roots[i]),target,target};}
  RtNativePolicy policy("/native-manager.o");
  std::cout<<"case,count,errno,descriptor\n";
  auto refused=[&](const char *name,unsigned count,int expected){
   policy.request.btf_fd=descriptor;policy.request.count=count;policy.request.descriptor=-1;
   int error=policy.call(6);
   std::cout<<name<<','<<count<<','<<error<<','<<policy.request.descriptor<<'\n';
   if(error!=expected || policy.request.descriptor!=-1)throw std::runtime_error("invalid journal was published");
  };
  for(unsigned i=0;i<RT_NATIVE_CAPACITY;++i)policy.request.entries[i]=entries[0];
  refused("duplicate_after_valid_entry",RT_NATIVE_CAPACITY,-EINVAL);
  std::copy(entries.begin(),entries.end(),policy.request.entries);
  policy.request.entries[1].native_function=0;
  refused("invalid_id_after_valid_entry",3,-EINVAL);
  std::copy(entries.begin(),entries.end(),policy.request.entries);
  policy.request.entries[1].first_function=entries[0].first_function;
  refused("wrong_prototype_after_valid_entry",3,-EPROTOTYPE);
  close(descriptor);btf__free(module);btf__free(native);return 0;
 }catch(const std::exception &error){std::cerr<<error.what()<<'\n';return 1;}
}
