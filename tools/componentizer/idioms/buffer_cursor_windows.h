// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "unsigned_remaining_count.h"
#include "llvm/IR/DataLayout.h"
#include <optional>
#include <tuple>

namespace ebpfos {
// A source identity, not a pointer authority or a lifetime promise. The
// builder may form size-remaining after discovery; discovery changes no IR.
struct BufferCursorWindow {
  llvm::Argument *base;
  llvm::Argument *size;
  llvm::Value *remaining;
  uint64_t bytes;
};

class BufferCursorWindowProof {
  llvm::Argument &base, &size;
  llvm::LazyValueInfo &ranges;
  llvm::ScalarEvolution &evolution;
  llvm::DominatorTree &dominators;
  const llvm::DataLayout &layout;
  using Pair=std::pair<llvm::Value *,llvm::Value *>;
  std::map<Pair,llvm::APInt> active;
  unsigned work=0;
  std::string refusal;
  bool fail(llvm::StringRef why) {
    if (refusal.empty()) refusal=why.str();
    return false;
  }
public:
  // The MC register lifter keeps cursors as integral words between memory
  // instructions. Peel only full-width, address-space-zero representation
  // casts; this proves equality, never that an integer has pointer authority.
  static llvm::Value *representation(llvm::Value *value) {
    using namespace llvm;
    while (auto *cast=dyn_cast<CastInst>(value)) {
      if ((isa<PtrToIntInst>(cast) && cast->getType()->isIntegerTy(64) &&
           cast->getOperand(0)->getType()->getPointerAddressSpace()==0) ||
          (isa<IntToPtrInst>(cast) && cast->getOperand(0)->getType()->isIntegerTy(64) &&
           cast->getType()->getPointerAddressSpace()==0)) value=cast->getOperand(0);
      else break;
    }
    return value;
  }
private:
  // Conservation is checked in the pointer index word. Numeric unsigned
  // bounds are proved independently below, so wrap cannot authorize a window.
  bool conserved(llvm::Value *pointer, llvm::Value *count, llvm::APInt bias) {
    using namespace llvm;
    if (++work>8192) return fail("cursor analysis work exhausted");
    pointer=representation(pointer);
    if (pointer==&base && count==&size)
      return bias.isZero() || fail("cursor/count displacement differs");
    Pair pair{pointer,count};
    if (auto found=active.find(pair);found!=active.end())
      return found->second==bias || fail("cursor cycle changes displacement");
    active.emplace(pair,bias);
    bool proved=[&]() {
      auto *sub=dyn_cast<BinaryOperator>(count);
      if (sub && sub->getOpcode()==Instruction::Sub &&
          sub->getType()->isIntegerTy(64)) {
        Value *delta=sub->getOperand(1);
        // cursor=(base+delta), remaining=(size-delta). A variable
        // displacement still needs the separate unsigned window proof.
        if (auto *add=dyn_cast<BinaryOperator>(pointer);add &&
            add->getOpcode()==Instruction::Add && add->getType()->isIntegerTy(64))
          for (unsigned i=0;i<2;++i) if (add->getOperand(i)==delta)
            return conserved(add->getOperand(1-i),sub->getOperand(0),bias);
        // Alignment is represented as selected-base, then size-difference.
        // Require those exact SSA values; no mask or address is trusted.
        if (auto *difference=dyn_cast<BinaryOperator>(delta);difference &&
            difference->getOpcode()==Instruction::Sub &&
            difference->getType()->isIntegerTy(64) &&
            representation(difference->getOperand(0))==pointer)
          return conserved(difference->getOperand(1),sub->getOperand(0),bias);
      }
      if (auto *step=dyn_cast<BinaryOperator>(pointer);step &&
          step->getType()->isIntegerTy(64)) {
        if (step->getOpcode()==Instruction::Add)
          for (unsigned i=0;i<2;++i) if (auto *c=dyn_cast<ConstantInt>(step->getOperand(i)))
            return conserved(step->getOperand(1-i),count,bias-c->getValue());
        if (step->getOpcode()==Instruction::Sub)
          if (auto *c=dyn_cast<ConstantInt>(step->getOperand(1)))
            return conserved(step->getOperand(0),count,bias+c->getValue());
      }
      if (auto *gep=dyn_cast<GetElementPtrInst>(pointer)) {
        APInt delta(64,0);
        if (gep->getPointerAddressSpace()!=0 || !gep->accumulateConstantOffset(layout,delta))
          return fail("nonconstant cursor displacement");
        return conserved(gep->getPointerOperand(),count,bias-delta);
      }
      if (auto *cast=dyn_cast<BitCastInst>(pointer))
        return conserved(cast->getOperand(0),count,bias);
      if (auto *op=dyn_cast<BinaryOperator>(count)) {
        if (op->getOpcode()==Instruction::Add)
          for (unsigned i=0;i<2;++i) if (auto *c=dyn_cast<ConstantInt>(op->getOperand(i)))
            return conserved(pointer,op->getOperand(1-i),bias-c->getValue());
        if (op->getOpcode()==Instruction::Sub)
          if (auto *c=dyn_cast<ConstantInt>(op->getOperand(1)))
            return conserved(pointer,op->getOperand(0),bias+c->getValue());
      }
      auto *p=dyn_cast<PHINode>(pointer), *n=dyn_cast<PHINode>(count);
      if (p && n && p->getParent()==n->getParent()) {
        if (p->getNumIncomingValues()!=n->getNumIncomingValues())
          return fail("cursor/count PHI edge mismatch");
        std::set<BasicBlock *> seen;
        for (unsigned i=0;i<p->getNumIncomingValues();++i) {
          BasicBlock *edge=p->getIncomingBlock(i);
          if (!seen.insert(edge).second) return fail("duplicate cursor PHI edge");
          int j=n->getBasicBlockIndex(edge);
          if (j<0 || !conserved(p->getIncomingValue(i),n->getIncomingValue(j),bias))
            return fail("unproved cursor/count PHI edge");
        }
        return true;
      }
      // LCSSA transports have no choice of predecessor. Peeling only these
      // avoids correlating PHIs from different control points by edge name.
      if (p && p->getNumIncomingValues()==1)
        return conserved(p->getIncomingValue(0),count,bias);
      if (n && n->getNumIncomingValues()==1)
        return conserved(pointer,n->getIncomingValue(0),bias);
      return fail("unsupported cursor/count conservation");
    }();
    active.erase(pair);return proved;
  }
public:
  BufferCursorWindowProof(llvm::Argument &base,llvm::Argument &size,
      llvm::LazyValueInfo &ranges,llvm::ScalarEvolution &evolution,
      llvm::DominatorTree &dominators):base(base),size(size),ranges(ranges),
      evolution(evolution),dominators(dominators),layout(base.getParent()->getParent()->getDataLayout()) {}
  std::optional<BufferCursorWindow> prove(llvm::Value *cursor,llvm::Value *remaining,
      uint64_t bytes,llvm::Instruction *access) {
    using namespace llvm;
    work=0;active.clear();refusal.clear();
    if (!cursor || !remaining || !access || !bytes || base.getParent()!=size.getParent() ||
        access->getFunction()!=base.getParent() || !base.getType()->isPointerTy() ||
        !cursor->getType()->isPointerTy() || !size.getType()->isIntegerTy(64) ||
        !remaining->getType()->isIntegerTy(64) ||
        cast<PointerType>(base.getType())->getAddressSpace()!=0 ||
        cast<PointerType>(cursor->getType())->getAddressSpace()!=0 ||
        layout.getIndexSizeInBits(0)!=64 || layout.getPointerSizeInBits(0)!=64 ||
        layout.isNonIntegralAddressSpace(0) ||
        !dominators.isReachableFromEntry(access->getParent())) {
      fail("unsupported buffer window types or point");return std::nullopt;
    }
    if (auto *definition=dyn_cast<Instruction>(cursor))
      if (definition==access || definition->getFunction()!=access->getFunction() ||
          !dominators.dominates(definition,access)) {
        fail("cursor unavailable at access");return std::nullopt;
      }
    if (!conserved(cursor,remaining,APInt(64,0))) return std::nullopt;
    UnsignedRemainingCountProof numeric(*base.getParent(),size,ranges,evolution,dominators);
    if (!numeric.holdsAt(remaining,access,bytes)) {
      fail(numeric.reason());return std::nullopt;
    }
    refusal.clear();return BufferCursorWindow{&base,&size,remaining,bytes};
  }
  // Scoped discovery tries only existing, available i64 SSA values. No
  // source predicates, assumed extents, or speculative instructions are made.
  std::optional<BufferCursorWindow> discover(llvm::Value *cursor,uint64_t bytes,
      llvm::Instruction *access) {
    if (auto result=prove(cursor,&size,bytes,access)) return result;
    for (auto &instruction:llvm::instructions(*base.getParent()))
      if (instruction.getType()->isIntegerTy(64) && &instruction!=access &&
          dominators.dominates(&instruction,access))
        if (auto result=prove(cursor,&instruction,bytes,access)) return result;
    return std::nullopt;
  }
  llvm::StringRef reason() const { return refusal; }
};
} // namespace ebpfos
