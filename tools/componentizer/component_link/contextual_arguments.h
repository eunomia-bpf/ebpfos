// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Function.h"

namespace component_link {
// A source void/code pointer supplies no standalone memory extent. Do not
// fabricate one: private members retain the ordinary caller verifier state.
// This only chooses linkage; it changes no instruction, type, annotation,
// budget, address target set or cross-component interface.
inline bool hasContextualArguments(const llvm::Function &function) {
  auto *scope = function.getSubprogram();
  if (!scope || !scope->getType()) return false;
  auto signature = scope->getType()->getTypeArray();
  if (signature.size() != function.arg_size() + 1) return false;
  auto unqualified = [](llvm::DIType *type) {
    while (auto *derived = llvm::dyn_cast_or_null<llvm::DIDerivedType>(type)) {
      unsigned tag = derived->getTag();
      if (tag != llvm::dwarf::DW_TAG_typedef &&
          tag != llvm::dwarf::DW_TAG_const_type &&
          tag != llvm::dwarf::DW_TAG_volatile_type &&
          tag != llvm::dwarf::DW_TAG_restrict_type) break;
      type = derived->getBaseType();
    }
    return type;
  };
  for (const llvm::Argument &argument : function.args()) {
    if (!argument.getType()->isPointerTy() ||
        argument.getType()->getPointerAddressSpace()) continue;
    auto *pointer = llvm::dyn_cast_or_null<llvm::DIDerivedType>(unqualified(
        llvm::dyn_cast_or_null<llvm::DIType>(signature[argument.getArgNo()+1])));
    if (!pointer || pointer->getTag() != llvm::dwarf::DW_TAG_pointer_type) continue;
    auto *base = unqualified(pointer->getBaseType());
    if (!base || llvm::isa<llvm::DISubroutineType>(base)) return true;
  }
  return false;
}
} // namespace component_link
