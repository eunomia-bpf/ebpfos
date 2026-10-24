// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"

namespace component_link {
// Source composition can forward an incomplete C record through real source
// definitions without needing its layout. Prove every use reaches only base
// pointer equality. A declaration, escape, access or recursive forwarding keeps
// the ordinary complete-record requirement; call memory attributes prove none
// of these properties. This grants no native/BPF argument or storage permission.
inline bool opaqueSourceIdentity(const llvm::Argument &argument,
    llvm::SmallPtrSetImpl<const llvm::Argument *> &active,
    llvm::SmallPtrSetImpl<const llvm::Argument *> &proven) {
  using namespace llvm;
  if(!argument.getType()->isPointerTy() ||
      argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasByRefAttr() ||
      argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
      argument.hasPreallocatedAttr())return false;
  if(proven.contains(&argument))return true;
  if(!active.insert(&argument).second)return false;
  bool identity=true;
  for(const Use &use:argument.uses()) {
    auto *user=use.getUser();
    if(isa<DbgInfoIntrinsic>(user))continue;
    if(auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality())continue;
    auto *call=dyn_cast<CallInst>(user);
    auto *callee=call?call->getCalledFunction():nullptr;
    if(!call || !callee || callee->isDeclaration() || callee->isVarArg() ||
        call->hasOperandBundles() || !call->isArgOperand(&use) ||
        call->getFunctionType()!=callee->getFunctionType() ||
        call->getCallingConv()!=callee->getCallingConv()) {
      identity=false;break;
    }
    unsigned index=call->getArgOperandNo(&use);
    for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,
                   Attribute::InAlloca,Attribute::Preallocated})
      if(call->paramHasAttr(index,kind))identity=false;
    if(!identity || !opaqueSourceIdentity(*callee->getArg(index),active,proven)) {
      identity=false;break;
    }
  }
  active.erase(&argument);
  if(identity)proven.insert(&argument);
  return identity;
}
inline bool opaqueSourceIdentity(const llvm::Argument &argument) {
  llvm::SmallPtrSet<const llvm::Argument *,16> active,proven;
  return opaqueSourceIdentity(argument,active,proven);
}
} // namespace component_link
