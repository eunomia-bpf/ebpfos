// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../idioms/percpu_area_types.h"
#include "llvm/ADT/SmallVector.h"
#include <set>

namespace ebpfos {
struct NativeStorageInput {
  std::string name;
  unsigned variable=0, type=0, bytes=0;
  bool perCpu=false;
};
// A load-test caller may borrow an actual, permanently allocated kernel
// object. A byte-map allocation never establishes this object identity.
// Select only complete mutable globals or original-layout CPU-area members;
// pointer cells, init/exit allocations and duplicate names supply no input.
inline llvm::SmallVector<NativeStorageInput,4> nativeStorageInputs(
    BTF &image,unsigned target) {
  llvm::SmallVector<NativeStorageInput,4> result;
  target=image.strip(target,false);
  auto *record=image.type(target);
  if(!record || !btf_is_struct(record) || !record->size)return result;
  std::set<unsigned> permanent;
  for(unsigned id=1;id<btf__type_cnt(image.data);++id) {
    auto *section=image.type(id);if(!section || !btf_is_datasec(section))continue;
    auto sectionName=image.name(id);llvm::StringRef name(sectionName);
    if((!name.starts_with(".data") && !name.starts_with(".bss") &&
        !name.starts_with(".sdata") && !name.starts_with(".sbss")) ||
        name.contains("percpu") || name.contains("ro_after_init"))continue;
    for(unsigned n=0;n<btf_vlen(section);++n)
      permanent.insert(btf_var_secinfos(section)[n].type);
  }
  auto cpu=cpuAreaView(image);
  for(unsigned id=1;id<btf__type_cnt(image.data);++id) {
    auto *variable=image.type(id);
    if(!variable || !btf_is_var(variable) ||
        btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED)continue;
    auto type=variable->type;bool qualified=false;
    while(auto *next=image.type(type)) {
      if(btf_is_const(next) || btf_is_type_tag(next)){qualified=true;break;}
      if(!btf_is_typedef(next) && !btf_is_volatile(next) && !btf_is_restrict(next))break;
      type=next->type;
    }
    if(qualified || type!=target)continue;
    auto name=image.name(id);auto names=image.find(BTF_KIND_VAR,name);
    if(name.empty() || names.size()!=1)continue;
    bool perCpu=cpu && cpuAreaOffset(image,*cpu,name,variable->type).has_value();
    if(!perCpu && !permanent.count(id))continue;
    result.push_back({name,id,variable->type,record->size,perCpu});
  }
  return result;
}
} // namespace ebpfos
