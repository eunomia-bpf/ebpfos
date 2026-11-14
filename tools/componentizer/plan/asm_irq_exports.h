// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "koperation_data.h"
#include "koperation_emitter.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/IntrinsicInst.h"

// Exact instruction-effect leaves retain their original function, pointer
// argument and linkage. Only caller-context stock verification can establish
// that this pointer denotes an IRQ-token slot and that restoration is owed.
namespace asm_irq_exports {
using namespace llvm;
using MatchFlags = bool (*)(CallBase *, InlineAsm *);
using MatchOpcode = bool (*)(CallInst *, StringRef);

inline SmallVector<Instruction *, 8> executable(BasicBlock &block) {
  SmallVector<Instruction *, 8> result;
  for (Instruction &instruction : block)
    if (!isa<DbgInfoIntrinsic>(instruction)) result.push_back(&instruction);
  return result;
}

inline bool voidReturn(Instruction *instruction) {
  auto *ret = dyn_cast<ReturnInst>(instruction);
  return ret && !ret->getReturnValue();
}

inline bool savedWordLeaf(Function &function, MatchFlags matchFlags,
                          MatchOpcode matchOpcode, DebugLoc &location) {
  if (function.size() != 1) return false;
  auto body = executable(function.getEntryBlock());
  if (body.size() != 4) return false;
  auto *snapshot = dyn_cast<CallInst>(body[0]);
  auto *assembly = snapshot ? dyn_cast<InlineAsm>(snapshot->getCalledOperand()) : nullptr;
  auto *disable = dyn_cast<CallInst>(body[1]);
  auto *store = dyn_cast<StoreInst>(body[2]);
  if (!assembly || !matchFlags(snapshot, assembly) ||
      !matchOpcode(disable, "CLI") || !store ||
      store->isVolatile() || store->isAtomic() ||
      !store->getValueOperand()->getType()->isIntegerTy(64) ||
      store->getValueOperand() != snapshot ||
      store->getPointerOperand() != function.getArg(0) ||
      !voidReturn(body[3])) return false;
  location = disable->getDebugLoc();
  return true;
}

inline bool restoredWordLeaf(Function &function, MatchOpcode matchOpcode,
                             DebugLoc &location) {
  // The only alternatives are the disabled return and one enabled arm;
  // the enabled arm either returns directly or joins that same return.
  if (function.size() != 3) return false;
  auto body = executable(function.getEntryBlock());
  if (body.size() != 4) return false;
  auto *load = dyn_cast<LoadInst>(body[0]);
  auto *mask = dyn_cast<BinaryOperator>(body[1]);
  auto *condition = dyn_cast<ICmpInst>(body[2]);
  auto *guard = dyn_cast<BranchInst>(body[3]);
  if (!load || load->isVolatile() || load->isAtomic() ||
      !load->getType()->isIntegerTy(64) ||
      load->getPointerOperand() != function.getArg(0) ||
      !mask || mask->getOpcode() != Instruction::And || !condition ||
      !guard || !guard->isConditional() || guard->getCondition() != condition)
    return false;
  Value *bit = mask->getOperand(0) == load ? mask->getOperand(1) :
               mask->getOperand(1) == load ? mask->getOperand(0) : nullptr;
  auto *constant = dyn_cast_or_null<ConstantInt>(bit);
  if (!constant || constant->getValue() != 512) return false;
  Value *zero = condition->getOperand(0) == mask ? condition->getOperand(1) :
                condition->getOperand(1) == mask ? condition->getOperand(0) : nullptr;
  auto *zeroConstant = dyn_cast_or_null<ConstantInt>(zero);
  if (!zeroConstant || !zeroConstant->isZero() ||
      (condition->getPredicate() != ICmpInst::ICMP_EQ &&
       condition->getPredicate() != ICmpInst::ICMP_NE)) return false;
  unsigned enabledIndex = condition->getPredicate() == ICmpInst::ICMP_NE ? 0 : 1;
  BasicBlock *enabled = guard->getSuccessor(enabledIndex);
  BasicBlock *disabled = guard->getSuccessor(1 - enabledIndex);
  if (enabled == disabled || enabled == &function.getEntryBlock() ||
      disabled == &function.getEntryBlock() ||
      enabled->getSinglePredecessor() != &function.getEntryBlock()) return false;
  auto enabledBody = executable(*enabled);
  auto disabledBody = executable(*disabled);
  if (enabledBody.size() != 2 || disabledBody.size() != 1 ||
      !voidReturn(disabledBody[0])) return false;
  auto *sti = dyn_cast<CallInst>(enabledBody[0]);
  if (!matchOpcode(sti, "STI")) return false;
  if (!voidReturn(enabledBody[1])) {
    auto *join = dyn_cast<BranchInst>(enabledBody[1]);
    if (!join || !join->isUnconditional() || join->getSuccessor(0) != disabled)
      return false;
  }
  location = sti->getDebugLoc();
  return true;
}

inline bool liftEffectLeaf(Function &function, MatchFlags matchFlags,
                           MatchOpcode matchOpcode) {
  if (function.isDeclaration() || function.isVarArg() ||
      !function.getReturnType()->isVoidTy() || function.arg_size() != 1 ||
      !function.getArg(0)->getType()->isPointerTy()) return false;
  for (BasicBlock &block : function)
    if (block.hasAddressTaken()) return false;
  DebugLoc location;
  bool saving = savedWordLeaf(function, matchFlags, matchOpcode, location);
  if (!saving && !restoredWordLeaf(function, matchOpcode, location)) return false;
  unsigned id = koperation_data::descriptorId(*function.getParent(),
                                             saving ? "cli_save" : "irq_restore_if");
  if (!id) return false;
  // No caller entry, formal argument metadata or export identity is changed.
  // No scalar read is synthesized from the stock opaque IRQ-token slot.
  for (BasicBlock &block : function) block.dropAllReferences();
  while (!function.empty()) function.back().eraseFromParent();
  BasicBlock *entry = BasicBlock::Create(function.getContext(), "entry", &function);
  IRBuilder<> builder(entry);
  builder.SetCurrentDebugLocation(location);
  koperation_data::emitKoperation(builder, id, id, {function.getArg(0)},
                                 64, true, 8, saving);
  builder.CreateRetVoid();
  errs() << "P_ASM_IRQ_EFFECT_LEAF\t" << function.getName() << '\t'
         << (saving ? "save" : "restore") << '\n';
  return true;
}
} // namespace asm_irq_exports
