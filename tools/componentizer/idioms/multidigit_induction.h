// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicsBPF.h"

namespace ebpfos {
// Plans are captured before the source backedge is redirected through numeric
// iterators. Reconstruct only the source's modular integer affine recurrence.
struct MultidigitInduction {
  llvm::PHINode *phi;
  llvm::Value *initial;
  llvm::APInt stride, minimum, extent;
};
inline llvm::SmallVector<MultidigitInduction,4> multidigitInductions(
    llvm::Loop &loop,llvm::ScalarEvolution *evolution) {
  using namespace llvm;
  SmallVector<MultidigitInduction,4> plans;
  auto *latch=loop.getLoopLatch(),*entry=loop.getLoopPreheader();
  // Keep outer source counters when a complete iteration contains another
  // loop. Reconstructing their carried iterator positions multiplies the
  // abstract states of the child traversals; leaf loops keep one transition.
  if(!evolution||!entry||!latch||!loop.getSubLoops().empty())return plans;
  for(PHINode &phi:loop.getHeader()->phis()) {
    if(phi.getNumIncomingValues()!=2||!phi.getType()->isIntegerTy()||
        phi.getType()->getIntegerBitWidth()>64)continue;
    Value *initial=phi.getIncomingValueForBlock(entry);
    auto *recurrence=dyn_cast<SCEVAddRecExpr>(evolution->getSCEV(&phi));
    if(!recurrence||recurrence->getLoop()!=&loop||!recurrence->isAffine()||
        !loop.isLoopInvariant(initial))continue;
    auto *stride=dyn_cast<SCEVConstant>(recurrence->getStepRecurrence(*evolution));
    if(!stride||stride->getAPInt().isZero())continue;
    auto range=evolution->getUnsignedRange(evolution->getSCEV(&phi));
    if(range.isEmptySet())continue;
    APInt low=range.getUnsignedMin(),extent=range.getUnsignedMax()-low+1;
    plans.push_back({&phi,initial,stride->getAPInt(),low,extent});
  }
  return plans;
}
// Each digit starts at -1, emits 0..end-1, and resumes the source even when
// a higher digit advances and resets the lower digits. Consequently its
// radix is end+1, and position+1 is zero for a freshly reset digit. Using end
// as the radix would skip one source iteration at every carry.
inline void reconstructMultidigitInductions(llvm::ArrayRef<MultidigitInduction> plans,
    llvm::ArrayRef<llvm::PHINode *> positions,unsigned bits,unsigned digitBits,
    llvm::BasicBlock *resume,llvm::BasicBlock *entry) {
  using namespace llvm;
  IRBuilder<> builder(resume->getTerminator());
  for(auto &plan:plans) {
    auto *type=cast<IntegerType>(plan.phi->getType());
    IRBuilder<> begin(entry->getTerminator());
    Value *initial=begin.CreateFreeze(plan.initial,"source.affine.initial");
    plan.phi->setIncomingValueForBlock(entry,initial);
    APInt weight(type->getBitWidth(),1);
    Value *ordinal=ConstantInt::get(type,0);
    for(unsigned digit=0;digit<positions.size();++digit) {
      Value *position=builder.CreateZExtOrTrunc(positions[digit],type);
      ordinal=builder.CreateAdd(ordinal,builder.CreateMul(position,ConstantInt::get(type,weight)));
      unsigned width=std::min(digitBits,bits-digitBits*digit);
      weight*=APInt(type->getBitWidth(),uint64_t(1u<<width)+1);
    }
    Value *value=builder.CreateAdd(initial,builder.CreateMul(ordinal,ConstantInt::get(type,plan.stride)));
    // This projection is an identity over the exact source interval, and
    // retains its bounds when the verifier treats iterator values independently.
    if(!plan.extent.isZero()) {
      auto *low=ConstantInt::get(type,plan.minimum);
      value=builder.CreateSub(value,low);
      value=builder.CreateURem(value,ConstantInt::get(type,plan.extent));
      value=builder.CreateAdd(value,low);
    }
    // Preserve the source lowering's narrow-word normalization after
    // replacing the original backedge value. The intrinsic is an identity;
    // it keeps BPF instruction selection from dropping the zero extension.
    if(type->getBitWidth()<32) {
      auto *word=builder.getInt32Ty();
      auto *keep=Intrinsic::getDeclaration(plan.phi->getModule(),Intrinsic::bpf_passthrough,{word,word});
      value=builder.CreateZExt(value,word);
      value=builder.CreateCall(keep,{builder.getInt32(0),value});
      value=builder.CreateTrunc(value,type);
    }
    plan.phi->setIncomingValueForBlock(resume,value);
    errs()<<"multidigit_iterator_induction "<<plan.phi->getFunction()->getName()
          <<" width="<<type->getBitWidth()<<" digits="<<positions.size()<<'\n';
  }
}
}
