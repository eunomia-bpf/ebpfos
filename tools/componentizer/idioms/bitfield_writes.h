// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include <bpf/btf.h>
#include <functional>
#include <optional>
#include <vector>

namespace source_writes {
struct BitField { std::string name; uint64_t offset, width; };
// Only a value of the same storage, with no intervening possible write.
// Loads from another alias can change the inserted bits, but not this value.
inline llvm::Value *currentStorage(llvm::StoreInst &store) {
  using namespace llvm;
  Value *pointer=store.getPointerOperand()->stripPointerCasts();
  DenseMap<BasicBlock *,Value *> resolved;
  SmallPtrSet<BasicBlock *,16> active;
  std::function<Value *(BasicBlock *,BasicBlock::iterator)> seek=
      [&](BasicBlock *block,BasicBlock::iterator before)->Value * {
    if (!active.insert(block).second)return nullptr;
    auto finish=[&](Value *value) {active.erase(block);resolved[block]=value;return value;};
    for (auto it=before;it!=block->begin();) {
      Instruction &instruction=*--it;
      if (auto *load=dyn_cast<LoadInst>(&instruction)) {
        if (load->getPointerOperand()->stripPointerCasts()==pointer)
          return finish(!load->isAtomic() && !load->isVolatile() &&
              load->getType()==store.getValueOperand()->getType()?load:nullptr);
      }
      if (auto *previous=dyn_cast<StoreInst>(&instruction)) {
        if (previous->getPointerOperand()->stripPointerCasts()==pointer &&
            !previous->isAtomic() && !previous->isVolatile() &&
            previous->getValueOperand()->getType()==store.getValueOperand()->getType())
          return finish(previous->getValueOperand());
      }
      if (instruction.mayWriteToMemory())return finish(nullptr);
    }
    // Every incoming path must retain this same SSA storage value. Do not
    // merge separate loads, cross a possible write, or assume a loop is inert.
    Value *common=nullptr;
    for (BasicBlock *previous:predecessors(block)) {
      auto found=resolved.find(previous);
      Value *value=found!=resolved.end()?found->second:seek(previous,previous->end());
      if (!value || (common && common!=value))return finish(nullptr);
      common=value;
    }
    return finish(common);
  };
  return seek(store.getParent(),store.getIterator());
}
// Declare precisely the complete bitfields changed by (current & keep) | bits.
// Nothing rewrites the store, widens it, or grants allocation/lock authority.
inline std::optional<std::vector<BitField>> maskedBitFields(
    const btf *types,unsigned id,uint64_t byteOffset,llvm::StoreInst &store) {
  using namespace llvm;
  auto &layout=store.getModule()->getDataLayout();
  auto *integer=dyn_cast<IntegerType>(store.getValueOperand()->getType());
  if (!layout.isLittleEndian() || !integer || integer->getBitWidth()>64 ||
      integer->getBitWidth()%8 || store.isAtomic() || store.isVolatile())return {};
  unsigned width=integer->getBitWidth();
  Value *current=currentStorage(store);
  if (!current)return {};
  auto mask=[&](Value *value)->ConstantInt * {
    auto *operation=dyn_cast<BinaryOperator>(value);
    if (!operation || operation->getOpcode()!=Instruction::And)return nullptr;
    for (unsigned side=0;side<2;++side)
      if (operation->getOperand(side)==current)
        return dyn_cast<ConstantInt>(operation->getOperand(1-side));
    return nullptr;
  };
  ConstantInt *keep=mask(store.getValueOperand());
  auto *combined=dyn_cast<BinaryOperator>(store.getValueOperand());
  if (!keep && combined && combined->getOpcode()==Instruction::Or)
    for (unsigned side=0;side<2;++side)
      if (auto *candidate=mask(combined->getOperand(side))) {
        auto known=computeKnownBits(combined->getOperand(1-side),layout,0,nullptr,&store);
        if ((known.Zero & candidate->getValue())==candidate->getValue())keep=candidate;
      }
  // Constant all-one assignment often folds to current | field_mask.
  if (!keep && combined && combined->getOpcode()==Instruction::Or)
    for (unsigned side=0;side<2;++side)
      if (combined->getOperand(side)==current)
        if (auto *bits=dyn_cast<ConstantInt>(combined->getOperand(1-side)))
          keep=ConstantInt::get(store.getContext(),~bits->getValue());
  if (!keep)return {};
  APInt changed=~keep->getValue();
  if (changed.isZero())return {};
  auto strip=[&](unsigned type) {
    while (auto *record=btf__type_by_id(types,type)) {
      if (!btf_is_mod(record) && !btf_is_typedef(record) && !btf_is_type_tag(record))break;
      type=record->type;
    }
    return type;
  };
  auto *root=btf__type_by_id(types,strip(id));
  if (!root || !btf_is_struct(root) || byteOffset>root->size ||
      width/8>root->size-byteOffset)return {};
  uint64_t start=byteOffset*8,end=start+width;
  APInt covered(width,0);
  std::vector<BitField> fields;
  auto visit=[&](auto &&self,unsigned type,uint64_t base,std::string path)->void {
    auto *record=btf__type_by_id(types,strip(type));
    if (!record || !btf_is_struct(record))return; // No union interpretation.
    for (unsigned index=0;index<btf_vlen(record);++index) {
      const auto &member=btf_members(record)[index];
      uint64_t bit=base+btf_member_bit_offset(record,index);
      unsigned bits=btf_member_bitfield_size(record,index);
      std::string name=btf__name_by_offset(types,member.name_off);
      name=path.empty()?name:path+(name.empty()?"":".")+name;
      if (!bits) { self(self,member.type,bit,name);continue; }
      auto *scalar=btf__type_by_id(types,strip(member.type));
      if (!scalar || !btf_is_int(scalar) || bit<start || bit>=end || bits>end-bit ||
          !*btf__name_by_offset(types,member.name_off))continue;
      APInt span=APInt::getLowBitsSet(width,bits).shl(bit-start);
      if ((span & changed)==span) {
        fields.push_back({name,bit,bits});covered|=span;
      }
    }
  };
  visit(visit,id,0,"");
  if (covered!=changed)return {}; // Partial fields, padding and mixed views stay refused.
  return fields;
}
} // namespace source_writes
