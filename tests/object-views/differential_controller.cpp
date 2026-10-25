// SPDX-License-Identifier: GPL-2.0-only
// Test the captured differential consumer with original-source load authority.
// The shared reader produces both reports from the same original IR. This
// adapter adds no field analysis and is not the production admission path.
#include "../../runtime/link/host/source_compatibility.h"
#include "../../tools/componentizer/effects/field_authority.h"

namespace ebpfos::effects {
inline std::vector<ebpfos_named_field_access> testOriginalFieldAuthority(
 const llvm::json::Value &source,const btf *types,unsigned function,const char *compiled) {
 auto *object=source.getAsObject();
 if(object && object->getInteger("format")==2) {
  auto *native=btf__type_by_id(types,function);
  if(!native || !btf_is_func(native))throw std::runtime_error("original function type missing");
  auto name=btf__name_by_offset(types,native->name_off);
  auto original=RtSourceCompatibility::read(std::string("/original-fields-")+name+".json");
  return originalFieldAuthority(original,types,function,compiled);
 }
 return originalFieldAuthority(source,types,function,compiled);
}
}

// Use the existing controller for source checks, verification and publication.
// Only its original-report transport is replaced in this test executable.
#define originalFieldAuthority testOriginalFieldAuthority
#include "../../runtime/link/host/object_link.cpp"
#undef originalFieldAuthority
