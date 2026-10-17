// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/DebugProgramInstruction.h"
#include "writable_scalar_arguments.h"

namespace ebpfos {
// Shared source identity policy for early scalar packing and the late
// post-dispatch code-address register ABI. Neither supplies memory authority.
inline bool codeValueSourceArgument(llvm::Argument &argument) {
  using namespace llvm;
  auto unqualified=[](DIType *type) {
    SmallPtrSet<DIType *,8> seen;
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!seen.insert(type).second || !derived->getAnnotations().empty())return (DIType *)nullptr;
      auto tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  DIType *source = scalarArgumentSource(argument, true);
  if (argument.getParent()->isDeclaration()) {
    auto *scope = argument.getParent()->getSubprogram();
    if (!scope || !scope->getType()) return false;
    auto signature = scope->getType()->getTypeArray();
    if (signature.size() != argument.getParent()->arg_size() + 1) return false;
    source = dyn_cast_or_null<DIType>(signature[argument.getArgNo() + 1]);
  }
  auto *pointer=dyn_cast_or_null<DIDerivedType>(unqualified(source));
  return pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
      pointer->getSizeInBits()==64 && !pointer->getDWARFAddressSpace() &&
      isa_and_nonnull<DISubroutineType>(unqualified(pointer->getBaseType()));
}
} // namespace ebpfos
