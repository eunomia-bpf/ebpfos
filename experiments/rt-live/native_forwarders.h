// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/Cloning.h"
namespace component_link {
// A bound wrapper containing only an ABI-identical checked native call has
// no runtime work to own. Inline its real direct callers, retaining the native
// call, its metadata and its verifier contract. Keep address/export uses and
// the wrapper definition; ordinary DCE can retire an unused local/ODR copy.
inline unsigned inlineNativeForwarders(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;
  for (Function &function:module) {
    if (function.isDeclaration() || function.size()!=1 || function.isVarArg() ||
        function.getCallingConv()!=CallingConv::C ||
        !(function.hasLocalLinkage() || function.hasLinkOnceODRLinkage() ||
          (function.isDSOLocal() && !function.isInterposable())) ||
        function.hasFnAttribute(Attribute::OptimizeNone) ||
        function.hasFnAttribute(Attribute::Convergent) ||
        function.hasFnAttribute(Attribute::NoDuplicate))continue;
    CallInst *forward=nullptr;ReturnInst *done=nullptr;bool other=false;
    for (Instruction &instruction:instructions(function)) {
      if (isa<DbgInfoIntrinsic>(instruction))continue;
      if (auto *call=dyn_cast<CallInst>(&instruction);call && !forward)forward=call;
      else if (auto *ret=dyn_cast<ReturnInst>(&instruction))done=ret;
      else other=true;
    }
    if (other || !forward || !done || forward->hasOperandBundles() ||
        forward->isMustTailCall() || forward->getCallingConv()!=CallingConv::C ||
        forward->getFunctionType()!=function.getFunctionType() ||
        !forward->getMetadata("ebpfos.native.entry"))continue;
    auto *native=forward->getCalledFunction();
    if (!native || !native->isDeclaration() || native->getSection()!=".ksyms" ||
        !native->getMetadata("ebpfos.native.entry") ||
        native->getCallingConv()!=CallingConv::C ||
        forward->arg_size()!=function.arg_size())continue;
    bool identical=true;
    for (Argument &argument:function.args())
      identical &= forward->getArgOperand(argument.getArgNo())==&argument;
    if (!identical || (function.getReturnType()->isVoidTy() ?
          done->getReturnValue()!=nullptr : done->getReturnValue()!=forward))continue;
    SmallVector<CallInst *,8> callers;
    for (User *user:function.users())
      if (auto *call=dyn_cast<CallInst>(user);call &&
          call->getCalledFunction()==&function &&
          call->getCallingConv()==CallingConv::C &&
          call->getFunctionType()==function.getFunctionType() &&
          !call->isMustTailCall() && !call->hasOperandBundles())callers.push_back(call);
    for (CallInst *call:callers) {
      InlineFunctionInfo info;
      if (InlineFunction(*call,info).isSuccess()) {
        errs()<<"NATIVE_FORWARD_INLINE "<<function.getName()<<'\n';++changed;
      }
    }
  }
  return changed;
}
} // namespace component_link
