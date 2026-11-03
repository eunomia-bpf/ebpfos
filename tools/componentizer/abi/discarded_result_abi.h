// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include <set>

namespace ebpfos {
// IPO can drop an integer result when every caller ignores it. Retain the
// actual C prototype; an original void prototype supplies no such evidence.
inline llvm::DISubroutineType *discardedScalarResultPrototype(llvm::Function &function) {
  using namespace llvm;
  if (!function.getReturnType()->isVoidTy()) return nullptr;
  auto *saved = function.getMetadata("ebpfos.source.value-abi");
  auto *scope = function.getSubprogram();
  auto *signature = saved && saved->getNumOperands() == 1 ?
      dyn_cast<DISubroutineType>(saved->getOperand(0)) : scope ? scope->getType() : nullptr;
  if (!signature || signature->getTypeArray().size() != function.arg_size() + 1) return nullptr;
  auto *type = dyn_cast_or_null<DIType>(signature->getTypeArray()[0]);
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    unsigned tag = derived->getTag();
    if (!seen.insert(type).second || !derived->getAnnotations().empty() ||
        (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
         tag != dwarf::DW_TAG_volatile_type)) return nullptr;
    type = derived->getBaseType();
  }
  auto *basic = dyn_cast_or_null<DIBasicType>(type);
  if (!basic || !basic->getSizeInBits() || basic->getSizeInBits() > 64) return nullptr;
  unsigned encoding = basic->getEncoding();
  return encoding == dwarf::DW_ATE_signed || encoding == dwarf::DW_ATE_unsigned ||
      encoding == dwarf::DW_ATE_signed_char || encoding == dwarf::DW_ATE_unsigned_char ||
      encoding == dwarf::DW_ATE_boolean ? signature : nullptr;
}

// An ignored ordinary pointer result also needs its C return register, but
// supplies no pointer value, provenance or lifetime to the compiled caller.
inline llvm::DISubroutineType *discardedPointerResultPrototype(llvm::Function &function) {
  using namespace llvm;
  if (!function.getReturnType()->isVoidTy()) return nullptr;
  auto *saved = function.getMetadata("ebpfos.source.value-abi");
  auto *scope = function.getSubprogram();
  auto *signature = saved && saved->getNumOperands() == 1 ?
      dyn_cast<DISubroutineType>(saved->getOperand(0)) : scope ? scope->getType() : nullptr;
  if (!signature || signature->getTypeArray().size() != function.arg_size() + 1) return nullptr;
  auto *type = dyn_cast_or_null<DIType>(signature->getTypeArray()[0]);
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !derived->getAnnotations().empty()) return nullptr;
    unsigned tag = derived->getTag();
    if (tag == dwarf::DW_TAG_pointer_type)
      return derived->getSizeInBits() == function.getParent()->getDataLayout().getPointerSizeInBits() &&
          !derived->getDWARFAddressSpace().value_or(0) ? signature : nullptr;
    if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
        tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) return nullptr;
    type = derived->getBaseType();
  }
  return nullptr;
}
inline llvm::DISubroutineType *discardedRegisterResultPrototype(llvm::Function &function) {
  if (auto *signature = discardedScalarResultPrototype(function)) return signature;
  return discardedPointerResultPrototype(function);
}
}
