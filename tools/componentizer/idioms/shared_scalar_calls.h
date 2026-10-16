// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Support/KnownBits.h"
namespace ebpfos::shared_scalar_detail {
using namespace llvm;
inline bool pure(Function *f){
 if(!f||f->isDeclaration()||!f->doesNotAccessMemory()||!f->doesNotThrow()||!f->hasFnAttribute(Attribute::WillReturn)||f->size()!=1)return false;
 for(auto &i:instructions(f))if(!isa<DbgInfoIntrinsic>(i)&&!isa<ReturnInst>(i)&&!isa<BinaryOperator>(i)&&!isa<CastInst>(i)&&!isa<SelectInst>(i)&&!isa<ICmpInst>(i))return false;
 return true;
}
inline bool equivalent(Value *a,Value *b,unsigned depth=0){
 if(a==b)return true;if(depth>64||a->getType()!=b->getType())return false;
 if(auto *x=dyn_cast<Argument>(a)){auto *y=dyn_cast<Argument>(b);return y&&x->getArgNo()==y->getArgNo();}
 auto *x=dyn_cast<Instruction>(a),*y=dyn_cast<Instruction>(b);
 if(!x||!y||!x->isSameOperationAs(y)||x->getRawSubclassOptionalData()!=y->getRawSubclassOptionalData())return false;
 for(unsigned n=0;n<x->getNumOperands();n++)if(!equivalent(x->getOperand(n),y->getOperand(n),depth+1))return false;
 return true;
}
struct Pair {CallInst *index,*next;};
inline SmallVector<Pair,8> find(Module &m){
 SmallVector<Pair,8> result;
 for(auto &f:m){if(f.isDeclaration())continue;DominatorTree dt(f);SmallVector<CallInst*,8> calls;
  for(auto &i:instructions(f))if(auto *c=dyn_cast<CallInst>(&i))if(pure(c->getCalledFunction())&&!c->isMustTailCall()&&!c->hasOperandBundles())calls.push_back(c);
  for(auto *a:calls){auto *ret=cast<ReturnInst>(a->getCalledFunction()->front().getTerminator());auto *tr=dyn_cast_or_null<TruncInst>(ret->getReturnValue());
   if(!tr||!tr->getType()->isIntegerTy(32)||!tr->getOperand(0)->getType()->isIntegerTy(64))continue;
   auto known=computeKnownBits(tr->getOperand(0),m.getDataLayout());if(known.countMaxActiveBits()>32)continue;
   for(auto *b:calls){if(a==b||!dt.dominates(a,b)||a->arg_size()!=b->arg_size())continue;bool same=true;for(unsigned n=0;n<a->arg_size();n++)same&=a->getArgOperand(n)==b->getArgOperand(n);if(!same)continue;
    auto *end=cast<ReturnInst>(b->getCalledFunction()->front().getTerminator());auto *add=dyn_cast_or_null<BinaryOperator>(end->getReturnValue());if(!add||add->getOpcode()!=Instruction::Add||!add->getType()->isIntegerTy(64))continue;
    auto *one=dyn_cast<ConstantInt>(add->getOperand(1));if(!one||!one->isOne()||!equivalent(tr->getOperand(0),add->getOperand(0)))continue;
    result.push_back({a,b});
   }
  }
 }return result;
}

}
namespace ebpfos {
inline unsigned shareScalarCalls(llvm::Module &module) {
  using namespace llvm;
  auto pairs=shared_scalar_detail::find(module);
  SmallPtrSet<CallInst*,8> removed;unsigned count=0;
  for(auto pair:pairs) {
    if(!removed.insert(pair.next).second)continue;
    IRBuilder<> builder(pair.next);builder.SetCurrentDebugLocation(pair.next->getDebugLoc());
    auto *next=builder.CreateAdd(builder.CreateZExt(pair.index,builder.getInt64Ty()),builder.getInt64(1));
    pair.next->replaceAllUsesWith(next);pair.next->eraseFromParent();++count;
  }
  if(count)errs()<<"shared_scalar_calls "<<count<<'\n';
  return count;
}
}
