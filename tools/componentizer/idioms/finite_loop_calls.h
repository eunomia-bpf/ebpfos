// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/Analysis/OptimizationRemarkEmitter.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/LoopSimplify.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
#include "llvm/Transforms/Utils/UnrollLoop.h"
#include "llvm/Support/KnownBits.h"
#include "stock_helper_reads.h"

namespace ebpfos {
// Ordinary constant-argument inlining exposes a source bound which the
// general interface lacks. Never strengthen the general function's ABI.
struct FiniteLoopCalls : llvm::PassInfoMixin<FiniteLoopCalls> {
  static bool finite(llvm::Function &function, llvm::FunctionAnalysisManager &analyses) {
    using namespace llvm;
    auto &loops = analyses.getResult<LoopAnalysis>(function);
    auto &evolution = analyses.getResult<ScalarEvolutionAnalysis>(function);
    auto all = loops.getLoopsInPreorder();
    if (all.empty()) return false;
    for (Loop *loop : all) {
      auto *maximum = dyn_cast<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(loop));
      // Selection policy for code size and proof work, not a source work cap.
      if (!maximum || maximum->getAPInt().ugt(1024)) return false;
    }
    return true;
  }

  static unsigned describeBounds(llvm::Function &function,
                                 llvm::FunctionAnalysisManager &analyses) {
    using namespace llvm;
    auto &loops = analyses.getResult<LoopAnalysis>(function);
    auto &evolution = analyses.getResult<ScalarEvolutionAnalysis>(function);
    struct Bound { Loop *loop; BranchInst *branch; uint64_t maximum; unsigned continuing; };
    SmallVector<Bound, 8> bounds;
    for (Loop *loop : loops.getLoopsInPreorder()) {
      auto *latch = loop->getLoopLatch();
      auto *branch = latch ? dyn_cast<BranchInst>(latch->getTerminator()) : nullptr;
      if (!branch || !branch->isConditional()) continue;
      unsigned continuing = branch->getSuccessor(0) == loop->getHeader() ? 0 : 1;
      if (branch->getSuccessor(continuing) != loop->getHeader() ||
          loop->contains(branch->getSuccessor(1 - continuing))) continue;
      auto *maximum = dyn_cast<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(loop));
      if (!maximum || maximum->getAPInt().ugt(1024)) continue;
      bounds.push_back({loop, branch, maximum->getAPInt().getZExtValue(), continuing});
    }
    // Obtain every source proof before editing the function. A header visit
    // numbered k can take the backedge only when k < the proved maximum.
    // Thus this additional predicate never changes a defined source path.
    for (auto bound : bounds) {
      auto &dominance = analyses.getResult<DominatorTreeAnalysis>(function);
      auto &assumptions = analyses.getResult<AssumptionAnalysis>(function);
      simplifyLoop(bound.loop, &dominance, &loops, &evolution, &assumptions, nullptr, false);
      if (!bound.loop->getLoopPreheader()) continue;
      IRBuilder<> builder(bound.branch);
      builder.SetCurrentDebugLocation(bound.branch->getDebugLoc());
      auto *iteration = PHINode::Create(builder.getInt64Ty(), 2, "source.iteration",
                                       &*bound.loop->getHeader()->begin());
      iteration->addIncoming(builder.getInt64(0), bound.loop->getLoopPreheader());
      auto *next = builder.CreateAdd(iteration, builder.getInt64(1));
      iteration->addIncoming(next, bound.loop->getLoopLatch());
      Value *source = bound.branch->getCondition();
      if (bound.continuing) source = builder.CreateNot(source);
      Value *again = builder.CreateAnd(source,
          builder.CreateICmpULT(iteration, builder.getInt64(bound.maximum)));
      if (bound.continuing) again = builder.CreateNot(again);
      bound.branch->setCondition(again);
    }
    return bounds.size();
  }

  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &analyses) {
    using namespace llvm;
    auto &functions = analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    SmallVector<WeakTrackingVH, 32> calls;
    for (Function &function : module) if (!function.isDeclaration())
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallInst>(&instruction)) calls.push_back(call);
    SmallPtrSet<Function *, 16> changed;
    for (auto &handle : calls) {
      auto *call = dyn_cast_or_null<CallInst>(handle);
      if (!call) continue;
      Function *source = call->getCalledFunction();
      if (!source || source->isDeclaration() || source->empty() || source->isVarArg() ||
          source == call->getFunction() || source->isInterposable() ||
          call->isMustTailCall() || call->hasOperandBundles() || call->isConvergent() ||
          call->cannotDuplicate() || source->hasFnAttribute(Attribute::NoDuplicate) ||
          source->hasFnAttribute(Attribute::Convergent) ||
          call->getFunctionType() != source->getFunctionType() ||
          call->getCallingConv() != source->getCallingConv()) continue;
      unsigned size = 0;
      bool recursive = false, openCall = false;
      for (Instruction &instruction : instructions(source)) {
        if (!isa<DbgInfoIntrinsic>(instruction)) ++size;
        if (auto *inner = dyn_cast<CallBase>(&instruction)) {
          recursive |= inner->getCalledOperand()->stripPointerCastsAndAliases() == source;
          // Inlining an open callback after image target discovery moves its
          // unresolved obligation into a previously compilable caller. Keep
          // the real helper edge until its targets are lowered. A matched
          // stock scalar helper already has its checked target and ABI.
          openCall |= !inner->isInlineAsm() &&
            !isa<Function>(inner->getCalledOperand()->stripPointerCastsAndAliases()) &&
            !stockScalarHelperRead(*inner);
        }
      }
      if (size > 192 || recursive || openCall ||
          functions.getResult<LoopAnalysis>(*source).empty() || finite(*source, functions)) continue;
      bool literal = false;
      for (Value *argument : call->args())
        literal |= isa<ConstantInt>(argument) && argument->getType()->getIntegerBitWidth() <= 64;
      if (!literal) continue;
      ValueToValueMapTy values;
      Function *trial = CloneFunction(source, values);
      for (unsigned i = 0; i < call->arg_size(); ++i)
        if (auto *constant = dyn_cast<ConstantInt>(call->getArgOperand(i));
            constant && constant->getBitWidth() <= 64)
          trial->getArg(i)->replaceAllUsesWith(constant);
      bool bounded = finite(*trial, functions);
      functions.clear(*trial, trial->getName());
      trial->eraseFromParent();
      if (!bounded) continue;
      Function *caller = call->getFunction();
      std::string name = source->getName().str();
      InlineFunctionInfo info;
      if (!InlineFunction(*call, info).isSuccess()) continue;
      functions.invalidate(*caller, PreservedAnalyses::none());
      changed.insert(caller);
      errs() << "finite_loop_call " << caller->getName() << " callee=" << name << '\n';
    }
    for (Function *function : changed) {
      function->setMetadata("ebpfos.finite-loop-calls", MDNode::get(module.getContext(), {}));
    }
    return changed.empty() ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
