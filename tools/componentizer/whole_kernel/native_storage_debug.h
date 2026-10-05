// SPDX-License-Identifier: GPL-2.0-only
// Recover complete source records for native storage declarations. LLVM's
// opaque pointers supply no pointee; this helper never invents one.
#ifndef EBPFOS_NATIVE_STORAGE_DEBUG_H
#define EBPFOS_NATIVE_STORAGE_DEBUG_H
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <string>

namespace ebpfos {
class NativeStorageDebug {
  llvm::Module &module;
  llvm::DIBuilder &debug;
  llvm::DebugInfoFinder finder;
  llvm::DenseMap<llvm::Type *,llvm::DIType *> cache;
  std::map<std::string,llvm::SmallVector<llvm::DIType *,4>> records;

  static llvm::DIType *strip(llvm::DIType *type) {
    while (auto *derived=llvm::dyn_cast_or_null<llvm::DIDerivedType>(type)) {
      unsigned tag=derived->getTag();
      if (tag!=llvm::dwarf::DW_TAG_typedef && tag!=llvm::dwarf::DW_TAG_const_type &&
          tag!=llvm::dwarf::DW_TAG_volatile_type && tag!=llvm::dwarf::DW_TAG_restrict_type &&
          tag!=llvm::dwarf::DW_TAG_atomic_type) return nullptr;
      type=derived->getBaseType();
    }
    return type;
  }
  bool matches(llvm::Type *storage,llvm::DIType *source) const {
    source=strip(source);
    if (!source || !storage->isSized()) return false;
    auto &layout=module.getDataLayout();
    if (source->getSizeInBits()!=layout.getTypeAllocSizeInBits(storage).getFixedValue())
      return false;
    if (storage->isIntegerTy()) {
      auto *basic=llvm::dyn_cast<llvm::DIBasicType>(source);
      if (!basic) return false;
      unsigned encoding=basic->getEncoding();
      return encoding==llvm::dwarf::DW_ATE_signed || encoding==llvm::dwarf::DW_ATE_unsigned ||
             encoding==llvm::dwarf::DW_ATE_signed_char || encoding==llvm::dwarf::DW_ATE_unsigned_char ||
             encoding==llvm::dwarf::DW_ATE_boolean;
    }
    auto *record=llvm::dyn_cast<llvm::StructType>(storage);
    auto *shape=llvm::dyn_cast<llvm::DICompositeType>(source);
    if (!record || !shape || shape->isForwardDecl() ||
        shape->getTag()!=llvm::dwarf::DW_TAG_structure_type) return false;
    llvm::SmallVector<llvm::DIDerivedType *,8> members;
    for (auto *node:shape->getElements()) {
      auto *member=llvm::dyn_cast<llvm::DIDerivedType>(node);
      if (!member || member->getTag()!=llvm::dwarf::DW_TAG_member || member->isBitField())
        return false;
      members.push_back(member);
    }
    if (members.size()!=record->getNumElements()) return false;
    auto *offsets=layout.getStructLayout(record);
    for (unsigned i=0;i<members.size();i++)
      if (members[i]->getOffsetInBits()!=offsets->getElementOffsetInBits(i) ||
          !matches(record->getElementType(i),members[i]->getBaseType())) return false;
    return true;
  }
  // Same spelling/layout is insufficient when source records have different
  // fields or signedness. Compare the complete supported source description,
  // ignoring only its CU identity, which is duplicated by ordinary C LTO.
  static std::string description(llvm::DIType *type) {
    std::string text;
    llvm::raw_string_ostream out(text);
    out<<type->getTag()<<':'<<type->getName()<<':'<<type->getSizeInBits()<<':'
       <<type->getAlignInBits()<<':'<<type->getOffsetInBits()<<':'<<type->getFlags();
    if (auto *file=type->getFile()) out<<':'<<file->getDirectory()<<'/'<<file->getFilename();
    out<<':'<<type->getLine();
    if (auto *derived=llvm::dyn_cast<llvm::DIDerivedType>(type))
      out<<'{'<<description(derived->getBaseType())<<'}';
    else if (auto *basic=llvm::dyn_cast<llvm::DIBasicType>(type)) out<<':'<<basic->getEncoding();
    else if (auto *record=llvm::dyn_cast<llvm::DICompositeType>(type))
      for (auto *node:record->getElements()) out<<'{'<<description(llvm::cast<llvm::DIType>(node))<<'}';
    return text;
  }
public:
  NativeStorageDebug(llvm::Module &m,llvm::DIBuilder &d) : module(m),debug(d) {
    finder.processModule(module);
    for (auto *type:finder.types()) {
      auto *shape=llvm::dyn_cast_or_null<llvm::DICompositeType>(strip(type));
      if (shape && shape->getTag()==llvm::dwarf::DW_TAG_structure_type &&
          !type->getName().empty()) records[type->getName().str()].push_back(type);
    }
  }
  llvm::DIType *get(llvm::Type *type) {
    auto found=cache.find(type);
    if (found!=cache.end()) return found->second;
    llvm::DIType *result=nullptr;
    if (auto *integer=llvm::dyn_cast<llvm::IntegerType>(type)) {
      unsigned bits=integer->getBitWidth();
      if (bits==8 || bits==16 || bits==32 || bits==64)
        result=debug.createBasicType("__ebpfos_llvm_scalar_i"+std::to_string(bits),
                                     bits,llvm::dwarf::DW_ATE_unsigned);
    } else if (auto *array=llvm::dyn_cast<llvm::ArrayType>(type)) {
      if (auto *element=get(array->getElementType()))
        result=debug.createArrayType(module.getDataLayout().getTypeAllocSizeInBits(type).getFixedValue(),
            0,element,debug.getOrCreateArray({debug.getOrCreateSubrange(0,array->getNumElements())}));
    } else if (auto *record=llvm::dyn_cast<llvm::StructType>(type)) {
      llvm::StringRef name=record->hasName() ? record->getName() : "";
      if (name.consume_front("struct.")) {
        std::string selected;
        for (auto *source:records[name.str()]) if (matches(record,source)) {
          std::string key=description(source);
          if (result && selected!=key) {result=nullptr;break;}
          result=source;selected=std::move(key);
        }
      }
    }
    cache[type]=result;
    return result;
  }
};
}
#endif
