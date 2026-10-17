// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Recover an ordinary-memory atomic bitwise update from its strong-CAS expansion.
// There is no iteration bound: the winning old word is the RMW's old word.
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Local.h"
#include "writable_scalar_arguments.h"

namespace ebpfos {
// Linux atomic_t is an ordinary-memory API (Documentation/atomic_t.txt excludes
// MMIO). Volatile LLVM operations alone do not supply that fact. Require the
// actual source debug object and its physical one-word LLVM layout. Unknown
// views stay untouched; this supplies no pointer origin or access permission.
inline bool sourceAtomicWord(llvm::Value *pointer, llvm::BasicBlock &entry) {
  using namespace llvm;
  // A complete unqualified scalar writer uses the existing ordinary writable
  // memory ABI. This is a required caller object, not a fact inferred from a
  // volatile access: the stock verifier still checks every incoming argument.
  // Source __iomem/other qualifiers and unknown or escaping views refuse.
  if (auto *argument = dyn_cast<Argument>(pointer)) {
    auto *source = scalarArgumentSource(*argument);
    if (writableScalarExtent(*argument, source) == 4 &&
        writableScalarArgument(*argument, source)) return true;
  }
  auto *gep = dyn_cast<GetElementPtrInst>(pointer);
  auto *storage = gep ? dyn_cast<StructType>(gep->getResultElementType()) : nullptr;
  if (!storage || storage->isOpaque() || storage->getNumElements() != 1 ||
      !storage->getElementType(0)->isIntegerTy(32)) return false;
  // Check every matching view: a later qualified alias must not be hidden
  // by the first ordinary-looking debug record.
  bool ordinary = false;
  for (auto &instruction : entry) {
    auto *debug = dyn_cast<DbgValueInst>(&instruction);
    if (!debug || debug->getNumVariableLocationOps() != 1 || debug->getValue() != pointer ||
        debug->getExpression()->getNumElements()) continue;
    if (!debug->getVariable()->getAnnotations().empty()) return false;
    auto *type = dyn_cast_or_null<DIDerivedType>(debug->getVariable()->getType());
    if (!type || type->getTag() != dwarf::DW_TAG_pointer_type) continue;
    if (type->getSizeInBits() != 64 || type->getDWARFAddressSpace() ||
        !type->getAnnotations().empty()) return false;
    auto *alias = dyn_cast_or_null<DIDerivedType>(type->getBaseType());
    if (alias && !alias->getAnnotations().empty()) return false;
    if (!alias || alias->getTag() != dwarf::DW_TAG_typedef ||
        alias->getName() != "atomic_t") continue;
    auto *object = dyn_cast_or_null<DICompositeType>(alias->getBaseType());
    if (!object || object->getTag() != dwarf::DW_TAG_structure_type ||
        object->getSizeInBits() != 32 || object->getElements().size() != 1) continue;
    if (!object->getAnnotations().empty()) return false;
    auto *field = dyn_cast<DIDerivedType>(object->getElements()[0]);
    if (field && !field->getAnnotations().empty()) return false;
    auto *scalar = field ? dyn_cast_or_null<DIBasicType>(field->getBaseType()) : nullptr;
    if (field && field->getTag() == dwarf::DW_TAG_member &&
        field->getName() == "counter" && field->getOffsetInBits() == 0 &&
        field->getSizeInBits() == 32 && scalar && scalar->getSizeInBits() == 32 &&
        scalar->getEncoding() == dwarf::DW_ATE_signed) ordinary = true;
  }
  return ordinary;
}
inline bool retryBarrier(llvm::Instruction &instruction) {
  using namespace llvm;
  if (isa<DbgInfoIntrinsic>(instruction)) return true;
  auto *call = dyn_cast<CallInst>(&instruction);
  auto *assembly = call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
  return assembly && assembly->getAsmString().empty() &&
      assembly->getConstraintString() == "~{memory}" &&
      !assembly->canThrow() && !call->isConvergent() &&
      call->getType()->isVoidTy() && call->arg_empty() &&
      !call->hasOperandBundles();
}
inline llvm::ExtractValueInst *retryExtract(llvm::Value *value,
                                           llvm::Value *aggregate, unsigned index) {
  auto *extract = llvm::dyn_cast<llvm::ExtractValueInst>(value);
  return extract && extract->getAggregateOperand() == aggregate &&
      extract->getIndices() == llvm::ArrayRef<unsigned>{index} ? extract : nullptr;
}
inline bool retryOnlyUses(llvm::Value &value,
                         llvm::ArrayRef<llvm::User *> permitted) {
  for (auto *user : value.users())
    if (!llvm::isa<llvm::DbgInfoIntrinsic>(user) &&
        !llvm::is_contained(permitted, user)) return false;
  return true;
}
inline bool collapseAtomicBitwise(llvm::AtomicCmpXchgInst &first) {
  using namespace llvm;
  auto *entry = first.getParent();
  auto *branch = dyn_cast<BranchInst>(entry->getTerminator());
  if (!branch || !branch->isConditional()) return false;
  auto *success = retryExtract(branch->getCondition(), &first, 1);
  auto *exit = branch->getSuccessor(0), *loop = branch->getSuccessor(1);
  if (!success || loop == entry || exit == entry || exit == loop ||
      pred_size(loop) != 2 || pred_size(exit) != 2) return false;
  auto *latch = dyn_cast<BranchInst>(loop->getTerminator());
  if (!latch || !latch->isConditional() || latch->getSuccessor(0) != exit ||
      latch->getSuccessor(1) != loop) return false;
  for (auto *predecessor : predecessors(loop))
    if (predecessor != entry && predecessor != loop) return false;
  for (auto *predecessor : predecessors(exit))
    if (predecessor != entry && predecessor != loop) return false;
  auto *repeatSuccess = dyn_cast<ExtractValueInst>(latch->getCondition());
  auto *repeat = repeatSuccess ?
      dyn_cast<AtomicCmpXchgInst>(repeatSuccess->getAggregateOperand()) : nullptr;
  auto *load = dyn_cast<LoadInst>(first.getCompareOperand());
  if (!repeat || repeat->getParent() != loop ||
      !retryExtract(repeatSuccess, repeat, 1) || !load ||
      load->getParent() != entry || !load->getType()->isIntegerTy(32) ||
      load->isAtomic() || !load->isVolatile() ||
      first.getPointerAddressSpace() != 0 ||
      !sourceAtomicWord(first.getPointerOperand(), *entry) ||
      first.getPointerOperand() != repeat->getPointerOperand() ||
      first.getPointerOperand() != load->getPointerOperand()) return false;
  for (auto *exchange : {&first, repeat})
    if (exchange->isWeak() || !exchange->isVolatile() ||
        exchange->getAlign() != Align(4) ||
        exchange->getSuccessOrdering() != AtomicOrdering::SequentiallyConsistent ||
        exchange->getFailureOrdering() != AtomicOrdering::SequentiallyConsistent ||
        exchange->getSyncScopeID() != SyncScope::System) return false;
  auto *initialUpdate = dyn_cast<BinaryOperator>(first.getNewValOperand());
  auto *repeatUpdate = dyn_cast<BinaryOperator>(repeat->getNewValOperand());
  auto *old = dyn_cast<ExtractValueInst>(repeat->getCompareOperand());
  auto *phi = old ? dyn_cast<PHINode>(old->getAggregateOperand()) : nullptr;
  AtomicRMWInst::BinOp operation;
  if (!initialUpdate) return false;
  switch (initialUpdate->getOpcode()) {
    case Instruction::Or: operation = AtomicRMWInst::Or; break;
    case Instruction::And: operation = AtomicRMWInst::And; break;
    case Instruction::Xor: operation = AtomicRMWInst::Xor; break;
    default: return false;
  }
  if (!repeatUpdate || repeatUpdate->getOpcode() != initialUpdate->getOpcode() ||
      initialUpdate->getOperand(0) != load || repeatUpdate->getOperand(0) != old ||
      !isa<ConstantInt>(initialUpdate->getOperand(1)) ||
      repeatUpdate->getOperand(1) != initialUpdate->getOperand(1) ||
      !phi || phi->getParent() != loop || !retryExtract(old, phi, 0) ||
      phi->getNumIncomingValues() != 2 ||
      phi->getIncomingValueForBlock(entry) != &first ||
      phi->getIncomingValueForBlock(loop) != repeat) return false;
  // A retry may carry only this operation, debug records and compiler barriers.
  // In particular, an extra volatile load/store/call must never disappear.
  SmallVector<User *, 8> oldUses{repeatUpdate, repeat};
  SmallVector<PHINode *, 4> results;
  for (auto &instruction : *exit) if (auto *result = dyn_cast<PHINode>(&instruction)) {
    if (result->getNumIncomingValues() != 2 ||
        result->getIncomingValueForBlock(entry) != load ||
        result->getIncomingValueForBlock(loop) != old) return false;
    results.push_back(result); oldUses.push_back(result);
  }
  if (!retryOnlyUses(first, {success, phi}) ||
      !retryOnlyUses(*repeat, {repeatSuccess, phi}) ||
      !retryOnlyUses(*phi, {old}) || !retryOnlyUses(*old, oldUses) ||
      !retryOnlyUses(*success, {branch}) ||
      !retryOnlyUses(*repeatSuccess, {latch}) ||
      !retryOnlyUses(*repeatUpdate, {repeat})) return false;
  for (auto &instruction : *loop)
    if (&instruction != phi && &instruction != old && &instruction != repeatUpdate &&
        &instruction != repeat && &instruction != repeatSuccess &&
        &instruction != latch && !retryBarrier(instruction)) return false;
  // No observable effect may move from before the winning retry to after it.
  for (auto *instruction = first.getNextNode(); instruction != branch;
       instruction = instruction->getNextNode())
    if (instruction != success && !retryBarrier(*instruction)) return false;
  IRBuilder<> builder(&first);
  builder.SetCurrentDebugLocation(first.getDebugLoc());
  auto *update = builder.CreateAtomicRMW(operation,
      first.getPointerOperand(), initialUpdate->getOperand(1), Align(4),
      AtomicOrdering::SequentiallyConsistent, SyncScope::System);
  update->setVolatile(true);
  update->setName(Twine("source.atomic.") + initialUpdate->getOpcodeName() + ".old");
  update->copyMetadata(first);
  for (auto *result : results) {
    result->replaceAllUsesWith(update); result->eraseFromParent();
  }
  branch->eraseFromParent();
  BranchInst::Create(exit, entry);
  loop->dropAllReferences(); loop->eraseFromParent();
  // Remove the dead success projection before erasing the original aggregate.
  success->replaceAllUsesWith(builder.getTrue()); success->eraseFromParent();
  first.replaceAllUsesWith(PoisonValue::get(first.getType()));
  first.eraseFromParent();
  if (initialUpdate->use_empty()) RecursivelyDeleteTriviallyDeadInstructions(initialUpdate);
  return true;
}
inline unsigned recoverAtomicRetryUpdates(llvm::Function &function) {
  unsigned count = 0;
  bool changed;
  do {
    changed = false;
    for (auto &block : function) {
      for (auto &instruction : block)
        if (auto *exchange = llvm::dyn_cast<llvm::AtomicCmpXchgInst>(&instruction))
          if (collapseAtomicBitwise(*exchange)) { changed = true; ++count; break; }
      if (changed) break;
    }
  } while (changed);
  return count;
}
} // namespace ebpfos
