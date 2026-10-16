// SPDX-License-Identifier: GPL-2.0-only
// Disabled diagnostic only: the actual scheduler load rejects the pointer proof.
#pragma once
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Cloning.h"

namespace ebpfos::native_set {
// Ordinary LLVM inlining, before BPF emission. The native call, its exact
// arguments, attributes, metadata and the normal kfunc checks remain visible.
// Keep any address-taken/exported definition; change only direct callers.
inline unsigned inlineNativeForwarders(llvm::Module &module) {
  using namespace llvm;
  SmallVector<CallBase *,16> sites;
  for(auto &function:module) {
    if(function.isDeclaration() || function.isVarArg() || function.size()!=1)continue;
    CallInst *forward=nullptr;ReturnInst *result=nullptr;bool exact=true;
    for(auto &i:function.front()) {
      if(isa<DbgInfoIntrinsic>(i))continue;
      if(auto *call=dyn_cast<CallInst>(&i)) {
        if(forward)exact=false;forward=call;
      } else if(auto *ret=dyn_cast<ReturnInst>(&i))result=ret;
      else exact=false;
    }
    auto *target=forward ? forward->getCalledFunction() : nullptr;
    if(!exact || !target || !result || !target->isDeclaration() ||
       target->getSection()!=".ksyms" || target->isVarArg() ||
       target->getFunctionType()!=function.getFunctionType() ||
       target->getCallingConv()!=function.getCallingConv() ||
       forward->getCallingConv()!=target->getCallingConv() ||
       forward->hasOperandBundles() || forward->isMustTailCall())continue;
    auto *entry=target->getMetadata("ebpfos.native.entry");
    if(!entry || entry->getNumOperands()!=4 || forward->getMetadata("ebpfos.native.entry")!=entry)continue;
    if(function.getReturnType()->isVoidTy() ? result->getReturnValue()!=nullptr :
       result->getReturnValue()!=forward)continue;
    for(auto &arg:function.args())exact &= forward->getArgOperand(arg.getArgNo())==&arg;
    if(!exact)continue;
    for(auto *user:function.users())if(auto *call=dyn_cast<CallBase>(user))
      if(call->getCalledFunction()==&function && !call->isMustTailCall() &&
         !call->hasOperandBundles())sites.push_back(call);
  }
  unsigned changed=0;
  for(auto *call:sites) {
    InlineFunctionInfo info;
    if(InlineFunction(*call,info).isSuccess())++changed;
  }
  if(changed)errs()<<"direct_native_forwarders "<<changed<<'\n';
  return changed;
}
} // namespace ebpfos::native_set