// Run after the ordinary optimizer, which may discard a redundant predicate.
// The marker selects callers changed by inlining; it grants no source bound.
struct FiniteLoopCallBounds : llvm::PassInfoMixin<FiniteLoopCallBounds> {
  static unsigned normalizeShiftGuards(llvm::Function &function,
                                        llvm::FunctionAnalysisManager &analyses) {
    using namespace llvm;
    auto &dominance = analyses.getResult<DominatorTreeAnalysis>(function);
    auto &assumptions = analyses.getResult<AssumptionAnalysis>(function);
    auto &values = analyses.getResult<LazyValueAnalysis>(function);
    SmallVector<ICmpInst *, 16> comparisons;
    for (Instruction &instruction : instructions(function))
      if (auto *comparison = dyn_cast<ICmpInst>(&instruction)) comparisons.push_back(comparison);
    unsigned changed = 0;
    for (ICmpInst *comparison : comparisons) {
      if (comparison->getPredicate() != ICmpInst::ICMP_ULT) continue;
      auto *shift = dyn_cast<BinaryOperator>(comparison->getOperand(0));
      auto *limit = dyn_cast<ConstantInt>(comparison->getOperand(1));
      if (!shift || shift->getOpcode() != Instruction::Shl || !limit || limit->isZero()) continue;
      auto *amount = dyn_cast<ConstantInt>(shift->getOperand(1));
      unsigned width = limit->getBitWidth();
      if (!amount || amount->isZero() || amount->getValue().uge(width) || width > 64) continue;
      unsigned bits = amount->getZExtValue();
      Value *index = shift->getOperand(0);
      KnownBits known = computeKnownBits(index, function.getParent()->getDataLayout(),
                                         0, &assumptions, comparison, &dominance);
      IRBuilder<> builder(comparison);
      builder.SetCurrentDebugLocation(comparison->getDebugLoc());
      // For every w-bit x, (x << s) < N iff
      // (x & (2^(w-s)-1)) < ceil(N / 2^s). Preserve source wrap exactly.
      // Elide the mask only with a source proof that those high bits are zero.
      APInt mask = APInt::getLowBitsSet(width, width - bits);
      auto range = values.getConstantRange(index, comparison, false);
      if (known.countMinLeadingZeros() < bits && range.getUnsignedMax().ugt(mask))
        index = builder.CreateAnd(index, ConstantInt::get(index->getType(),
            mask), "source.shift.index");
      APInt rounded = (limit->getValue() - 1).lshr(bits) + 1;
      comparison->setOperand(0, index);
      comparison->setOperand(1, ConstantInt::get(index->getType(), rounded));
      ++changed;
    }
    return changed;
  }
  static unsigned unrollSmall(llvm::Function &function, llvm::FunctionAnalysisManager &analyses) {
    using namespace llvm;
    auto &loops = analyses.getResult<LoopAnalysis>(function);
    auto &evolution = analyses.getResult<ScalarEvolutionAnalysis>(function);
    auto &dominance = analyses.getResult<DominatorTreeAnalysis>(function);
    auto &assumptions = analyses.getResult<AssumptionAnalysis>(function);
    auto &target = analyses.getResult<TargetIRAnalysis>(function);
    auto &remarks = analyses.getResult<OptimizationRemarkEmitterAnalysis>(function);
    SmallVector<std::pair<Loop *, unsigned>, 8> plans;
    for (Loop *loop : loops.getLoopsInPreorder()) {
      if (!loop->getSubLoops().empty()) continue;
      auto *maximum = dyn_cast<SCEVConstant>(evolution.getConstantMaxBackedgeTakenCount(loop));
      if (!maximum || maximum->getAPInt().ugt(1024)) continue;
      unsigned count = maximum->getAPInt().getZExtValue() + 1, size = 0;
      bool duplicatable = true;
      for (BasicBlock *block : loop->blocks()) for (Instruction &instruction : *block) {
        if (isa<DbgInfoIntrinsic>(instruction)) continue;
        ++size;
        if (auto *call = dyn_cast<CallBase>(&instruction))
          duplicatable &= !call->cannotDuplicate() && !call->isConvergent();
      }
      // Ordinary source unrolling avoids backend pointer strength reduction
      // losing the bounded index relation. Every original early exit stays.
      if (duplicatable && size <= 4096 / count) plans.emplace_back(loop, count);
    }
    unsigned changed = 0;
    for (auto [loop, count] : plans) {
      simplifyLoop(loop, &dominance, &loops, &evolution, &assumptions, nullptr, false);
      if (!loop->isLoopSimplifyForm()) continue;
      formLCSSARecursively(*loop, dominance, &loops, &evolution);
      auto result = UnrollLoop(loop, {count, true, false, false, false, false},
          &loops, &evolution, &dominance, &assumptions, &target, &remarks, true);
      if (result != LoopUnrollResult::Unmodified) ++changed;
    }
    return changed;
  }
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &analyses) {
    using namespace llvm;
    auto &functions = analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    bool changed = false;
    for (Function &function : module) if (!function.isDeclaration() &&
        function.getMetadata("ebpfos.finite-loop-calls")) {
      unsigned bounds = FiniteLoopCalls::describeBounds(function, functions);
      functions.invalidate(function, PreservedAnalyses::none());
      unsigned unrolled = unrollSmall(function, functions);
      functions.invalidate(function, PreservedAnalyses::none());
      unsigned guards = normalizeShiftGuards(function, functions);
      function.setMetadata("ebpfos.finite-loop-calls", nullptr);
      functions.invalidate(function, PreservedAnalyses::none());
      errs() << "finite_loop_call_bounds " << function.getName() << " loops=" << bounds
             << " unrolled=" << unrolled << " shift_guards=" << guards << '\n';
      changed = true;
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace ebpfos
