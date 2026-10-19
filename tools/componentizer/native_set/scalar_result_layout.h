// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/BinaryFormat/Dwarf.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Module.h>
#include <set>
namespace ebpfos::native_set {
using namespace llvm;
inline llvm::DIType *scalarResultUnqualified(DIType *type) {
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !derived->getAnnotations().empty() ||
        (derived->getTag() != dwarf::DW_TAG_typedef &&
         derived->getTag() != dwarf::DW_TAG_const_type &&
         derived->getTag() != dwarf::DW_TAG_volatile_type)) return nullptr;
    type = derived->getBaseType();
  }
  return type;
}
inline bool scalarResultInteger(DIType *source, Type *physical) {
  auto *basic = dyn_cast_or_null<DIBasicType>(scalarResultUnqualified(source));
  return basic && physical->isIntegerTy(basic->getSizeInBits()) &&
      (basic->getEncoding() == dwarf::DW_ATE_signed ||
       basic->getEncoding() == dwarf::DW_ATE_unsigned ||
       basic->getEncoding() == dwarf::DW_ATE_signed_char ||
       basic->getEncoding() == dwarf::DW_ATE_unsigned_char);
}
inline llvm::DICompositeType *scalarResultRecord(DIType *source, Type *physical,
                                     const DataLayout &layout) {
  auto *record = dyn_cast_or_null<DICompositeType>(scalarResultUnqualified(source));
  auto *storage = dyn_cast<StructType>(physical);
  if (!record || record->isForwardDecl() || !record->getAnnotations().empty() ||
      record->getTag() != dwarf::DW_TAG_structure_type || record->getSizeInBits() != 128 ||
      !storage || storage->isOpaque() || storage->isPacked() || storage->getNumElements() != 2 ||
      layout.getTypeAllocSize(storage) != 16 || record->getElements().size() != 2) return nullptr;
  for (unsigned i = 0; i < 2; ++i) {
    auto *member = dyn_cast<DIDerivedType>(record->getElements()[i]);
    if (!member || member->getTag() != dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() ||
        member->getOffsetInBits() != i * 64 || member->getSizeInBits() != 64 ||
        !storage->getElementType(i)->isIntegerTy(64) ||
        !scalarResultInteger(member->getBaseType(), storage->getElementType(i))) return nullptr;
  }
  return record;
}

}
