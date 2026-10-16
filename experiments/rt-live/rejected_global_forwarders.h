// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// DISABLED DIAGNOSTIC: the real global still lacks native-call trust.
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/Utils/Cloning.h"

namespace ebpfos {
// Remove a transparent generated forwarding frame when its caller already
// supplies complete native storage (or only scalar arguments). Inlining a
// pointer formal supplied by an arbitrary caller can lose the independently
// checked global function's pointer contract; do not make that rewrite here.
// The real native declaration/call metadata and the normal kfunc check remain.
inline unsigned inlineNativeGlobalForwarders(llvm::Module &module) {
 using namespace llvm;
 if(!Triple(module.getTargetTriple()).isBPF())return 0;
 SmallVector<CallBase *,16> sites;
 for(auto &function:module) {
  if(function.isDeclaration() || !function.hasLinkOnceODRLinkage() ||
     function.isVarArg() || function.size()!=1)continue;
  CallInst *forward=nullptr;ReturnInst *result=nullptr;bool exact=true;
  for(auto &instruction:function.front()) {
   if(isa<DbgInfoIntrinsic>(instruction))continue;
   if(auto *call=dyn_cast<CallInst>(&instruction)) {
    if(forward)exact=false;forward=call;
   } else if(auto *ret=dyn_cast<ReturnInst>(&instruction))result=ret;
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
  for(auto *user:function.users()) {
   auto *call=dyn_cast<CallBase>(user);
   if(!call || call->getCalledFunction()!=&function || call->isMustTailCall() ||
      call->hasOperandBundles())continue;
   bool storage=true;
   for(auto &argument:call->args())if(argument->getType()->isPointerTy()) {
    auto *global=dyn_cast<GlobalVariable>(argument.get());
    storage &= global && global->isDeclaration() && global->getSection()==".ksyms" &&
               global->getValueType()->isSized() && !global->isThreadLocal();
   }
   if(storage)sites.push_back(call);
  }
 }
 unsigned changed=0;
 for(auto *call:sites) {
  auto name=call->getFunction()->getName().str();InlineFunctionInfo info;
  if(InlineFunction(*call,info).isSuccess()) {
   errs()<<"native_global_forwarder "<<name<<'\n';++changed;
  }
 }
 return changed;
}
} // namespace ebpfos
