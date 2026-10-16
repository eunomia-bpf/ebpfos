// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "cpu_instance_nulls.h"
#include "data_descriptions.h"
#include "static_data_identity.h"
#include "../btf_object_layout.h"

namespace ebpfos::native_set {
// The early storage pass and late reconciliation must use the same proof.
// Late source checks can establish the non-NULL edge that was absent before
// read/loop lowering. Recheck storage here; a retained annotation is no proof
// of the actual offset allocation or its immutability.
template<class StorageMatches>
unsigned reuseBoundCpuInstanceNullComparisons(llvm::Module &module,
    ebpfos::ImageTypes &types,const char *imagePath,StorageMatches storageMatches) {
  using namespace llvm;
  auto *offsets=module.getGlobalVariable("__per_cpu_offset",true);
  if(!offsets || offsets->getSection()!=".ksyms" || offsets->hasInitializer() ||
      offsets->getAddressSpace() || offsets->isThreadLocal())return 0;
  auto ids=types.image.find(BTF_KIND_VAR,"__per_cpu_offset");
  if(ids.size()!=1)return 0;
  auto *variable=types.image.type(ids.front());
  unsigned storage=variable->type,value=globalStorageValue(types.image.data,storage);
  if(!value)value=storage;
  auto *array=types.image.type(types.image.strip(value));
  auto bytes=btf__resolve_size(types.image.data,storage);
  auto allocated=persistentGlobalVariables(types);
  SmallVector<DIGlobalVariableExpression *,2> source;
  ebpfos::sourceGlobalDebug(*offsets,source);
  bool matches=!source.empty();
  for(auto *description:source)
    matches &= description->getExpression()->getNumElements()==0 &&
        ebpfos::objectParameterLayout(types,storage,description->getVariable()->getType());
  if(!allocated.contains(variable) || types.declarationTags.count(ids.front()) ||
      !array || !btf_is_array(array) || bytes<=0 || !matches ||
      !storageMatches(offsets->getValueType(),storage))return 0;
  bool immutable=false;
  for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *section=types.image.type(id);
    if(!btf_is_datasec(section) ||
        !StringRef(types.image.name(id)).contains("ro_after_init"))continue;
    for(unsigned i=0;i<btf_vlen(section);++i)
      immutable |= types.image.type(btf_var_secinfos(section)[i].type)==variable;
  }
  if(!immutable) {
    StaticDataIdentities locals(imagePath);
    immutable=locals.readonlyAfterInit("__per_cpu_offset",bytes);
  }
  if(!immutable)return 0;
  return reuseCpuInstanceNullComparisons(module,types.image,*offsets,
      btf_array(array)->nelems);
}
} // namespace ebpfos::native_set
