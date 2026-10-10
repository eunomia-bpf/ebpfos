// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/MapVector.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// A direct access based on this allocated array is defined only inside it.
// Refine the otherwise undefined index with an unsigned remainder of the
// actual extent, leaving every defined access and its ordering unchanged.
// Pointer escapes/further arithmetic and possibly wrapping GEPs do not supply
// this access-domain argument. No memory or pointer contract is introduced.
inline unsigned boundFixedGlobalArrayIndices(llvm::Function &function,
                                            llvm::ScalarEvolution &evolution) {
  using namespace llvm;
  if (!Triple(function.getParent()->getTargetTriple()).isBPF()) return 0;
  const auto &layout = function.getParent()->getDataLayout();
  SmallVector<GetElementPtrInst *, 8> geps;
  for (Instruction &instruction : instructions(function))
    if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction)) geps.push_back(gep);
  // Query loop ranges before modifying any expression used by the analysis.
  SmallVector<std::pair<GetElementPtrInst *, uint64_t>, 8> plans;
  struct CountPlan { llvm::ICmpInst *comparison; unsigned side; uint64_t count; };
  SmallVector<CountPlan, 4> countPlans;
  for (GetElementPtrInst *gep : geps) {
    auto *global = dyn_cast<GlobalVariable>(gep->getPointerOperand());
    auto *array = dyn_cast<ArrayType>(gep->getSourceElementType());
    if (!global || !global->hasDefinitiveInitializer() || global->isThreadLocal() ||
        global->getAddressSpace() || global->getValueType() != array || !array ||
        !array->getNumElements() || global->getSection().contains("percpu") ||
        gep->getNumIndices() < 2) continue;
    auto *zero = dyn_cast<ConstantInt>(gep->getOperand(1));
    Value *index = gep->getOperand(2);
    auto *integer = dyn_cast<IntegerType>(index->getType());
    Type *element = array->getElementType();
    if (!zero || !zero->isZero() || !integer || isa<Constant>(index) ||
        !element->isSized() || layout.getTypeAllocSize(element).isScalable()) continue;
    uint64_t stride = layout.getTypeAllocSize(element).getFixedValue();
    // A whole scalar cell keeps the existing access graph. An exact integer
    // field of a larger record may instead be read directly: its constant
    // displacement must stay wholly within one row of the actual allocation.
    bool fieldRead = gep->getNumIndices() > 2;
    Type *field = gep->getResultElementType();
    APInt displacement(layout.getIndexSizeInBits(0), 0);
    if (fieldRead) {
      if (layout.getIndexSizeInBits(0) != 64 ||
          !field->isIntegerTy() || field->getIntegerBitWidth() < 8 ||
          field->getIntegerBitWidth() > 64 ||
          !isPowerOf2_32(field->getIntegerBitWidth())) continue;
      MapVector<Value *, APInt> terms;
      if (!gep->collectOffset(layout, displacement.getBitWidth(), terms, displacement) ||
          terms.size() != 1 || terms.begin()->first != index ||
          terms.begin()->second != stride || displacement.isNegative() ||
          displacement.getZExtValue() >= stride ||
          layout.getTypeStoreSize(field) > stride - displacement.getZExtValue()) continue;
      for (unsigned i = 3; i < gep->getNumOperands(); ++i)
        if (!isa<ConstantInt>(gep->getOperand(i))) { field = nullptr; break; }
      if (!field) continue;
    }
    if (auto *record = dyn_cast<StructType>(element); record && !fieldRead) {
      if (record->getNumElements() != 1) continue;
      element = record->getElementType(0);
    }
    if (!stride || (!fieldRead && ((!element->isIntegerTy() && !element->isPointerTy()) ||
        stride > 8 || layout.getTypeStoreSize(element) != stride))) continue;
    unsigned width = integer->getBitWidth();
    unsigned pointerWidth = layout.getIndexSizeInBits(0);
    if (width > pointerWidth || width > 64 ||
        APInt(width, array->getNumElements()).getZExtValue() != array->getNumElements() ||
        APInt(width, array->getNumElements()).isNegative()) continue;
    // KnownBits rounds a non-power-of-two remainder's range up to its bit
    // mask. Recognize the exact divisor as well, so repeated runs are stable.
    if (auto *remainder = dyn_cast<BinaryOperator>(index);
        remainder && remainder->getOpcode() == Instruction::URem)
      if (auto *divisor = dyn_cast<ConstantInt>(remainder->getOperand(1));
          divisor && divisor->getZExtValue() <= array->getNumElements()) continue;
    if (computeKnownBits(index, layout, 0, nullptr, gep).getMaxValue().ult(
          APInt(width, array->getNumElements()))) continue;
    // Non-inbounds GEP arithmetic may wrap back into the same allocation.
    // The signed index range, scaling and displacement must not wrap; an
    // inbounds GEP already requires that for a defined executed access.
    unsigned significant = width - ComputeNumSignBits(index, layout, 0, nullptr, gep) + 1;
    if (!gep->isInBounds() && significant + Log2_64_Ceil(stride) >= pointerWidth) {
      // Loop induction often has a narrower signed range than KnownBits can
      // express. Use LLVM's range, with checked scaling and displacement,
      // solely to establish the same nonwrapping access-domain requirement.
      ConstantRange range = evolution.getSignedRange(evolution.getSCEV(index));
      bool overflow = false;
      APInt scale(pointerWidth, stride);
      if (scale.isNegative()) continue;
      APInt low = range.getSignedMin().sextOrTrunc(pointerWidth).smul_ov(scale, overflow);
      if (overflow) continue;
      APInt high = range.getSignedMax().sextOrTrunc(pointerWidth).smul_ov(scale, overflow);
      if (overflow) continue;
      low = low.sadd_ov(displacement, overflow);
      if (overflow) continue;
      high = high.sadd_ov(displacement, overflow);
      if (overflow) continue;
    }
    SmallVector<Value *, 8> pending{gep};
    SmallPtrSet<Value *, 16> seen;
    bool accessed = false, supported = true;
    SmallVector<LoadInst *, 4> directIntegerReads;
    while (!pending.empty() && supported) {
      Value *value = pending.pop_back_val();
      if (!seen.insert(value).second) continue;
      for (Use &use : value->uses()) {
        User *user = use.getUser();
        if (auto *load = dyn_cast<LoadInst>(user); load &&
            &use == &load->getOperandUse(0) && !load->isAtomic() &&
            (load->getType()->isIntegerTy() || load->getType()->isPointerTy()) &&
            (fieldRead ? load->getType() == field :
             layout.getTypeStoreSize(load->getType()) == stride)) {
          accessed = true;
          if (value == gep && load->getType()->isIntegerTy()) directIntegerReads.push_back(load);
          continue;
        }
        if (fieldRead) { supported = false; break; }
        if (auto *store = dyn_cast<StoreInst>(user); store &&
            &use == &store->getOperandUse(1) && !store->isAtomic() &&
            (store->getValueOperand()->getType()->isIntegerTy() ||
             store->getValueOperand()->getType()->isPointerTy()) &&
            layout.getTypeStoreSize(store->getValueOperand()->getType()) == stride) {
          accessed = true; continue;
        }
        if (auto *select = dyn_cast<SelectInst>(user); select && select->getType()->isPointerTy()) {
          pending.push_back(select); continue;
        }
        if (auto *phi = dyn_cast<PHINode>(user); phi && phi->getType()->isPointerTy()) {
          pending.push_back(phi); continue;
        }
        supported = false; break;
      }
    }
    if (!supported || !accessed) continue;
    plans.emplace_back(gep, array->getNumElements());
    // A zero-based unit-step loop that reads this row in its header before
    // any branch cannot execute beyond the allocation on a defined path.
    // Limit its existing scalar exit count to that extent. Early exits and
    // all defined return values remain unchanged; no memory operation moves.
    auto *counter = dyn_cast<PHINode>(index);
    auto *recurrence = dyn_cast<SCEVAddRecExpr>(evolution.getSCEV(index));
    if (directIntegerReads.empty() || !counter || !recurrence) continue;
    const Loop *loop = recurrence->getLoop();
    if (!llvm::any_of(directIntegerReads, [&](LoadInst *read) {
          return isGuaranteedToExecuteForEveryIteration(read, loop);
        })) continue;
    BasicBlock *header = loop->getHeader(), *latch = loop->getLoopLatch();
    BasicBlock *preheader = loop->getLoopPredecessor();
    if (!latch || !preheader || gep->getParent() != header ||
        counter->getParent() != header || counter->getNumIncomingValues() != 2) continue;
    auto *initial = dyn_cast<ConstantInt>(counter->getIncomingValueForBlock(preheader));
    auto *advance = dyn_cast<BinaryOperator>(counter->getIncomingValueForBlock(latch));
    if (!initial || !initial->isZero() || !advance ||
        advance->getOpcode() != Instruction::Add || advance->getOperand(0) != counter) continue;
    auto *step = dyn_cast<ConstantInt>(advance->getOperand(1));
    auto *branch = dyn_cast<BranchInst>(latch->getTerminator());
    if (!step || !step->isOne() || !branch || !branch->isConditional()) continue;
    auto *comparison = dyn_cast<ICmpInst>(branch->getCondition());
    if (!comparison) continue;
    unsigned side = comparison->getOperand(0) == advance ? 1 : 0;
    auto predicate = comparison->getPredicate();
    if (!comparison->isEquality() && predicate != (side == 1 ? ICmpInst::ICMP_UGE : ICmpInst::ICMP_ULE) &&
        predicate != (side == 1 ? ICmpInst::ICMP_ULT : ICmpInst::ICMP_UGT)) continue;
    unsigned exitSide = predicate == ICmpInst::ICMP_EQ ||
        predicate == ICmpInst::ICMP_UGE || predicate == ICmpInst::ICMP_ULE ? 0 : 1;
    if (loop->contains(branch->getSuccessor(exitSide)) ||
        branch->getSuccessor(1 - exitSide) != header) continue;
    Value *end = comparison->getOperand(side);
    if (comparison->getOperand(1 - side) != advance || !loop->isLoopInvariant(end) ||
        evolution.getUnsignedRange(evolution.getSCEV(end)).getUnsignedMax().ule(
            APInt(width, array->getNumElements()))) continue;
    auto existing = llvm::find_if(countPlans, [&](const CountPlan &plan) {
      return plan.comparison == comparison;
    });
    if (existing == countPlans.end()) countPlans.push_back({comparison, side, array->getNumElements()});
    else existing->count = std::min(existing->count, array->getNumElements());
  }
  for (auto [comparison, side, count] : countPlans) {
    Value *end = comparison->getOperand(side);
    IRBuilder<> builder(comparison); builder.SetCurrentDebugLocation(comparison->getDebugLoc());
    auto *limit = ConstantInt::get(cast<IntegerType>(end->getType()), count);
    Value *bounded = builder.CreateBinaryIntrinsic(Intrinsic::umin, end, limit,
        nullptr, "array.loop.count");
    // If an unguarded zero count entered the source do-loop, equality would
    // never terminate before an early exit or an undefined row access. Keep
    // that entire defined prefix instead of terminating after its first row.
    if (comparison->isEquality())
      bounded = builder.CreateSelect(builder.CreateICmpEQ(end, ConstantInt::get(end->getType(), 0)),
          limit, bounded, "array.nonzero.count");
    comparison->setOperand(side, bounded);
    bool exitsWhenTrue = comparison->getPredicate() == ICmpInst::ICMP_EQ ||
        comparison->getPredicate() == ICmpInst::ICMP_UGE || comparison->getPredicate() == ICmpInst::ICMP_ULE;
    comparison->setPredicate(side == 1 ?
        (exitsWhenTrue ? ICmpInst::ICMP_UGE : ICmpInst::ICMP_ULT) :
        (exitsWhenTrue ? ICmpInst::ICMP_ULE : ICmpInst::ICMP_UGT));
    errs() << "FIXED_ARRAY_LOOP_COUNT " << function.getName() << " elements=" << count << '\n';
  }
  for (auto [gep, count] : plans) {
    Value *index = gep->getOperand(2);
    IRBuilder<> builder(gep); builder.SetCurrentDebugLocation(gep->getDebugLoc());
    gep->setOperand(2, builder.CreateURem(index, ConstantInt::get(cast<IntegerType>(index->getType()),
        count), "array.access.index"));
    errs() << "FIXED_ARRAY_INDEX " << function.getName() << " global="
           << gep->getPointerOperand()->getName() << " elements=" << count << '\n';
  }
  return plans.size();
}
} // namespace ebpfos
