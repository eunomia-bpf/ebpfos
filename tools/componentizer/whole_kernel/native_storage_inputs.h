// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../native_set/static_data_identity.h"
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
inline llvm::SmallVector<NativeStorageInput,4> nativeStorageVariables(
    BTF &image,const native_set::StaticDataIdentities *identities=nullptr) {
  llvm::SmallVector<NativeStorageInput,4> result,local;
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
    if(!variable || !btf_is_var(variable))continue;
    bool fileLocal=btf_var(variable)->linkage==BTF_VAR_STATIC;
    if(!fileLocal && btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED)continue;
    auto type=variable->type;bool qualified=false;
    while(auto *next=image.type(type)) {
      if(btf_is_const(next) || btf_is_type_tag(next)){qualified=true;break;}
      if(!btf_is_typedef(next) && !btf_is_volatile(next) && !btf_is_restrict(next))break;
      type=next->type;
    }
    auto *record=image.type(type);auto bytes=btf__resolve_size(image.data,type);
    if(qualified || !record || (!btf_is_struct(record) && !btf_is_array(record)) ||
        bytes<=0 || uint64_t(bytes)>UINT32_MAX)continue;
    auto name=image.name(id);auto names=image.find(BTF_KIND_VAR,name);
    if(name.empty() || names.size()!=1)continue;
    bool perCpu=cpu && cpuAreaOffset(image,*cpu,name,variable->type).has_value();
    if(!perCpu && !permanent.count(id))continue;
    if(fileLocal && (!identities || !identities->contains(name,bytes)))continue;
    (fileLocal ? local : result).push_back({name,id,variable->type,unsigned(bytes),perCpu});
  }
  // Retain every existing public-object choice before adding private ones.
  result.append(local.begin(),local.end());return result;
}
inline llvm::SmallVector<NativeStorageInput,4> nativeStorageInputs(
    BTF &image,unsigned target,const native_set::StaticDataIdentities *identities=nullptr) {
  llvm::SmallVector<NativeStorageInput,4> result;
  target=image.strip(target,false);auto *record=image.type(target);
  if(!record || !btf_is_struct(record) || !record->size)return result;
  for(auto input:nativeStorageVariables(image,identities))
    if(image.strip(input.type,false)==target)result.push_back(std::move(input));
  return result;
}
struct NativeStorageMember { NativeStorageInput storage; unsigned offset; };
// An embedded record is part of its containing allocation. Follow only
// exact byte-aligned, in-bounds structure members and nonempty array element
// zero. No pointer load, active-union assumption or lifetime is synthesized.
inline std::optional<unsigned> nativeStorageMemberOffset(
    BTF &image,unsigned start,unsigned target) {
  struct Node { unsigned type,offset; };
  llvm::SmallVector<Node,16> pending{{start,0}};std::set<unsigned> seen;
  for(unsigned next=0;next<pending.size();++next) {
    auto node=pending[next];unsigned id=node.type;
    while(auto *type=image.type(id)) {
      if(!btf_is_typedef(type) && !btf_is_volatile(type) && !btf_is_restrict(type))break;
      id=type->type;
    }
    if(!seen.insert(id).second)continue;
    auto *type=image.type(id);auto bytes=btf__resolve_size(image.data,id);
    if(!type || bytes<=0)continue;
    if(id==target)return node.offset;
    if(btf_is_array(type)) {
      auto *array=btf_array(type);auto size=btf__resolve_size(image.data,array->type);
      if(array->nelems && size>0 && uint64_t(size)*array->nelems==uint64_t(bytes))
        pending.push_back({array->type,node.offset});
    } else if(btf_is_struct(type)) {
      for(unsigned i=0;i<btf_vlen(type);++i) {
        auto member=btf_members(type)[i];unsigned bits=btf_member_bit_offset(type,i);
        auto size=btf__resolve_size(image.data,member.type);
        if(btf_member_bitfield_size(type,i) || bits%8 || size<=0 || bits/8>uint64_t(bytes) ||
            uint64_t(size)>uint64_t(bytes)-bits/8 || bits/8>UINT32_MAX-node.offset)continue;
        pending.push_back({member.type,node.offset+bits/8});
      }
    }
  }
  return {};
}
inline llvm::SmallVector<NativeStorageMember,4> nativeStorageMembers(
    BTF &image,unsigned target,const native_set::StaticDataIdentities *identities=nullptr) {
  llvm::SmallVector<NativeStorageMember,4> result;
  auto *record=image.type(target);if(!record || !btf_is_struct(record) || !record->size)return result;
  for(auto input:nativeStorageVariables(image,identities)) {
    if(image.strip(input.type,false)==target)continue;
    if(auto offset=nativeStorageMemberOffset(image,input.type,target))
      result.push_back({std::move(input),*offset});
  }
  return result;
}
} // namespace ebpfos
