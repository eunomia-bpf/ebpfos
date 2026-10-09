// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "readonly_source_types.h"
#include "bounded_writer_offsets.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
// A source global field supplies address bits, never a pointee capability.
// Locate the complete cell through fixed record/array offsets. Const storage
// can be read; annotations, partial cells and ambiguous union views stay out.
inline llvm::DIType *readCellType(llvm::DIType *source) {
  using namespace llvm;
  SmallPtrSet<DIType *, 8> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(source)) {
    if (!seen.insert(source).second || !derived->getAnnotations().empty()) return nullptr;
    unsigned tag = derived->getTag();
    if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
        tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
    source = derived->getBaseType();
  }
  return source;
}
inline bool sourceReadAddressCell(llvm::DIType *source, uint64_t offset,
                                  bool pointerCell,
                                  llvm::SmallPtrSetImpl<llvm::DIType *> &active) {
  using namespace llvm;
  auto *type = readCellType(source);
  uint64_t bits = type ? type->getSizeInBits() : 0;
  if (!bits || bits % 8 || offset >= bits / 8 || 8 > bits / 8 - offset ||
      !active.insert(type).second) return false;
  struct Pop { SmallPtrSetImpl<DIType *> &active; DIType *type;
    ~Pop() { active.erase(type); } } pop{active, type};
  if (auto *pointer = dyn_cast<DIDerivedType>(type))
    return pointerCell && pointer->getTag() == dwarf::DW_TAG_pointer_type &&
        !offset && bits == 64 && !pointer->getDWARFAddressSpace() &&
        pointer->getAnnotations().empty() && readonlySourcePointee(pointer->getBaseType());
  if (auto *word = dyn_cast<DIBasicType>(type))
    return !pointerCell && !offset && bits == 64 &&
        (word->getEncoding() == dwarf::DW_ATE_signed || word->getEncoding() == dwarf::DW_ATE_unsigned);
  auto *record = dyn_cast<DICompositeType>(type);
  if (!record || record->isForwardDecl() || !record->getAnnotations().empty()) return false;
  if (record->getTag() == dwarf::DW_TAG_array_type) {
    auto *element = readCellType(record->getBaseType());
    uint64_t width = element ? element->getSizeInBits() : 0;
    return width && !(width % 8) && !(bits % width) &&
        sourceReadAddressCell(element, offset % (width / 8), pointerCell, active);
  }
  if (record->getTag() != dwarf::DW_TAG_structure_type &&
      record->getTag() != dwarf::DW_TAG_class_type) return false;
  for (DINode *node : record->getElements()) {
    auto *member = dyn_cast<DIDerivedType>(node);
    if (!member || member->getTag() != dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() ||
        member->getOffsetInBits() % 8 || member->getSizeInBits() % 8) continue;
    uint64_t start = member->getOffsetInBits() / 8, size = member->getSizeInBits() / 8;
    if (size && offset >= start && offset - start < size && 8 <= size - (offset - start))
      return sourceReadAddressCell(member->getBaseType(), offset - start, pointerCell, active);
  }
  return false;
}
// A finite GEP index domain can select complete cells in one mapped global.
// Check every possible offset, including gaps between record elements. This
// proves source storage only; it adds no range fact, clamp or pointee authority.
inline llvm::GlobalVariable *globalReadCellOffsets(llvm::LoadInst &load,
    llvm::SmallVectorImpl<int64_t> &offsets) {
  using namespace llvm;
  const auto &layout=load.getModule()->getDataLayout();
  int64_t fixed=0;
  auto *address=GetPointerBaseWithConstantOffset(load.getPointerOperand(),fixed,layout);
  if(auto *global=dyn_cast<GlobalVariable>(address)) {
    offsets.push_back(fixed);return global;
  }
  offsets.push_back(fixed);
  SmallPtrSet<Value *,16> seen;
  while(seen.insert(address).second) {
    if(auto *global=dyn_cast<GlobalVariable>(address))return global;
    auto *gep=dyn_cast<GetElementPtrInst>(address);
    if(!gep || gep->getPointerAddressSpace() || layout.getIndexSizeInBits(0)!=64)return nullptr;
    MapVector<Value *,APInt> indices;APInt constant(64,0);
    if(!gep->collectOffset(layout,64,indices,constant))return nullptr;
    for(int64_t &offset:offsets)
      if(__builtin_add_overflow(offset,constant.getSExtValue(),&offset))return nullptr;
    for(auto &[index,scale]:indices) {
      if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64)return nullptr;
      auto range=writerIndexRange(index,*gep);
      if(range.isEmptySet() || range.isFullSet())return nullptr;
      int64_t low=range.getSignedMin().getSExtValue(),high=range.getSignedMax().getSExtValue();
      // Limit analysis expansion, not source execution or verifier budgets.
      uint64_t distance=uint64_t(high)-uint64_t(low);
      if(high<low || distance>=256 || offsets.size()>256/(distance+1))return nullptr;
      SmallVector<int64_t,16> next;
      for(int64_t offset:offsets)for(uint64_t step=0;step<=distance;++step) {
        int64_t value,scaled,total;
        if(__builtin_add_overflow(low,int64_t(step),&value) ||
            __builtin_mul_overflow(value,scale.getSExtValue(),&scaled) ||
            __builtin_add_overflow(offset,scaled,&total))return nullptr;
        next.push_back(total);
      }
      offsets.assign(next.begin(),next.end());
    }
    int64_t tail=0;
    address=GetPointerBaseWithConstantOffset(gep->getPointerOperand(),tail,layout);
    for(int64_t &offset:offsets)
      if(__builtin_add_overflow(offset,tail,&offset))return nullptr;
  }
  return nullptr;
}
inline bool globalReadAddressCell(llvm::LoadInst &load) {
  using namespace llvm;
  const auto &layout = load.getModule()->getDataLayout();
  if (load.isAtomic() || layout.getPointerSizeInBits(0) != 64 ||
      layout.isNonIntegralAddressSpace(0) || load.getPointerAddressSpace()) return false;
  bool pointerCell = load.getType()->isPointerTy() && !load.getType()->getPointerAddressSpace();
  if (!pointerCell && !load.getType()->isIntegerTy(64)) return false;
  SmallVector<int64_t,16> offsets;
  auto *global=globalReadCellOffsets(load,offsets);
  if (!global || !global->hasInitializer() || global->getAddressSpace() ||
      !global->getValueType()->isSized()) return false;
  TypeSize bytes = layout.getTypeAllocSize(global->getValueType());
  if (bytes.isScalable())return false;
  for(int64_t offset:offsets)
    if(offset<0 || uint64_t(offset)>=bytes.getFixedValue() ||
        8>bytes.getFixedValue()-uint64_t(offset))return false;
  SmallVector<DIGlobalVariableExpression *, 2> descriptions;
  global->getDebugInfo(descriptions);
  if (descriptions.empty()) return false;
  for (auto *description : descriptions) {
    auto *source = readCellType(description->getVariable()->getType());
    if (!source || source->getSizeInBits() / 8 != bytes.getFixedValue() ||
        source->getSizeInBits() % 8 || description->getExpression()->getNumElements())return false;
    for(int64_t offset:offsets) {
      SmallPtrSet<DIType *,16> active;
      if(!sourceReadAddressCell(source,uint64_t(offset),pointerCell,active))return false;
    }
  }
  return true;
}
} // namespace ebpfos
