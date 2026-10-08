// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/ADT/SmallPtrSet.h"

namespace ebpfos {
// These source types can describe a read graph, but supply no address trust
// or object extent. Preserve explicit annotations, including inner pointers.
inline bool readonlySourcePointee(llvm::DIType *type) {
  llvm::SmallPtrSet<llvm::DIType *,16> seen;
  while (type) {
    if (!seen.insert(type).second)return false;
    if (auto *derived=llvm::dyn_cast<llvm::DIDerivedType>(type)) {
      if (!derived->getAnnotations().empty())return false;
      switch (derived->getTag()) {
      case llvm::dwarf::DW_TAG_pointer_type:
        if (derived->getSizeInBits()!=64)return false;
        [[fallthrough]];
      case llvm::dwarf::DW_TAG_typedef:
      case llvm::dwarf::DW_TAG_const_type:
      case llvm::dwarf::DW_TAG_volatile_type:
      case llvm::dwarf::DW_TAG_restrict_type:
        type=derived->getBaseType();continue;
      default:return false;
      }
    }
    if (auto *basic=llvm::dyn_cast<llvm::DIBasicType>(type))
      return basic->getEncoding()!=llvm::dwarf::DW_ATE_float &&
             basic->getEncoding()!=llvm::dwarf::DW_ATE_complex_float;
    auto *record=llvm::dyn_cast<llvm::DICompositeType>(type);
    if (!record || !record->getAnnotations().empty())return false;
    if (record->getTag()==llvm::dwarf::DW_TAG_array_type) {
      type=record->getBaseType();continue;
    }
    return record->getTag()==llvm::dwarf::DW_TAG_structure_type ||
           record->getTag()==llvm::dwarf::DW_TAG_class_type ||
           record->getTag()==llvm::dwarf::DW_TAG_union_type ||
           record->getTag()==llvm::dwarf::DW_TAG_enumeration_type;
  }
  return true; // void
}
}
