// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../component_link/parameter_debug.h"

namespace ebpfos {
inline uint64_t scalarSourceWidth(llvm::DIType *type) {
  using namespace llvm;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (derived->getTag() != dwarf::DW_TAG_typedef &&
        derived->getTag() != dwarf::DW_TAG_const_type &&
        derived->getTag() != dwarf::DW_TAG_volatile_type &&
        derived->getTag() != dwarf::DW_TAG_restrict_type) return 0;
    type = derived->getBaseType();
  }
  if (auto *basic = dyn_cast_or_null<DIBasicType>(type)) return basic->getSizeInBits();
  if (auto *record = dyn_cast_or_null<DICompositeType>(type)) {
    if (record->getTag() == dwarf::DW_TAG_enumeration_type) return record->getSizeInBits();
    // Clang can carry a complete small integer record (e.g. pgprot_t) in
    // one SSA integer. Transport those existing bits, retaining its source
    // fields in the packet. Pointer and floating payloads need other ABIs.
    SmallPtrSet<DIType *, 16> active;
    auto integerRecord = [&](auto &&self, DIType *source) -> bool {
      if (!source || !active.insert(source).second) return false;
      bool supported = false;
      if (auto *derived = dyn_cast<DIDerivedType>(source)) {
        unsigned tag = derived->getTag();
        if (derived->getAnnotations().empty() &&
            (tag == dwarf::DW_TAG_typedef || tag == dwarf::DW_TAG_const_type ||
             tag == dwarf::DW_TAG_volatile_type || tag == dwarf::DW_TAG_restrict_type ||
             (tag == dwarf::DW_TAG_member && !derived->isStaticMember())))
          supported = self(self, derived->getBaseType());
      } else if (auto *basic = dyn_cast<DIBasicType>(source)) {
        unsigned encoding = basic->getEncoding();
        supported = basic->getSizeInBits() && basic->getSizeInBits() <= 64 &&
            (encoding == dwarf::DW_ATE_boolean || encoding == dwarf::DW_ATE_signed ||
             encoding == dwarf::DW_ATE_signed_char || encoding == dwarf::DW_ATE_unsigned ||
             encoding == dwarf::DW_ATE_unsigned_char);
      } else if (auto *nested = dyn_cast<DICompositeType>(source)) {
        unsigned tag = nested->getTag();
        if (!nested->isForwardDecl() && !nested->isTypePassByReference() &&
            nested->getAnnotations().empty() && nested->getSizeInBits() &&
            nested->getSizeInBits() <= 64) {
          if (tag == dwarf::DW_TAG_enumeration_type) supported = true;
          else if (tag == dwarf::DW_TAG_array_type) supported = self(self, nested->getBaseType());
          else if (tag == dwarf::DW_TAG_structure_type || tag == dwarf::DW_TAG_union_type ||
                   tag == dwarf::DW_TAG_class_type) {
            supported = !nested->getElements().empty();
            SmallVector<std::pair<uint64_t, uint64_t>, 8> occupied;
            for (DINode *element : nested->getElements()) {
              auto *member = dyn_cast<DIDerivedType>(element);
              if (!member || member->getTag() != dwarf::DW_TAG_member ||
                  !self(self, member)) { supported = false; break; }
              uint64_t offset = member->getOffsetInBits(), size = member->getSizeInBits();
              // Padding is carried unchanged. Ordinary fields cannot overlap
              // or extend outside the word; union alternatives may overlap.
              if (!size || offset > nested->getSizeInBits() ||
                  size > nested->getSizeInBits() - offset) { supported = false; break; }
              DIType *base = member->getBaseType();
              while (auto *alias = dyn_cast<DIDerivedType>(base)) base = alias->getBaseType();
              if (!base || (member->isBitField() ? size > base->getSizeInBits()
                                                : size != base->getSizeInBits())) {
                supported = false; break;
              }
              if (tag != dwarf::DW_TAG_union_type)
                for (auto interval : occupied)
                  if (offset < interval.second && interval.first < offset + size)
                    supported = false;
              occupied.emplace_back(offset, offset + size);
            }
          }
        }
      }
      active.erase(source);
      return supported;
    };
    if (integerRecord(integerRecord, record)) return record->getSizeInBits();
  }
  return 0;
}
// A physical integer can still carry a logical record. Keep that source ABI
// on extracted callees, so the packet's field and component linking see it.
inline llvm::DISubroutineType *sourceScalarRecordABI(llvm::Function &function) {
  using namespace llvm;
  auto *scope = function.getSubprogram();
  if (!scope || !scope->getType()) return nullptr;
  auto signature = scope->getType()->getTypeArray();
  if (signature.size() != function.arg_size() + 1) return nullptr;
  bool record = false;
  for (Argument &argument : function.args()) {
    auto *source = dyn_cast_or_null<DIType>(signature[argument.getArgNo() + 1]);
    if (!::component_link::parameterTypeMatches(source, argument.getType(),
                                              function.getParent()->getDataLayout())) return nullptr;
    while (auto *alias = dyn_cast_or_null<DIDerivedType>(source)) {
      unsigned tag = alias->getTag();
      if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
          tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
      source = alias->getBaseType();
    }
    auto *aggregate = dyn_cast_or_null<DICompositeType>(source);
    if (argument.getType()->isIntegerTy() && aggregate &&
        (aggregate->getTag() == dwarf::DW_TAG_structure_type ||
         aggregate->getTag() == dwarf::DW_TAG_union_type ||
         aggregate->getTag() == dwarf::DW_TAG_class_type) && scalarSourceWidth(source)) record = true;
  }
  return record ? scope->getType() : nullptr;
}
} // namespace ebpfos
