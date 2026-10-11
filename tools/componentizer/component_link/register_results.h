// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <functional>
#include "llvm/Analysis/InlineCost.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Cloning.h"

namespace component_link {
// A source-target aggregate register ABI need not match the BPF frontend ABI.
// For bound direct-call helpers ordinary LLVM inlining removes those calls while
// keeping the complete source body and its debug scopes. A noinline size/stack
// hint cannot make this source ABI callable on BPF; admission still checks the
// resulting body and stack against the unchanged verifier limits. No return buffer,
// pointer permission, different callee implementation or BPF bytecode is made.
inline bool inlineRegisterBodies(llvm::Module &module, bool memoryInputs) {
  using namespace llvm;
  auto selectedABI=[&](Function &function) {
    if (!memoryInputs)return function.getReturnType()->isAggregateType();
    // Five memory capabilities leave no register for a scalar tail record.
    // Existing value/unused descriptions are transported by the scalar ABI.
    // LLVM's norecurse fact can be absent on small helpers calling ordinary
    // kernel exports. Check the selected call graph below instead of requiring
    // that optimization fact; every remaining call still needs verification.
    // Count every instruction below, including each block's terminator.
    // Small branching bodies need no separate block-count restriction.
    if (function.arg_size()<=5)return false;
    unsigned pointers=0, operations=0;
    for (Argument &argument:function.args()) {
      if (argument.hasByValAttr() || argument.hasStructRetAttr() ||
          argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())return false;
      if (!argument.getType()->isPointerTy())continue;
      auto value=function.getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.address.value");
      if (value.isStringAttribute() && (value.getValueAsString()=="unused" ||
          value.getValueAsString()=="i64" || value.getValueAsString()=="read" ||
          value.getValueAsString()=="read-result" || value.getValueAsString()=="exchange" ||
          value.getValueAsString()=="code" || value.getValueAsString()=="user"))continue;
      ++pointers;
    }
    if (pointers<5)return false;
    // Ordinary LLVM inlining retains inline assembly and its operands,
    // effects and debug scopes. The normal MC lowering and incoming-state
    // checks must still resolve it before BPF emission; assembly spelling
    // alone is not an argument-ABI restriction.
    for (Instruction &instruction:instructions(function)) {
      if (isa<DbgInfoIntrinsic>(instruction))continue;
      // A body with one use has no repeated call-site expansion. Keep the
      // size cutoff for shared helpers; the full single-call body is still
      // checked against the ordinary verifier instruction and stack limits.
      if (++operations>128 && !function.hasOneUse())return false;
    }
    return true;
  };
  // A public definition can be inlined at its real calls without changing its
  // exported prototype or removing the definition. Require a bound, strong
  // definition: a preemptable/weak symbol may name a different implementation.
  auto bound=[](Function &function) {
    return function.hasLocalLinkage() ||
        (function.isDSOLocal() && !function.isInterposable());
  };
  auto acyclicAggregateCalls=[&](Function *root) {
    SmallPtrSet<Function *,16> active,complete;
    std::function<bool(Function *)> visit=[&](Function *function) {
      if (complete.contains(function))return true;
      if (!active.insert(function).second)return false;
      for (Instruction &instruction:instructions(function)) {
        auto *call=dyn_cast<CallBase>(&instruction);
        if (!call || call->isInlineAsm())continue;
        auto *callee=call->getCalledFunction();
        // Ordinary callees remain calls after inlining. Their availability,
        // effects and verification obligations are unchanged. Only a cycle
        // among inlineable aggregate helpers can repeat this transformation.
        if (callee && !callee->isDeclaration() && bound(*callee) &&
            selectedABI(*callee) &&
            !callee->hasFnAttribute(Attribute::OptimizeNone) && !visit(callee))return false;
      }
      active.erase(function);complete.insert(function);return true;
    };
    return visit(root);
  };
  bool changed=false;
  for (;;) {
    SmallVector<CallInst *,8> selected;
    for (Function &function:module) {
      if (function.isDeclaration() || !bound(function) ||
          !selectedABI(function) || function.isVarArg() ||
          function.hasFnAttribute(Attribute::OptimizeNone) ||
          !isInlineViable(function).isSuccess() || !acyclicAggregateCalls(&function))continue;
      bool direct=true;
      SmallVector<CallInst *,8> callers;
      for (User *user:function.users()) {
        auto *call=dyn_cast<CallInst>(user);
        bool eligible=call && call->getCalledFunction()==&function &&
            call->getFunctionType()==function.getFunctionType() &&
            !call->isMustTailCall() && call->getFunction()!=&function &&
            (!memoryInputs || (!call->hasOperandBundles() &&
              !call->getMetadata("ebpfos.binding") &&
              call->getCallingConv()==function.getCallingConv()));
        // An addressable export still has real bound direct callers. Keep
        // its definition, prototype and every other use; only these calls
        // acquire the complete body through ordinary LLVM inlining.
        if (eligible)callers.push_back(call);
        else if (!memoryInputs)direct=false;
      }
      if (!direct)continue;
      selected.append(callers);
    }
    if (selected.empty())break;
    unsigned inlined=0;
    for (CallInst *call:selected) {
      Function *callee=call->getCalledFunction();
      if (auto *fields=callee->getMetadata("ebpfos.source.write.fields")) {
        SmallVector<Metadata *,5> description={
            MDString::get(module.getContext(),callee->getName()),fields,
            callee->getMetadata("ebpfos.source.write.ranges"),
            callee->getMetadata("ebpfos.source.write.globals")};
        if (auto *bits=callee->getMetadata("ebpfos.source.write.bitfields"))description.push_back(bits);
        auto *declaration=MDNode::get(module.getContext(),description);
        for (Instruction &instruction:instructions(callee))
          if (isa<StoreInst>(instruction) || isa<AtomicRMWInst>(instruction) ||
              isa<AtomicCmpXchgInst>(instruction) || isa<MemIntrinsic>(instruction))
            if (!instruction.getMetadata("ebpfos.source.write.function")) {
              instruction.setMetadata("ebpfos.source.write.function",declaration);
              changed=true;
            }
      }
      std::string name=callee->getName().str();
      InlineFunctionInfo information;
      if (!InlineFunction(*call,information).isSuccess())continue;
      errs()<<(memoryInputs ? "REGISTER_ARGUMENT_INLINE " : "REGISTER_RESULT_INLINE ")
            <<name<<'\n';++inlined;
    }
    if (!inlined)break;
    changed=true;
  }
  return changed;
}
inline bool inlineRegisterResults(llvm::Module &module) {
  return inlineRegisterBodies(module,false);
}
// Inline real, bound, small or single-use bodies whose memory arguments cannot
// use the BPF register/scalar-tail ABI. Keep the original exported definition
// and its source prototype; source writes/debug scopes survive the same path
// as aggregate-result inlining. Admission still checks the full caller.
inline bool inlineRegisterInputs(llvm::Module &module) {
  return inlineRegisterBodies(module,true);
}
} // namespace component_link
