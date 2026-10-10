// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"

namespace ebpfos {
// Expose fixed byte comparisons after O2 libcall recognition. The result must
// be observed only as zero/nonzero; no lexical ordering result is inferred.
// This supplies no address, bounds, ownership or nonnull fact.
inline unsigned lowerFixedMemoryEquality(llvm::Module &module) {
  using namespace llvm;
  TargetLibraryInfoImpl implementation(Triple(module.getTargetTriple()));
  TargetLibraryInfo library(implementation);
  SmallVector<CallInst *,8> calls;
  for(Function &function:module)for(Instruction &instruction:instructions(function)) {
    auto *call=dyn_cast<CallInst>(&instruction);
    auto *callee=call ? call->getCalledFunction() : nullptr;
    LibFunc kind;
    // LLVM's builtin recognition also applies to a defined libc-named target.
    // Expose its fixed equality reads before address arguments change ABI;
    // otherwise SelectionDAG may introduce direct loads after read outlining.
    if(!callee || call->isNoBuiltin() ||
        call->hasOperandBundles() || call->isMustTailCall() ||
        call->use_empty() || function.hasFnAttribute("no-builtins") ||
        call->getCallingConv()!=CallingConv::C || call->arg_size()!=3 ||
        !call->getType()->isIntegerTy(32) ||
        !library.getLibFunc(*callee,kind) ||
        (kind!=LibFunc_memcmp && kind!=LibFunc_bcmp))continue;
    if(function.hasFnAttribute(("no-builtin-"+callee->getName()).str()))continue;
    auto *length=dyn_cast<ConstantInt>(call->getArgOperand(2));
    // Bound compiler expansion, keeping larger calls unchanged. This is not
    // a verifier budget, and does not change any accepted calling domain.
    if(!length || length->getValue().ugt(1024))continue;
    bool equality=true;
    for(User *user:call->users()) {
      if(isa<DbgVariableIntrinsic>(user))continue;
      auto *compare=dyn_cast<ICmpInst>(user);
      auto *zero=compare ? dyn_cast<ConstantInt>(compare->getOperand(
          compare->getOperand(0)==call ? 1 : 0)) : nullptr;
      equality &= compare && compare->isEquality() && zero && zero->isZero();
    }
    for(unsigned argument=0;argument<2;++argument) {
      auto *pointer=dyn_cast<PointerType>(call->getArgOperand(argument)->getType());
      equality &= pointer && !pointer->getAddressSpace();
    }
    if(equality)calls.push_back(call);
  }
  for(CallInst *call:calls) {
    IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
    uint64_t length=cast<ConstantInt>(call->getArgOperand(2))->getZExtValue();
    Value *difference=builder.getInt64(0);
    for(uint64_t offset=0;offset<length;) {
      unsigned bytes=8;
      while(bytes>length-offset)bytes/=2;
      auto *type=builder.getIntNTy(bytes*8);
      Value *words[2];
      for(unsigned argument=0;argument<2;++argument) {
        auto *address=builder.CreateGEP(builder.getInt8Ty(),call->getArgOperand(argument),
            builder.getInt64(offset),"compare.bytes");
        auto *word=builder.CreateAlignedLoad(type,address,Align(1),"compare.word");
        word->setMetadata("ebpfos.memory.equality",MDNode::get(module.getContext(),{}));
        words[argument]=builder.CreateZExtOrTrunc(word,builder.getInt64Ty());
      }
      difference=builder.CreateOr(difference,builder.CreateXor(words[0],words[1]));
      offset+=bytes;
    }
    // Magnitude is unobserved. Preserve the zero/nonzero predicate, including
    // the zero-byte/no-read case, without reading beyond either input extent.
    auto *result=builder.CreateZExt(builder.CreateICmpNE(difference,builder.getInt64(0)),
        call->getType());
    call->replaceAllUsesWith(result);call->eraseFromParent();
  }
  return calls.size();
}
} // namespace ebpfos
