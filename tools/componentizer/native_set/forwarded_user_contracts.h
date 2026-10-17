// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Instructions.h"
#include <functional>
#include <set>
namespace ebpfos::native_set {
// Native user pointers supply address bits, never kernel-memory authority.
// Propagate a leaf's checked address contract only through an exact pointer
// or representation cast. Integer computations may feed local comparisons;
// loading, storing, returning or otherwise escaping address bits is refused.
inline bool forwardsUserAddress(const llvm::Argument &argument,
    const std::function<bool(const llvm::CallBase &,unsigned)> &addressCall) {
 using namespace llvm;
 std::set<const Value *> visited;bool forwarded=false;
 std::function<bool(const Value &,bool)> uses=[&](const Value &value,bool integer) {
  if(!visited.insert(&value).second)return true;
  for(const Use &use:value.uses()) {
   const User *user=use.getUser();
   if(isa<DbgInfoIntrinsic>(user))continue;
   if(auto *compare=dyn_cast<ICmpInst>(user)) {
    if(integer)continue;
    auto literal=[](const Value *bound) {
     if(isa<ConstantPointerNull>(bound))return true;
     auto *cast=dyn_cast<ConstantExpr>(bound);
     return cast && cast->getOpcode()==Instruction::IntToPtr &&
         isa<ConstantInt>(cast->getOperand(0));
    };
    if(!literal(compare->getOperand(0)) && !literal(compare->getOperand(1)))return false;
    continue;
   }
   if(auto *call=dyn_cast<CallBase>(user)) {
    if(integer || !call->isArgOperand(&use) || call->isInlineAsm() ||
       call->isMustTailCall() || call->hasOperandBundles() ||
       !addressCall(*call,call->getArgOperandNo(&use)))return false;
    forwarded=true;continue;
   }
   if(auto *cast=dyn_cast<PtrToIntInst>(user)) {
    if(integer || !cast->getType()->isIntegerTy(64) || !uses(*cast,true))return false;
    continue;
   }
   if(auto *cast=dyn_cast<BitCastInst>(user)) {
    if(integer || !cast->getType()->isPointerTy() ||
       cast->getType()->getPointerAddressSpace() || !uses(*cast,false))return false;
    continue;
   }
   if(integer && (isa<BinaryOperator>(user) || isa<CastInst>(user))) {
    auto *inst=cast<Instruction>(user);
    if(!inst->getType()->isIntegerTy() || !uses(*inst,true))return false;
    continue;
   }
   return false;
  }
  return true;
 };
 return argument.getType()->isPointerTy() && !argument.getType()->getPointerAddressSpace() &&
     uses(argument,false) && forwarded;
}
}
