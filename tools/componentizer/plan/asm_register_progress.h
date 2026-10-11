// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Instructions.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/IR/ConstantRange.h"
#include <map>
#include <set>
#include <tuple>

namespace asm_lifter {
// Prove address + remaining = entry address + entry remaining, modulo the
// machine word. Match PHIs by predecessor, never by operand position. Cycles
// must return to the same pair with the same displacement; every other leaf
// must be the two entry operands. This is an SSA induction, not a loop bound.
class RegisterProgressProof {
  using Key=std::tuple<llvm::Value *,llvm::Value *,uint64_t>;
  std::map<Key,bool> completed;
  std::map<std::pair<llvm::Value *,llvm::Value *>,uint64_t> active;
  llvm::Argument *pointer,*count;
  llvm::LazyValueInfo &ranges;
  unsigned work=0;
  bool entrySeen=false;
  bool sameLowWord(llvm::Value *narrow,llvm::Value *wide,
      std::set<std::pair<llvm::Value *,llvm::Value *>> &seen) {
    if (++work>4096) return false;
    if (!narrow->getType()->isIntegerTy(32) || !wide->getType()->isIntegerTy(64)) return false;
    if (auto *cast=llvm::dyn_cast<llvm::TruncInst>(narrow);cast && cast->getOperand(0)==wide) return true;
    if (auto *cast=llvm::dyn_cast<llvm::ZExtInst>(wide);cast && cast->getOperand(0)==narrow) return true;
    auto *a=llvm::dyn_cast<llvm::PHINode>(narrow),*b=llvm::dyn_cast<llvm::PHINode>(wide);
    if (!a || !b || a->getParent()!=b->getParent() || a->getNumIncomingValues()!=b->getNumIncomingValues()) return false;
    if (!seen.emplace(narrow,wide).second) return true;
    for (unsigned i=0;i<a->getNumIncomingValues();++i) {
      int j=b->getBasicBlockIndex(a->getIncomingBlock(i));
      for (unsigned k=0;k<i;++k)
        if (a->getIncomingBlock(i)==a->getIncomingBlock(k) || b->getIncomingBlock(i)==b->getIncomingBlock(k)) return false;
      if (j<0 || !sameLowWord(a->getIncomingValue(i),b->getIncomingValue(j),seen)) return false;
    }
    return true;
  }
  llvm::Value *peel(llvm::Value *value,uint64_t &bias) {
    while (true) {
      // A 32-bit tail decrement zeroes the upper half. Widen its proof only
      // when the same SSA counter has zero upper bits and subtraction cannot
      // underflow. Keep the actual narrow instruction in the function body.
      if (auto *extension=llvm::dyn_cast<llvm::ZExtInst>(value);
          extension && extension->getType()->isIntegerTy(64)) {
        auto *sub=llvm::dyn_cast<llvm::BinaryOperator>(extension->getOperand(0));
        auto *constant=sub?llvm::dyn_cast<llvm::ConstantInt>(sub->getOperand(1)):nullptr;
        auto *alias=sub?llvm::dyn_cast<llvm::PHINode>(sub->getOperand(0)):nullptr;
        if (alias && constant && sub->getOpcode()==llvm::Instruction::Sub && sub->getType()->isIntegerTy(32)) {
          auto narrowRange=ranges.getConstantRange(alias,sub,false);
          if (narrowRange.getUnsignedMin().uge(constant->getValue()))
            for (auto &instruction:*alias->getParent()) {
              auto *wide=llvm::dyn_cast<llvm::PHINode>(&instruction);
              if (!wide || !wide->getType()->isIntegerTy(64)) continue;
              std::set<std::pair<llvm::Value *,llvm::Value *>> seen;
              if (!sameLowWord(alias,wide,seen)) continue;
              auto wideRange=ranges.getConstantRange(wide,sub,false);
              if (wideRange.getUnsignedMax().uge(uint64_t(1)<<32)) continue;
              bias-=constant->getZExtValue();value=wide;break;
            }
          if (value!=extension) continue;
        }
      }
      auto *op=llvm::dyn_cast<llvm::BinaryOperator>(value);
      if (!op) break;
      auto *constant=llvm::dyn_cast<llvm::ConstantInt>(op->getOperand(1));
      if (!constant || !constant->getType()->isIntegerTy(64)) break;
      if (op->getOpcode()==llvm::Instruction::Add) bias+=constant->getZExtValue();
      else if (op->getOpcode()==llvm::Instruction::Sub) bias-=constant->getZExtValue();
      else break;
      value=op->getOperand(0);
    }
    return value;
  }
  bool prove(llvm::Value *address,llvm::Value *remaining,uint64_t bias) {
    if (++work>4096) return false;
    address=peel(address,bias);remaining=peel(remaining,bias);
    if (!address->getType()->isIntegerTy(64) || !remaining->getType()->isIntegerTy(64)) return false;
    if (auto *cast=llvm::dyn_cast<llvm::PtrToIntInst>(address);
        cast && cast->getPointerOperand()==pointer && remaining==count && !bias) {
      entrySeen=true;return true;
    }
    Key key{address,remaining,bias};
    if (auto it=completed.find(key);it!=completed.end()) return it->second;
    auto pair=std::make_pair(address,remaining);
    if (auto it=active.find(pair);it!=active.end()) return it->second==bias;
    auto *a=llvm::dyn_cast<llvm::PHINode>(address);
    auto *n=llvm::dyn_cast<llvm::PHINode>(remaining);
    if (!a || !n || a->getParent()!=n->getParent() ||
        a->getNumIncomingValues()!=n->getNumIncomingValues()) return false;
    // Multiple CFG edges from one predecessor must not silently select the
    // first PHI operand. Leave that shape to a more general edge proof.
    for (unsigned i=0;i<a->getNumIncomingValues();++i)
      for (unsigned j=0;j<i;++j)
        if (a->getIncomingBlock(i)==a->getIncomingBlock(j) ||
            n->getIncomingBlock(i)==n->getIncomingBlock(j)) return false;
    active.emplace(pair,bias);
    bool valid=true;
    for (unsigned i=0;i<a->getNumIncomingValues();++i) {
      auto *block=a->getIncomingBlock(i);
      int j=n->getBasicBlockIndex(block);
      if (j<0 || !prove(a->getIncomingValue(i),n->getIncomingValue(j),bias)) {
        valid=false;break;
      }
    }
    active.erase(pair);completed.emplace(key,valid);return valid;
  }
public:
  RegisterProgressProof(llvm::Argument *pointer,llvm::Argument *count,llvm::LazyValueInfo &ranges):pointer(pointer),count(count),ranges(ranges) {}
  bool holds(llvm::Value *resultPointer,llvm::Value *resultCount) {
    auto *cast=llvm::dyn_cast_or_null<llvm::IntToPtrInst>(resultPointer);
    return cast && pointer->getType()==resultPointer->getType() &&
        !pointer->getType()->getPointerAddressSpace() && count->getType()->isIntegerTy(64) &&
        prove(cast->getOperand(0),resultCount,0) && entrySeen;
  }
};
} // namespace asm_lifter
