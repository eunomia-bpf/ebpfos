// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "../plan/asm_lifter.h"
#include <llvm/ADT/PostOrderIterator.h>
#include <llvm/Analysis/AssumptionCache.h>
#include <llvm/Analysis/CFG.h>
#include <llvm/Analysis/LoopInfo.h>
#include <llvm/Analysis/ScalarEvolution.h>
#include <llvm/Analysis/TargetLibraryInfo.h>
#include <llvm/IR/Dominators.h>
#include <llvm/IR/Operator.h>
#include <set>
#include <functional>
#include <string>
#include <vector>

namespace ebpfos::scope {
struct ProtocolLoops {
  unsigned loops = 0, finite = 0, observed = 0, atomic = 0, walks = 0, unknown = 0;
  unsigned assemblyAtomic = 0;
  // Reporting only; an exit in a known loop does not explain an unknown one.
  unsigned callExits = 0, assemblyExits = 0;
  unsigned unknownCallExits = 0, unknownAssemblyExits = 0;
  bool irreducible = false, debug = false, conflicting = false, existing = false;
  bool eligible() const {
    return loops && !unknown && !irreducible && debug && !conflicting &&
        (observed || atomic || walks);
  }
};

// Keep this selection deliberately narrower than arbitrary memory-dependent
// exits. An ordinary scalar load may have been hoisted or may be a saved
// private value. None of these source shapes proves protocol progress: mode E
// explicitly assumes the native protocol's progress, and changes metadata only.
inline ProtocolLoops protocolLoops(llvm::Function &function) {
  using namespace llvm;
  ProtocolLoops result;
  auto *scope = function.getSubprogram(); result.debug = scope != nullptr;
  auto *annotations = scope ? dyn_cast_or_null<MDNode>(scope->getRawAnnotations()) : nullptr;
  if (annotations) for (const auto &operand : annotations->operands()) {
    auto *tag = dyn_cast_or_null<MDNode>(operand.get());
    if (!tag || tag->getNumOperands() != 2) continue;
    auto *kind = dyn_cast<MDString>(tag->getOperand(0));
    auto *value = dyn_cast<MDString>(tag->getOperand(1));
    if (kind && value && kind->getString() == "btf_decl_tag" &&
        value->getString().starts_with("loop:")) {
      result.conflicting = true;
      result.existing |= value->getString() == "loop:kernel_protocol";
    }
  }
  DominatorTree tree(function); LoopInfo forest(tree);
  ReversePostOrderTraversal<Function *> order(&function);
  result.irreducible = containsIrreducibleCFG<BasicBlock *>(order, forest);
  if(forest.empty())return result;
  TargetLibraryInfoImpl implementation(Triple(function.getParent()->getTargetTriple()));
  TargetLibraryInfo library(implementation); AssumptionCache assumptions(function);
  ScalarEvolution evolution(function, library, assumptions, tree, forest);
  for (Loop *loop : forest.getLoopsInPreorder()) {
    ++result.loops;
    if (evolution.getSmallConstantMaxTripCount(loop)) { ++result.finite; continue; }
    SmallVector<BasicBlock *, 8> exits; loop->getExitingBlocks(exits);
    SmallPtrSet<Value *, 32> dependencies;
    SmallVector<Value *, 16> pending;
    bool callExit = false, assemblyExit = false;
    for (auto *block : exits) {
      auto *terminator = block->getTerminator();
      // asm goto has exit edges without a BranchInst condition to visit.
      if (auto *call = dyn_cast<CallBrInst>(terminator)) {
        callExit = true; assemblyExit |= call->isInlineAsm();
      }
      if (auto *branch = dyn_cast<BranchInst>(terminator); branch && branch->isConditional())
        pending.push_back(branch->getCondition());
      else if (auto *choice = dyn_cast<SwitchInst>(terminator))
        pending.push_back(choice->getCondition());
    }
    bool observed = false, atomic = false, assemblyAtomic = false, walk = false;
    while (!pending.empty()) {
      auto *value = pending.pop_back_val();
      auto *instruction = dyn_cast<Instruction>(value);
      if (!instruction || !loop->contains(instruction) ||
          !dependencies.insert(value).second) continue;
      if (auto *load = dyn_cast<LoadInst>(instruction))
        observed |= load->isVolatile() || load->isAtomic();
      atomic |= isa<AtomicCmpXchgInst>(instruction) || isa<AtomicRMWInst>(instruction);
      if (auto *call = dyn_cast<CallBase>(instruction)) {
        callExit = true; assemblyExit |= call->isInlineAsm();
        if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) {
          // Query the existing MC decoder without lowering the instruction.
          // Only an exact locked scalar CMPXCHG/XADD memory operation counts
          // as a fresh atomic result. Opaque calls and other assembly stay so.
          asm_lifter::AtomicWriteFootprint footprint;
          if ((asm_lifter::liftCmpxchg(call, assembly, nullptr, nullptr, &footprint) ||
               asm_lifter::liftXadd(call, assembly, nullptr, nullptr, &footprint)) &&
              footprint.locked) assemblyAtomic = true;
        }
      }
      // A called function's result is opaque here. Its name/attributes do not
      // establish a fresh observation or the source protocol's behavior.
      if (!isa<CallBase>(instruction))
        for (auto &operand : instruction->operands()) pending.push_back(operand.get());
    }
    result.callExits += callExit;
    result.assemblyExits += assemblyExit;
    for (auto &phi : loop->getHeader()->phis()) {
      if (!phi.getType()->isPointerTy() || phi.getType()->getPointerAddressSpace() ||
          !dependencies.count(&phi)) continue;
      bool advanced = false, complete = true;
      for (unsigned i = 0; i < phi.getNumIncomingValues(); ++i) {
        if (!loop->contains(phi.getIncomingBlock(i))) continue;
        // A compiler join may choose between two links of the current node.
        // Every incoming value must still advance by an actual pointer load;
        // self edges, opaque calls, unrelated bases and cyclic joins fail.
        SmallPtrSet<Value *, 16> active;
        std::function<bool(Value *)> advances = [&](Value *value) {
          auto *step = dyn_cast<Instruction>(value);
          if (!step || !loop->contains(step) || value == &phi ||
              !active.insert(value).second) return false;
          bool valid = false;
          if (auto *load = dyn_cast<LoadInst>(step)) {
            Value *address = load->getPointerOperand();
            SmallPtrSet<Value *, 8> seen;
            while (address != &phi && seen.insert(address).second) {
              if (auto *gep = dyn_cast<GEPOperator>(address)) address = gep->getPointerOperand();
              else if (auto *cast = dyn_cast<BitCastOperator>(address)) address = cast->getOperand(0);
              else break;
            }
            valid = load->getType()->isPointerTy() && address == &phi;
          } else if (auto *join = dyn_cast<PHINode>(step)) {
            valid = all_of(join->incoming_values(), advances);
          } else if (auto *choice = dyn_cast<SelectInst>(step)) {
            valid = advances(choice->getTrueValue()) && advances(choice->getFalseValue());
          } else if (auto *cast = dyn_cast<BitCastInst>(step)) {
            valid = advances(cast->getOperand(0));
          }
          active.erase(value); return valid;
        };
        if (!advances(phi.getIncomingValue(i))) { complete = false; break; }
        advanced = true;
      }
      walk |= advanced && complete;
    }
    if (assemblyAtomic) ++result.assemblyAtomic;
    if (atomic || assemblyAtomic) ++result.atomic;
    else if (observed) ++result.observed;
    else if (walk) ++result.walks;
    else {
      ++result.unknown;
      result.unknownCallExits += callExit;
      result.unknownAssemblyExits += assemblyExit;
    }
  }
  return result;
}

