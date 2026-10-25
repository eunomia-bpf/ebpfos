// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_scalar_arguments.h"
#include "pointer_representation_stores.h"
#include "llvm/Analysis/ValueTracking.h"

namespace ebpfos {
inline uint64_t integerObservationWidth(llvm::DIType *type) {
  using namespace llvm;
  SmallPtrSet<DIType *,8> seen;
  while (auto *alias=dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !alias->getAnnotations().empty()) return 0;
    unsigned tag=alias->getTag();
    if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
        tag!=dwarf::DW_TAG_restrict_type) break;
    type=alias->getBaseType();
  }
  return type ? type->getSizeInBits() : 0;
}
// Identify an existing integer field observation, not a writable-object
// contract. Every destination access keeps its original memory obligations.
// Do not classify padding, pointer representations, bitfields or overlapping
// alternatives as integer fields merely because the LLVM store is integer.
inline bool integerObservationField(llvm::DIType *type, uint64_t offset,
                                    uint64_t bytes,
                                    llvm::SmallPtrSetImpl<llvm::DIType *> &active) {
  using namespace llvm;
  if (!type || !active.insert(type).second) return false;
  struct Pop { SmallPtrSetImpl<DIType *> &active; DIType *type;
    ~Pop() { active.erase(type); } } pop{active,type};
  if (auto *alias = dyn_cast<DIDerivedType>(type)) {
    unsigned tag = alias->getTag();
    return alias->getAnnotations().empty() &&
        (tag == dwarf::DW_TAG_typedef || tag == dwarf::DW_TAG_volatile_type ||
         tag == dwarf::DW_TAG_restrict_type) &&
        integerObservationField(alias->getBaseType(),offset,bytes,active);
  }
  uint64_t bits = type->getSizeInBits();
  if (!bytes || !bits || bits % 8 || offset >= bits / 8 ||
      bytes > bits / 8 - offset) return false;
  if (auto *basic = dyn_cast<DIBasicType>(type)) {
    unsigned encoding = basic->getEncoding();
    return !offset && bytes == bits / 8 &&
        (encoding == dwarf::DW_ATE_signed || encoding == dwarf::DW_ATE_unsigned ||
         encoding == dwarf::DW_ATE_signed_char || encoding == dwarf::DW_ATE_unsigned_char ||
         encoding == dwarf::DW_ATE_boolean);
  }
  auto *record = dyn_cast<DICompositeType>(type);
  if (!record || record->isForwardDecl() || !record->getAnnotations().empty()) return false;
  if (record->getTag() == dwarf::DW_TAG_enumeration_type)
    return !offset && bytes == bits / 8;
  if (record->getTag() == dwarf::DW_TAG_array_type) {
    DIType *element = record->getBaseType();
    uint64_t width = integerObservationWidth(element);
    return width && !(width % 8) &&
        integerObservationField(element,offset % (width / 8),bytes,active);
  }
  if (record->getTag() != dwarf::DW_TAG_structure_type) return false;
  uint64_t begin = offset * 8, end = (offset + bytes) * 8;
  bool found = false;
  for (DINode *node : record->getElements()) {
    auto *member = dyn_cast<DIDerivedType>(node);
    if (!member || member->getTag() != dwarf::DW_TAG_member) return false;
    if (member->isStaticMember()) continue;
    uint64_t start = member->getOffsetInBits(), size = member->getSizeInBits();
    if (!size || start > bits || size > bits - start) return false;
    if (start >= end || begin >= start + size) continue;
    if (found || member->isBitField() || !member->getAnnotations().empty() ||
        start % 8 || begin < start || end > start + size ||
        integerObservationWidth(member->getBaseType()) != size ||
        !integerObservationField(member->getBaseType(),(begin-start)/8,bytes,active))
      return false;
    found = true;
  }
  return found;
}
// Only the argument-value classifier consumes this terminal. It changes
// physical transport of observed bits, not pointer-read or writer contracts.
static inline bool integerFieldAddressObservationStore(llvm::User &user, llvm::Value &value,
                                                llvm::Use &use) {
  using namespace llvm;
  auto *store=dyn_cast<StoreInst>(&user);
  if (!store || store->isAtomic() || &use!=&store->getOperandUse(0) ||
      store->getValueOperand()!=&value || !value.getType()->isIntegerTy() ||
      value.getType()->getIntegerBitWidth()>64 ||
      store->getPointerOperand()->getType()->getPointerAddressSpace()) return false;
  const auto &layout=store->getModule()->getDataLayout(); int64_t offset=0;
  auto bytes=layout.getTypeStoreSize(value.getType());
  if (bytes.isScalable()) return false;
  // A source-described stack field consumes numeric bits too. This is only
  // the existing argument-value classifier: keep the store and all later
  // consumers, without granting a pointee, field permission or lifetime.
  if(localRepresentationStorage(*store->getPointerOperand(),bytes.getFixedValue(),
      [](DIType *type,uint64_t offset,uint64_t size) {
        SmallPtrSet<DIType *,16> active;
        return integerObservationField(type,offset,size,active);
      }))return true;
  auto *argument=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(
      store->getPointerOperand(),offset,layout));
  if (!argument || offset<0) return false;
  DIType *source=scalarArgumentSource(*argument,false,true);
  if (argument->hasByValAttr() || argument->hasInAllocaAttr() ||
      argument->hasPreallocatedAttr()) return false;
  while (auto *alias=dyn_cast_or_null<DIDerivedType>(source)) {
    unsigned tag=alias->getTag();
    if (!alias->getAnnotations().empty()) return false;
    if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
        tag!=dwarf::DW_TAG_restrict_type) break;
    source=alias->getBaseType();
  }
  auto *pointer=dyn_cast_or_null<DIDerivedType>(source);
  if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !pointer->getAnnotations().empty() || pointer->getDWARFAddressSpace() ||
      pointer->getSizeInBits()!=layout.getPointerSizeInBits(0)) return false;
  SmallPtrSet<DIType *,16> active;
  return integerObservationField(pointer->getBaseType(),uint64_t(offset),
                                 bytes.getFixedValue(),active);
}
} // namespace ebpfos
