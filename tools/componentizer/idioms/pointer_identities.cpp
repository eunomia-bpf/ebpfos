// SPDX-License-Identifier: GPL-2.0-only
// Reuse a dominating pointer when scalar evolution proves an exact identity.
#include "pointer_ssa_origin.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
using namespace llvm;
namespace {
// Keep the first access through a joined pointer on its incoming edges.
// The two addresses can have different verifier types even when the field
// offset agrees. Execute exactly one access after the original branch.
bool separateAccess(Instruction *access, SelectInst *choice = nullptr) {
  // Look through pure calculations only. In particular, never move an
  // access ahead of a call, a memory operation or a control transfer.
  if (choice && isa<GetElementPtrInst>(access))
    access = access->getNextNonDebugInstruction();
  while (!choice && isa<BinaryOperator, CastInst, CmpInst, SelectInst, GetElementPtrInst>(access) &&
         isSafeToSpeculativelyExecute(access))
    access = access->getNextNonDebugInstruction();
  auto *load = dyn_cast<LoadInst>(access);
  auto *store = dyn_cast<StoreInst>(access);
  if (!(load && load->isSimple()) && !(store && store->isSimple())) return false;
  Value *address = load ? load->getPointerOperand() : store->getPointerOperand();
  auto *field = dyn_cast<GetElementPtrInst>(address);
  if (field && (field->getParent() != access->getParent() || !field->hasOneUse() ||
                !field->hasAllConstantIndices())) return false;
  Value *root = field ? field->getPointerOperand() : address;
  if (choice) {
    if (choice->getNextNonDebugInstruction() != (field ? field : access)) return false;
    if (choice != root || !choice->hasOneUse() || !choice->getCondition()->hasOneUse() ||
        choice->getTrueValue() == choice->getFalseValue()) return false;
    // Resolve the existing selection once. Freezing its condition prevents
    // the new branch from introducing undefined behavior on poison.
    IRBuilder<> builder(choice);
    auto *condition = builder.CreateFreeze(choice->getCondition());
    Instruction *yes, *no;
    SplitBlockAndInsertIfThenElse(condition, choice, &yes, &no);
    auto *selected = PHINode::Create(choice->getType(), 2, "selected.base", choice);
    selected->addIncoming(choice->getTrueValue(), yes->getParent());
    selected->addIncoming(choice->getFalseValue(), no->getParent());
    choice->replaceAllUsesWith(selected);
    choice->eraseFromParent();
    root = selected;
  }
  auto &block = *access->getParent();
  auto *phi = dyn_cast<PHINode>(root);
  if (!phi || phi->getParent() != &block || phi->getNumIncomingValues() != 2 ||
      phi->getIncomingBlock(0) == phi->getIncomingBlock(1) || phi->hasConstantValue()) return false;
  if (store)
    if (auto *source = dyn_cast<Instruction>(store->getValueOperand());
        source && source->getParent() == &block) return false;
  BasicBlock *edges[] = {phi->getIncomingBlock(0), phi->getIncomingBlock(1)};
  for (auto *edge : edges) {
    auto *branch = dyn_cast<BranchInst>(edge->getTerminator());
    // A conditional backedge gets its own block below. Never issue the
    // next iteration's access on the exit path.
    if (!branch || (edge == &block && branch->isUnconditional())) return false;
  }

  for (auto *&edge : edges)
    if (!edge->getSingleSuccessor()) edge = SplitEdge(edge, &block);
  PHINode *result = load ? PHINode::Create(load->getType(), 2, "field.value", &block.front()) : nullptr;
  for (auto *edge : edges) {
    Value *base = phi->getIncomingValueForBlock(edge);
    if (field) {
      auto *copy = field->clone();
      copy->setOperand(0, base);
      copy->insertBefore(edge->getTerminator());
      base = copy;
    }
    auto *copy = access->clone();
    copy->setOperand(load ? LoadInst::getPointerOperandIndex() : StoreInst::getPointerOperandIndex(), base);
    copy->insertBefore(edge->getTerminator());
    if (result) result->addIncoming(copy, edge);
  }
  if (load) load->replaceAllUsesWith(result);
  access->eraseFromParent();
  if (field) field->eraseFromParent();
  if (phi->use_empty()) phi->eraseFromParent();
  return true;
}

struct PointerIdentities : PassInfoMixin<PointerIdentities> {
  PreservedAnalyses run(Function &function, FunctionAnalysisManager &analyses) {
    auto &evolution = analyses.getResult<ScalarEvolutionAnalysis>(function);
    auto &dominators = analyses.getResult<DominatorTreeAnalysis>(function);
    const auto &layout = function.getParent()->getDataLayout();
    struct Plan { GetElementPtrInst *gep; WeakTrackingVH origin; };
    SmallVector<Plan> plans;
    for (auto &inst : instructions(function)) {
      auto *gep = dyn_cast<GetElementPtrInst>(&inst);
      if (!gep || layout.isNonIntegralPointerType(gep->getType()) ||
          layout.getPointerTypeSizeInBits(gep->getType()) != layout.getIndexTypeSizeInBits(gep->getType())) continue;
      auto *expression = dyn_cast<SCEVUnknown>(evolution.getSCEV(gep));
      Value *origin = expression ? expression->getValue() : nullptr;
      if (!origin || origin == gep || origin->getType() != gep->getType()) continue;
      if (auto *definition = dyn_cast<Instruction>(origin)) if (!dominators.dominates(definition, gep)) continue;
      SmallPtrSet<Value *, 32> seen;
      bool rooted = false;
      if (!ebpfos::sameOrigin(gep, origin, seen, rooted) || !rooted) continue;
      plans.push_back({gep, origin});
    }
    for (auto plan : plans) {
      plan.gep->replaceAllUsesWith(plan.origin); plan.gep->eraseFromParent();
      errs() << "pointer_identity " << function.getName() << '\n';
    }
    bool changed = !plans.empty();
    for (BasicBlock &block : function)
      if (!block.phis().empty() && separateAccess(block.getFirstNonPHIOrDbg())) changed = true;
    SmallVector<SelectInst *> choices;
    for (auto &inst : instructions(function))
      if (auto *choice = dyn_cast<SelectInst>(&inst); choice && choice->getType()->isPointerTy())
        choices.push_back(choice);
    for (auto *choice : choices)
      if (separateAccess(choice->getNextNonDebugInstruction(), choice)) changed = true;
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "pointer-identities", LLVM_VERSION_STRING, [](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name, FunctionPassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
      if (name != "ebpfos-pointer-identities") return false;
      passes.addPass(PointerIdentities()); return true;
    });
  }};
}
