// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_call_metadata.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/MathExtras.h"
#include <algorithm>
#include <cstdint>
#include <map>
#include <set>
#include <string>

namespace ebpfos {
// Numeric unsigned induction. This is deliberately separate from modular
// pointer progress: wrapping subtraction is never a decreasing count.
// The proof reads IR and descriptor bindings; it changes no code or contract.
class UnsignedRemainingCountProof {
  struct Context { llvm::Instruction *at; llvm::BasicBlock *edge = nullptr; };
  llvm::Function &function;
  llvm::Argument &input;
  llvm::LazyValueInfo &ranges;
  llvm::ScalarEvolution &evolution;
  llvm::DominatorTree &dominators;
  std::set<llvm::PHINode *> active;
  std::map<llvm::PHINode *,uint64_t> lowerActive;
  unsigned work = 0;
  std::string refusal;

  bool fail(llvm::StringRef why) {
    if (refusal.empty()) refusal = why.str();
    return false;
  }
  static llvm::ConstantInt *constant(llvm::Value *value) {
    return llvm::dyn_cast<llvm::ConstantInt>(value);
  }
  static unsigned bits(llvm::Value *value) {
    return value->getType()->isIntegerTy() ? value->getType()->getIntegerBitWidth() : 0;
  }
  // LLVM spells x-W both as sub x,W and add x,-W. The latter is
  // decreasing only after the same unsigned no-underflow obligation.
  static llvm::Value *negativeAdd(llvm::Value *value, uint64_t &amount) {
    auto *op=llvm::dyn_cast<llvm::BinaryOperator>(value);
    if (!op || op->getOpcode()!=llvm::Instruction::Add || !bits(value) || bits(value)>64)
      return nullptr;
    for (unsigned i=0;i<2;++i) if (auto *c=constant(op->getOperand(i));c && c->isNegative()) {
      amount=(-c->getValue()).getZExtValue();
      return op->getOperand(1-i);
    }
    return nullptr;
  }
  // (x+A)&~(A-1) - x == A-(x&(A-1)), also across word wrap.
  // Unlike modular progress, its unsigned result is in [1,A].
  llvm::ConstantInt *alignmentStep(llvm::Value *value) {
    using namespace llvm;
    auto *sub = dyn_cast<BinaryOperator>(value);
    if (!sub || sub->getOpcode()!=Instruction::Sub || bits(value)!=64) return nullptr;
    auto *mask = dyn_cast<BinaryOperator>(sub->getOperand(0));
    if (!mask || mask->getOpcode()!=Instruction::And) return nullptr;
    for (unsigned m=0;m<2;++m) {
      auto *cm = constant(mask->getOperand(m));
      auto *add = dyn_cast<BinaryOperator>(mask->getOperand(1-m));
      if (!cm || !add || add->getOpcode()!=Instruction::Add) continue;
      for (unsigned a=0;a<2;++a) {
        auto *ca = constant(add->getOperand(a));
        if (ca && ca->getValue().isPowerOf2() &&
            add->getOperand(1-a)==sub->getOperand(1) &&
            cm->getValue()==~(ca->getValue()-1)) return ca;
      }
    }
    return nullptr;
  }
  llvm::ConstantRange range(llvm::Value *value, Context context) {
    using namespace llvm;
    ConstantRange result = context.edge ?
      ranges.getConstantRangeOnEdge(value,context.at->getParent(),context.edge,context.at) :
      ranges.getConstantRange(value,context.at,false);
    if (auto *step=alignmentStep(value))
      result=result.intersectWith(ConstantRange(APInt(64,1),step->getValue()+1));
    return result;
  }
  uint64_t knownMinimum(llvm::Value *value, Context context) {
    using namespace llvm;
    auto current=range(value,context);
    if (current.isEmptySet()) return 0;
    uint64_t minimum=current.getUnsignedMin().getZExtValue();
    if (auto *phi=dyn_cast<PHINode>(value))
      if (auto it=lowerActive.find(phi);it!=lowerActive.end()) minimum=std::max(minimum,it->second);
    // A low word never exceeds its unsigned full word. This implication does
    // not manufacture equality or zero upper bits.
    for (User *user:value->users()) if (auto *trunc=dyn_cast<TruncInst>(user))
      if (bits(trunc)<=64 && dominators.dominates(trunc,context.at))
        minimum=std::max(minimum,range(trunc,context).getUnsignedMin().getZExtValue());
    if (context.edge) {
      auto *branch=dyn_cast<BranchInst>(context.at);
      auto *compare=branch && branch->isConditional() ? dyn_cast<ICmpInst>(branch->getCondition()) : nullptr;
      if (compare && branch->getSuccessor(0)!=branch->getSuccessor(1)) {
        bool truth=branch->getSuccessor(0)==context.edge;
        auto predicate=truth ? compare->getPredicate() : compare->getInversePredicate();
        for (unsigned i=0;i<2;++i)
          if (compare->getOperand(i)==value)
            if (auto *c=constant(compare->getOperand(1-i))) {
              auto edgePredicate=i?CmpInst::getSwappedPredicate(predicate):predicate;
              uint64_t bound=c->getZExtValue();
              if (edgePredicate==ICmpInst::ICMP_UGE)minimum=std::max(minimum,bound);
              if (edgePredicate==ICmpInst::ICMP_UGT && bound!=UINT64_MAX)
                minimum=std::max(minimum,bound+1);
              if (edgePredicate==ICmpInst::ICMP_NE && bound==minimum && minimum!=UINT64_MAX)
                ++minimum;
            }
      }
    }
    return minimum;
  }
  bool atLeast(llvm::Value *value,uint64_t minimum,Context context) {
    using namespace llvm;
    if (++work>8192 || !bits(value) || bits(value)>64) return false;
    if (range(value,context).isEmptySet()) return true;
    if (knownMinimum(value,context)>=minimum) return true;
    if (auto *phi=dyn_cast<PHINode>(value)) {
      if (lowerActive.count(phi)) return false;
      std::set<BasicBlock *> incoming;lowerActive[phi]=minimum;
      for (unsigned i=0;i<phi->getNumIncomingValues();++i) {
        auto *pred=phi->getIncomingBlock(i);
        if (!incoming.insert(pred).second || !atLeast(phi->getIncomingValue(i),minimum,
            {pred->getTerminator(),phi->getParent()})) {
          lowerActive.erase(phi);return false;
        }
      }
      lowerActive.erase(phi);return true;
    }
    if (auto *ext=dyn_cast<ZExtInst>(value)) return atLeast(ext->getOperand(0),minimum,context);
    uint64_t decrement=0;
    if (auto *source=negativeAdd(value,decrement))
      if (minimum<=UINT64_MAX-decrement &&
          minimum+decrement<=APInt::getMaxValue(bits(value)).getZExtValue())
        return atLeast(source,minimum+decrement,context);
    if (auto *sub=dyn_cast<BinaryOperator>(value);sub && sub->getOpcode()==Instruction::Sub) {
      auto r=range(sub->getOperand(1),context).getUnsignedMax().getZExtValue();
      if (minimum<=UINT64_MAX-r && minimum+r<=APInt::getMaxValue(bits(value)).getZExtValue())
        return atLeast(sub->getOperand(0),minimum+r,context);
    }
    return false;
  }
  bool noUnderflow(llvm::Value *a, llvm::Value *b, Context context) {
    using namespace llvm;
    if (bits(a)!=bits(b)) return false;
    auto ar=range(a,context), br=range(b,context);
    if (ar.isEmptySet() || br.isEmptySet() || ar.getUnsignedMin().uge(br.getUnsignedMax())) return true;
    if (atLeast(a,br.getUnsignedMax().getZExtValue(),context)) return true;
    if (!context.edge && evolution.isKnownPredicateAt(ICmpInst::ICMP_UGE,
        evolution.getSCEV(a),evolution.getSCEV(b),context.at)) return true;
    return false;
  }
  bool bounded(llvm::Value *value, Context context) {
    using namespace llvm;
    if (++work>8192) return fail("analysis work exhausted");
    if (!bits(value) || bits(value)>64) return fail("unsupported numeric width");
    if (value==&input) return true;
    auto vr=range(value,context), nr=range(&input,context);
    if (vr.isEmptySet() || nr.isEmptySet() ||
        vr.getUnsignedMax().zextOrTrunc(64).ule(nr.getUnsignedMin())) return true;
    if (!context.edge && bits(value)==64 && evolution.isKnownPredicateAt(ICmpInst::ICMP_ULE,
        evolution.getSCEV(value),evolution.getSCEV(&input),context.at)) return true;
    if (auto *phi=dyn_cast<PHINode>(value)) {
      // Every external edge is checked. A repeated PHI is the induction
      // hypothesis only; each intervening arithmetic step must not increase.
      if (active.count(phi)) return true;
      std::set<BasicBlock *> incoming;
      active.insert(phi);
      for (unsigned i=0;i<phi->getNumIncomingValues();++i) {
        auto *pred=phi->getIncomingBlock(i);
        if (!incoming.insert(pred).second ||
            !bounded(phi->getIncomingValue(i),{pred->getTerminator(),phi->getParent()})) {
          active.erase(phi);return fail("unproved PHI incoming edge");
        }
      }
      active.erase(phi);return true;
    }
    if (isa<ZExtInst>(value) || isa<TruncInst>(value))
      return bounded(cast<Instruction>(value)->getOperand(0),context);
    if (auto *select=dyn_cast<SelectInst>(value))
      return bounded(select->getTrueValue(),context) && bounded(select->getFalseValue(),context);
    uint64_t decrement=0;
    if (auto *source=negativeAdd(value,decrement)) {
      if (!atLeast(source,decrement,context)) return fail("negative add may underflow");
      return bounded(source,context);
    }
    auto *op=dyn_cast<BinaryOperator>(value);
    if (!op) return fail("unproved numeric leaf");
    switch (op->getOpcode()) {
    case Instruction::Sub:
      if (!noUnderflow(op->getOperand(0),op->getOperand(1),context)) {
        std::string text;raw_string_ostream stream(text);
        stream<<"subtraction may underflow: ";op->print(stream);
        stream<<" lhs-min="<<range(op->getOperand(0),context).getUnsignedMin()
              <<" rhs-max="<<range(op->getOperand(1),context).getUnsignedMax();
        return fail(stream.str());
      }
      return bounded(op->getOperand(0),context);
    case Instruction::And:
      return bounded(op->getOperand(0),context) || bounded(op->getOperand(1),context);
    case Instruction::UDiv:
      if (auto *c=constant(op->getOperand(1));c && !c->isZero())
        return bounded(op->getOperand(0),context);
      break;
    case Instruction::LShr:
      if (auto *c=constant(op->getOperand(1));c && c->getValue().ult(bits(value)))
        return bounded(op->getOperand(0),context);
      break;
    default:break;
    }
    return fail("unsigned increase or unsupported arithmetic");
  }
public:
  UnsignedRemainingCountProof(llvm::Function &function, llvm::Argument &input,
      llvm::LazyValueInfo &ranges, llvm::ScalarEvolution &evolution,
      llvm::DominatorTree &dominators):function(function),input(input),ranges(ranges),
      evolution(evolution),dominators(dominators) {

  }
  bool holds() {
    work=0;refusal.clear();active.clear();lowerActive.clear();
    if (!input.getType()->isIntegerTy(64) || input.getParent()!=&function ||
        !function.getReturnType()->isIntegerTy(64)) return fail("requires scalar u64 input/result");
    bool returned=false;
    for (auto &block:function) if (dominators.isReachableFromEntry(&block))
      if (auto *ret=llvm::dyn_cast<llvm::ReturnInst>(block.getTerminator())) {
        returned=true;
        if (!bounded(ret->getReturnValue(),{ret})) return false;
      }
    if (returned) refusal.clear();
    return returned;
  }
  // Point-wise source fact. This neither describes memory authority nor adds
  // a runtime predicate. The remaining SSA value must exist at the access.
  bool holdsAt(llvm::Value *remaining, llvm::Instruction *at, uint64_t minimum=0) {
    work=0;refusal.clear();active.clear();lowerActive.clear();
    if (!remaining || !at || at->getFunction()!=&function ||
        input.getParent()!=&function || !input.getType()->isIntegerTy(64) ||
        !remaining->getType()->isIntegerTy(64) ||
        !dominators.isReachableFromEntry(at->getParent()))
      return fail("requires reachable scalar u64 point");
    if (auto *definition=llvm::dyn_cast<llvm::Instruction>(remaining))
      if (definition==at || definition->getFunction()!=&function ||
          !dominators.dominates(definition,at)) return fail("remaining unavailable at access");
    if (auto *argument=llvm::dyn_cast<llvm::Argument>(remaining))
      if (argument->getParent()!=&function) return fail("foreign remaining argument");
    if (!bounded(remaining,{at})) return false;
    if (!atLeast(remaining,minimum,{at})) return fail("unproved access lower bound");
    refusal.clear();return true;
  }
  llvm::StringRef reason() const { return refusal; }
};
} // namespace ebpfos