inline void declareProtocolLoops(llvm::Function &function) {
  using namespace llvm;
  auto *old = function.getSubprogram(); auto &context = function.getContext();
  SmallVector<Metadata *, 4> tags;
  if (auto *annotations = dyn_cast_or_null<MDNode>(old->getRawAnnotations()))
    for (const auto &operand : annotations->operands()) tags.push_back(operand.get());
  tags.push_back(MDTuple::get(context, {MDString::get(context, "btf_decl_tag"),
                                     MDString::get(context, "loop:kernel_protocol")}));
  auto *revised = DISubprogram::getDistinct(context, old->getScope(), old->getName(),
      old->getLinkageName(), old->getFile(), old->getLine(), old->getType(),
      old->getScopeLine(), old->getContainingType(), old->getVirtualIndex(),
      old->getThisAdjustment(), old->getFlags(), old->getSPFlags(), old->getUnit(),
      old->getTemplateParams(), old->getDeclaration(), nullptr,
      old->getThrownTypes(), MDTuple::get(context, tags), old->getTargetFuncName());
  rebaseDebugSubprogram(function, revised);
  SmallVector<Metadata *, 6> options;
  if (auto *previous = function.getMetadata("ebpfos.verifier.scope"))
    for (const auto &operand : previous->operands()) options.push_back(operand.get());
  auto *option = MDString::get(context, "E");
  if (!llvm::is_contained(options, option)) options.push_back(option);
  function.setMetadata("ebpfos.verifier.scope", MDNode::get(context, options));
}
} // namespace ebpfos::scope
