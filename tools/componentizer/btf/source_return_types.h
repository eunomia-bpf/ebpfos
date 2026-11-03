// SPDX-License-Identifier: GPL-2.0-only
// Carry the source return view before ordinary inlining erases the C cast.
#pragma once
#include "../idioms/integer_result_abi.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
inline llvm::DIType *sourceUnqualified(llvm::DIType *type) {
  llvm::SmallPtrSet<llvm::DIType *, 8> seen;
  while (auto *derived = llvm::dyn_cast_or_null<llvm::DIDerivedType>(type)) {
    if (!seen.insert(type).second) return nullptr;
    unsigned tag = derived->getTag();
    if (tag != llvm::dwarf::DW_TAG_typedef && tag != llvm::dwarf::DW_TAG_const_type &&
        tag != llvm::dwarf::DW_TAG_volatile_type && tag != llvm::dwarf::DW_TAG_restrict_type) break;
    type = derived->getBaseType();
  }
  return type;
}
inline unsigned carrySourceReturnTypes(llvm::Module &module) {
  llvm::DIBuilder debug(module, true);
  unsigned carried = lowerIntegerSRetABI(module,true);
  llvm::SmallVector<std::pair<llvm::DISubprogram *, llvm::DILocalVariable *>> retained;
  for (llvm::Function &function : module) {
    auto *scope = function.getSubprogram();
    if (function.isDeclaration() || !scope) continue;
    for (llvm::Instruction &instruction : llvm::instructions(function)) {
      auto *call = llvm::dyn_cast<llvm::CallInst>(&instruction);
      if (!call || !call->getType()->isPointerTy() ||
          call->getType()->getPointerAddressSpace() != 0 || call->isMustTailCall()) continue;
      auto *callee = call->getCalledFunction();
      auto *source = callee ? callee->getSubprogram() : nullptr;
      if (!source || !source->getType() || !source->getType()->getTypeArray().size()) continue;
      auto *result = llvm::dyn_cast_or_null<llvm::DIType>(source->getType()->getTypeArray()[0]);
      auto *pointer = llvm::dyn_cast_or_null<llvm::DIDerivedType>(sourceUnqualified(result));
      if (!pointer || pointer->getTag() != llvm::dwarf::DW_TAG_pointer_type ||
          pointer->getSizeInBits() != module.getDataLayout().getPointerSizeInBits(0)) continue;
      auto *record = llvm::dyn_cast_or_null<llvm::DICompositeType>(sourceUnqualified(pointer->getBaseType()));
      if (!record || record->isForwardDecl() || !record->getSizeInBits() ||
          (record->getTag() != llvm::dwarf::DW_TAG_structure_type &&
           record->getTag() != llvm::dwarf::DW_TAG_class_type)) continue;
      bool exists = false;
      for (llvm::Instruction &candidate : *call->getParent())
        if (auto *value = llvm::dyn_cast<llvm::DbgValueInst>(&candidate))
          exists |= value->getVariable()->getName() == "ebpfos.return" &&
              value->getVariable()->getScope() == scope && value->getVariable()->getType() == result &&
              value->getNumVariableLocationOps() == 1 && value->getValue() == call &&
              value->getExpression()->getNumElements() == 0;
      if (exists) continue;
      auto *view = debug.createAutoVariable(scope, "ebpfos.return", scope->getFile(),
          scope->getLine(), result, false, llvm::DINode::FlagArtificial);
      retained.emplace_back(scope, view);
      auto location = call->getDebugLoc();
      // The artificial variable belongs to this caller. An inlined call's
      // innermost location belongs to another function; use its caller frame
      // so the variable and its dbg.value describe the same subprogram.
      while (location && location->getScope()->getSubprogram() != scope)
        location = location->getInlinedAt();
      if (!location) location = llvm::DILocation::get(module.getContext(), scope->getLine(), 0, scope);
      // Caller scope keeps the view live after the callee's lexical scope ends.
      debug.insertDbgValueIntrinsic(call, view, debug.createExpression(), location, call->getNextNode());
      ++carried;
    }
  }
  debug.finalize();
  // Merge rather than replace existing parameter/local retained nodes. Ordinary
  // dead-debug elimination otherwise discards this source view after inlining.
  for (auto [scope, view] : retained) {
    llvm::SmallVector<llvm::Metadata *> nodes;
    for (auto *node : scope->getRetainedNodes()) nodes.push_back(node);
    nodes.push_back(view);
    scope->replaceRetainedNodes(llvm::MDTuple::get(module.getContext(), nodes));
  }
  return carried;
}
} // namespace ebpfos
