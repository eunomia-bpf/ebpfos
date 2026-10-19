// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scalar_result_layout.h"
#include <cstdint>

namespace ebpfos::native_set {
// An input record supplies integer bits, never a reachable object capability.
// Keep complete source sizes and reject qualifiers/tags with extra duties.
inline uint64_t scalarInputStorage(llvm::DIType *type, std::set<llvm::DIType *> &active) {
  using namespace llvm;
  if (!type || !active.insert(type).second) return false;
  auto done = [&](uint64_t bits) { active.erase(type); return bits; };
  if (auto *alias = dyn_cast<DIDerivedType>(type)) {
    auto tag = alias->getTag();
    if (!alias->getAnnotations().empty() ||
        (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
         tag != dwarf::DW_TAG_restrict_type)) return done(false);
    return done(scalarInputStorage(alias->getBaseType(), active));
  }
  if (auto *basic = dyn_cast<DIBasicType>(type)) {
    auto bits = basic->getSizeInBits();
    bool valid=(bits == 8 || bits == 16 || bits == 32 || bits == 64) &&
        (basic->getEncoding() == dwarf::DW_ATE_signed ||
         basic->getEncoding() == dwarf::DW_ATE_unsigned ||
         basic->getEncoding() == dwarf::DW_ATE_signed_char ||
         basic->getEncoding() == dwarf::DW_ATE_unsigned_char);
    return done(valid?bits:0);
  }
  auto *record = dyn_cast<DICompositeType>(type);
  if (!record || record->getTag() != dwarf::DW_TAG_structure_type ||
      record->isForwardDecl() || !record->getAnnotations().empty() ||
      !record->getSizeInBits() || record->getSizeInBits() % 8 ||
      record->getSizeInBits() / 8 > UINT32_MAX || record->getElements().empty()) return done(false);
  uint64_t end = 0;
  for (auto *node : record->getElements()) {
    auto *field = dyn_cast<DIDerivedType>(node);
    if (!field || field->getTag() != dwarf::DW_TAG_member || field->isStaticMember() ||
        !field->getAnnotations().empty() || !field->getBaseType() || !field->getSizeInBits() ||
        field->getOffsetInBits() < end || field->getOffsetInBits() > record->getSizeInBits() ||
        field->getSizeInBits() > record->getSizeInBits() - field->getOffsetInBits()) return done(false);
    uint64_t storage=scalarInputStorage(field->getBaseType(),active);
    if (!storage || (field->isBitField() ? field->getSizeInBits() > storage :
        field->getSizeInBits() != storage)) return done(false);
    end = field->getOffsetInBits() + field->getSizeInBits();
  }
  return done(record->getSizeInBits());
}
inline uint64_t scalarInputBytes(llvm::DIType *source) {
  using namespace llvm;
  std::set<DIType *> seen;
  auto *type = source;
  while (auto *alias = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !alias->getAnnotations().empty()) return 0;
    auto tag = alias->getTag();
    if (tag == dwarf::DW_TAG_pointer_type) {
      if (alias->getSizeInBits() != 64 || alias->getDWARFAddressSpace()) return 0;
      auto *storage = alias->getBaseType();
      return storage?scalarInputStorage(storage,seen)/8:0;
    }
    if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
        tag != dwarf::DW_TAG_restrict_type) return 0;
    type = alias->getBaseType();
  }
  return 0;
}
}
