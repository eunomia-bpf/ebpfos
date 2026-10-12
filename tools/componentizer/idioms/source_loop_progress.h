// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Passes/PassBuilder.h"
namespace ebpfos {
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
              isa<CmpInst>(inst) || isa<SelectInst>(inst) || isa<BranchInst>(inst);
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
