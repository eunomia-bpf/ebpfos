// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/ADT/STLExtras.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/BinaryFormat/Dwarf.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Module.h>
#include <map>
#include <set>

namespace ebpfos {
// Equal physical records can share an LLVM name after LTO. A real source cast
// can produce the same mismatch. Neither case supplies nominal type identity
// from the GEP spelling alone; preserve independent argument/global evidence.
class SourceWriteIdentity {
  std::map<const llvm::Argument *, std::set<llvm::DICompositeType *>> arguments;
  static llvm::DIType *unqualified(llvm::DIType *type) {
    using namespace llvm;
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
      auto tag = derived->getTag();
      if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
          tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type)
        break;
      type = derived->getBaseType();
    }
    return type;
  }
  static llvm::DICompositeType *recordPointer(llvm::DIType *type) {
    using namespace llvm;
    auto *pointer = dyn_cast_or_null<DIDerivedType>(unqualified(type));
    if (!pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type) return nullptr;
    auto *record = dyn_cast_or_null<DICompositeType>(unqualified(pointer->getBaseType()));
    return record && record->getTag() == dwarf::DW_TAG_structure_type &&
        !record->isForwardDecl() && !record->getName().empty() ? record : nullptr;
  }
  static bool wholeRecordMember(llvm::DICompositeType *parent,
                                llvm::StringRef name) {
    using namespace llvm;
    // A one-member struct's complete zero-offset record is also its actual
    // source subobject. This is nominal evidence, not a layout-name guess or
    // a pointer/bounds fact. Unions, bitfields and other members stay excluded.
    if (parent->getElements().size() != 1) return false;
    auto *member = dyn_cast_or_null<DIDerivedType>(parent->getElements()[0]);
    if (!member || member->getTag() != dwarf::DW_TAG_member ||
        member->isBitField() || member->getOffsetInBits() ||
        member->getSizeInBits() != parent->getSizeInBits()) return false;
    auto *child = dyn_cast_or_null<DICompositeType>(unqualified(member->getBaseType()));
    return child && child->getTag() == dwarf::DW_TAG_structure_type &&
        !child->isForwardDecl() && child->getName() == name &&
        child->getSizeInBits() == parent->getSizeInBits();
  }
public:
  explicit SourceWriteIdentity(llvm::Module &module) {
    using namespace llvm;
    for (auto &function : module) for (auto &block : function)
      for (auto &instruction : block)
        if (auto *debug = dyn_cast<DbgValueInst>(&instruction)) {
          auto *variable = debug->getVariable();
          if (!variable->isParameter() || debug->getNumVariableLocationOps() != 1 ||
              debug->getExpression()->getNumElements() ||
              variable->getScope()->getSubprogram() != function.getSubprogram()) continue;
          auto *argument = dyn_cast_or_null<Argument>(debug->getValue());
          auto *record = recordPointer(variable->getType());
          if (argument && argument->getParent() == &function && record)
            arguments[argument].insert(record);
        }
  }
  static llvm::StringRef recordName(llvm::StringRef name) {
    if (!name.consume_front("struct.")) return {};
    while (true) {
      auto parts = name.rsplit('.');
      if (parts.first.empty() || parts.second.empty() ||
          !llvm::all_of(parts.second, [](char ch) { return ch >= '0' && ch <= '9'; }))
        return name;
      name = parts.first;
    }
  }
  llvm::DICompositeType *conflictingRecord(llvm::Value *address,
      llvm::StructType *record, const llvm::DataLayout &layout) const {
    using namespace llvm;
    if (!address || address->getType()->getPointerAddressSpace() ||
        !record || record->isOpaque() || !record->hasName() ||
        recordName(record->getName()).empty()) return nullptr;
    auto size = layout.getTypeAllocSizeInBits(record);
    if (size.isScalable()) return nullptr;
    // A write may select between two fields or pointers before reaching its
    // GEP. One contradictory source arm is enough to withhold a nominal name;
    // this does not invent a type for any other arm or grant union authority.
    SmallVector<const Value *, 4> objects;
    getUnderlyingObjects(address, objects, nullptr, 0);
    for (const Value *object : objects) {
      auto *argument = dyn_cast_or_null<Argument>(object);
      auto found = arguments.find(argument);
      if (found == arguments.end() || found->second.size() != 1) continue;
      auto *source = *found->second.begin();
      if (size.getFixedValue() == source->getSizeInBits() &&
          recordName(record->getName()) != source->getName() &&
          !wholeRecordMember(source, recordName(record->getName()))) return source;
    }
    return nullptr;
  }
};
} // namespace ebpfos
