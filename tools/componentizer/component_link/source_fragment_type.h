// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "unit_types.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"

namespace component_link {
// A fragment names one complete scalar field, not arbitrary storage bytes.
// Reject padding, overlapping alternatives, bitfields and annotated contracts.
inline llvm::DIType *sourceFragmentField(llvm::DIType *type, uint64_t offset,
    uint64_t size, llvm::SmallPtrSetImpl<llvm::DIType *> &seen) {
  using namespace llvm;
  if (!type || !seen.insert(type).second) return nullptr;
  if (auto *derived = dyn_cast<DIDerivedType>(type)) {
    if (hasSourceTypeQualifiers(derived->getAnnotations())) return nullptr;
    unsigned tag = derived->getTag();
    if (tag == dwarf::DW_TAG_typedef || tag == dwarf::DW_TAG_const_type ||
        tag == dwarf::DW_TAG_volatile_type || tag == dwarf::DW_TAG_restrict_type)
      return sourceFragmentField(derived->getBaseType(), offset, size, seen);
  }
  auto *record = dyn_cast<DICompositeType>(type);
  if (!record) {
    bool scalar = type->getTag() == dwarf::DW_TAG_pointer_type;
    if (auto *basic = dyn_cast<DIBasicType>(type))
      scalar |= basic->getEncoding() == dwarf::DW_ATE_boolean ||
          basic->getEncoding() == dwarf::DW_ATE_signed || basic->getEncoding() == dwarf::DW_ATE_unsigned ||
          basic->getEncoding() == dwarf::DW_ATE_signed_char || basic->getEncoding() == dwarf::DW_ATE_unsigned_char;
    return scalar && !offset && type->getSizeInBits() == size ? type : nullptr;
  }
  if (record->getTag() != dwarf::DW_TAG_structure_type &&
      record->getTag() != dwarf::DW_TAG_class_type) return nullptr;
  if (record->isForwardDecl() || record->isTypePassByReference() ||
      hasSourceTypeQualifiers(record->getAnnotations()) || offset > record->getSizeInBits() ||
      size > record->getSizeInBits() - offset) return nullptr;
  DIDerivedType *selected = nullptr;
  for (DINode *node : record->getElements()) {
    auto *member = dyn_cast<DIDerivedType>(node);
    if (!member || member->getTag() != dwarf::DW_TAG_member || member->isBitField() ||
        hasSourceTypeQualifiers(member->getAnnotations())) return nullptr;
    uint64_t start = member->getOffsetInBits(), length = member->getSizeInBits();
    if (offset >= start && offset - start <= length && size <= length - (offset - start)) {
      if (selected) return nullptr;
      selected = member;
    }
  }
  return selected ? sourceFragmentField(selected->getBaseType(), offset - selected->getOffsetInBits(), size, seen) : nullptr;
}
} // namespace component_link
