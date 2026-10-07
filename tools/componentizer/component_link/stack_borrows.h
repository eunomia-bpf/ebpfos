// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/InlineCost.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Cloning.h"

namespace component_link {
// Stock BPF rejects borrowed-pointer spills from a callee into a caller frame.
// Ordinary inlining places the complete constructor in the allocating frame.
inline bool inlineStackBorrows(llvm::Module &module) {
  using namespace llvm;
  SmallVector<CallBase *> selected;
  for (Function &caller:module) {
    if (caller.isDeclaration())continue;
    for (Instruction &instruction:instructions(caller)) {
      auto *call=dyn_cast<CallBase>(&instruction);
      auto *callee=call?call->getCalledFunction():nullptr;
      if (!callee || callee==&caller || callee->isDeclaration() ||
          !callee->hasLocalLinkage() || callee->isVarArg() ||
          !callee->hasFnAttribute(Attribute::NoRecurse) ||
          !isInlineViable(*callee).isSuccess())continue;
      auto *contract=callee->getMetadata("ebpfos.source.write.fields");
      if (!contract)continue;
      for (Instruction &operation:instructions(callee)) {
        auto *store=dyn_cast<StoreInst>(&operation);
        if (!store || !store->getValueOperand()->getType()->isPointerTy())continue;
        auto *base=dyn_cast<Argument>(getUnderlyingObject(store->getValueOperand()));
        auto *object=dyn_cast<Argument>(getUnderlyingObject(store->getPointerOperand()));
        if (!base || !object || base->getParent()!=callee || object->getParent()!=callee ||
            base->getArgNo()>=call->arg_size() || object->getArgNo()>=call->arg_size() ||
            !isa<AllocaInst>(getUnderlyingObject(call->getArgOperand(object->getArgNo()))))continue;
        bool described=false;
        for (const MDOperand &operand:contract->operands()) {
          auto *field=dyn_cast_or_null<MDNode>(operand.get());
          if (!field || (field->getNumOperands()!=7 && field->getNumOperands()!=8))continue;
          auto *destination=mdconst::dyn_extract<ConstantInt>(field->getOperand(0));
          auto *source=mdconst::dyn_extract<ConstantInt>(field->getOperand(6));
          described |= destination && source && destination->getZExtValue()==object->getArgNo() &&
              source->getZExtValue()==base->getArgNo();
        }
        if (described) { selected.push_back(call); break; }
      }
    }
  }
  bool changed=false;
  for (CallBase *call:selected) {
    Function *callee=call->getCalledFunction();
    // Inlining removes the function's metadata container. Keep its source
    // field declaration on the cloned writes, with original parameter indices.
    SmallVector<Metadata *,3> description={
        MDString::get(module.getContext(),callee->getName()),
        callee->getMetadata("ebpfos.source.write.fields")};
    if (auto *bits=callee->getMetadata("ebpfos.source.write.bitfields"))description.push_back(bits);
    auto *declaration=MDNode::get(module.getContext(),description);
    for (Instruction &instruction:instructions(callee))
      if (isa<StoreInst>(instruction) || isa<AtomicRMWInst>(instruction) ||
          isa<AtomicCmpXchgInst>(instruction) || isa<MemIntrinsic>(instruction))
        instruction.setMetadata("ebpfos.source.write.function",declaration);
    changed=true;
    InlineFunctionInfo information;
    changed |= InlineFunction(*call,information).isSuccess();
  }
  return changed;
}
} // namespace component_link
