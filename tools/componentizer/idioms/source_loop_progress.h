// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/Passes/PassBuilder.h"
namespace ebpfos {
// An empty operand binding may move values into its indirect output operand,
// even though it has no machine instructions. Only private scalar operands
// can make that operation irrelevant to observable loop progress.
inline bool emptyScalarOperandBinding(llvm::CallBase &call) {
  using namespace llvm;
  auto *assembly = dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly || !isa<CallInst>(call) || !call.getType()->isVoidTy() ||
      assembly->hasSideEffects() || assembly->isAlignStack() || assembly->canThrow() ||
      !assembly->getAsmString().empty()) return false;
  auto constraints = assembly->ParseConstraints();
  if (constraints.empty() && !assembly->getConstraintString().empty()) return false;
  SmallVector<int, 8> operands(constraints.size(), -1);
  unsigned next = 0;
  for (unsigned i = 0; i < constraints.size(); ++i) {
    auto &constraint = constraints[i];
    if (constraint.isMultipleAlternative) return false;
    if (constraint.Type == InlineAsm::isClobber)
      for (const auto &code : constraint.Codes) if (code == "{memory}") return false;
    if (!constraint.hasArg()) continue;
    if (next == call.arg_size()) return false;
    operands[i] = next++;
    Value *argument = call.getArgOperand(operands[i]);
    if (argument->getType()->isPointerTy()) {
      auto *local = dyn_cast<AllocaInst>(argument);
      if (!constraint.isIndirect || !local || !local->isStaticAlloca() ||
          !local->getAllocatedType()->isIntegerTy() ||
          local->getAllocatedType()->getIntegerBitWidth() > 64) return false;
      auto *count = dyn_cast<ConstantInt>(local->getArraySize());
      if (!count || !count->isOne()) return false;
    } else if (constraint.isIndirect || !argument->getType()->isIntegerTy() ||
               argument->getType()->getIntegerBitWidth() > 64) return false;
  }
  if (next != call.arg_size()) return false;
  for (unsigned i = 0; i < constraints.size(); ++i) {
    auto &constraint = constraints[i];
    if (constraint.Type != InlineAsm::isOutput) continue;
    if (!constraint.isIndirect || operands[i] < 0 || !constraint.hasMatchingInput() ||
        unsigned(constraint.MatchingInput) >= operands.size() ||
        operands[constraint.MatchingInput] < 0) return false;
    auto *local = cast<AllocaInst>(call.getArgOperand(operands[i]));
    if (call.getArgOperand(operands[constraint.MatchingInput])->getType() !=
        local->getAllocatedType()) return false;
  }
  return true;
}
inline bool privateProgressScalar(llvm::Value *address) {
  using namespace llvm;
  auto *local = dyn_cast<AllocaInst>(address);
  if (!local || !local->isStaticAlloca() || !local->getAllocatedType()->isIntegerTy() ||
      local->getAllocatedType()->getIntegerBitWidth() > 64) return false;
  auto *count = dyn_cast<ConstantInt>(local->getArraySize());
  if (!count || !count->isOne()) return false;
  for (User *user : local->users()) {
    if (isa<DbgInfoIntrinsic>(user)) continue;
    if (auto *intrinsic = dyn_cast<IntrinsicInst>(user);
        intrinsic && (intrinsic->getIntrinsicID() == Intrinsic::lifetime_start ||
                      intrinsic->getIntrinsicID() == Intrinsic::lifetime_end)) continue;
    if (auto *load = dyn_cast<LoadInst>(user)) {
      if (load->getPointerOperand() == local && !load->isVolatile() && !load->isAtomic() &&
          load->getType() == local->getAllocatedType()) continue;
    }
    if (auto *store = dyn_cast<StoreInst>(user)) {
      if (store->getPointerOperand() == local && !store->isVolatile() && !store->isAtomic() &&
          store->getValueOperand()->getType() == local->getAllocatedType()) continue;
    }
    if (auto *call = dyn_cast<CallBase>(user); call && emptyScalarOperandBinding(*call)) continue;
    return false;
  }
  return true;
}
inline bool privateProgressOperation(llvm::Instruction &instruction) {
  using namespace llvm;
  if (auto *load = dyn_cast<LoadInst>(&instruction))
    return !load->isVolatile() && !load->isAtomic() && privateProgressScalar(load->getPointerOperand());
  if (auto *store = dyn_cast<StoreInst>(&instruction))
    return !store->isVolatile() && !store->isAtomic() && privateProgressScalar(store->getPointerOperand());
  auto *call = dyn_cast<CallBase>(&instruction);
  if (!call || !emptyScalarOperandBinding(*call)) return false;
  for (Value *argument : call->args())
    if (argument->getType()->isPointerTy() && !privateProgressScalar(argument)) return false;
  return true;
}
// Capture this before effect lowering. A progress promise on a source loop
// with observable iteration effects does not exclude an infinite execution.
inline unsigned markSourcePureProgress(llvm::Function &function) {
  using namespace llvm;
  DominatorTree dominance(function); LoopInfo loops(dominance);
  unsigned marked = 0;
  for (Loop *loop : loops.getLoopsInPreorder()) {
    if (loop->getNumBlocks() != 1) continue;
    auto *header = loop->getHeader();
    auto *term = header->getTerminator();
    auto *metadata = term->getMetadata(LLVMContext::MD_loop);
    bool promised = false;
    if (metadata) for (unsigned i = 1; i < metadata->getNumOperands(); ++i) {
      auto *option = dyn_cast_or_null<MDNode>(metadata->getOperand(i));
      auto *name = option && option->getNumOperands() ? dyn_cast<MDString>(option->getOperand(0)) : nullptr;
      promised |= name && name->getString() == "llvm.loop.mustprogress";
    }
    if (!promised) continue;
    bool pure = true;
    for (Instruction &inst : *header) {
      if (isa<DbgInfoIntrinsic>(inst)) continue;
      // Even a readonly/speculatable call is excluded: its source effect
      // must not be erased and then mistaken for pure loop progress.
      pure &= isa<PHINode>(inst) || isa<BinaryOperator>(inst) || isa<CastInst>(inst) ||
              isa<CmpInst>(inst) || isa<SelectInst>(inst) || isa<BranchInst>(inst) ||
              privateProgressOperation(inst);
    }
    if (!pure) continue;
    term->setMetadata("ebpfos.source.pure-progress", MDNode::get(function.getContext(), {}));
    ++marked;
  }
  return marked;
}
struct SourcePureProgress : llvm::PassInfoMixin<SourcePureProgress> {
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
    unsigned marked = 0;
    for (llvm::Function &function : module) if (!function.isDeclaration()) marked += markSourcePureProgress(function);
    if (marked) llvm::errs() << "SOURCE_PURE_PROGRESS loops=" << marked << '\n';
    return marked ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
  }
};
}
