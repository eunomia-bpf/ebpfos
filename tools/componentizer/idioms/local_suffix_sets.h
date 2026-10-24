// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/PatternMatch.h"

namespace ebpfos {
// Clear an exact suffix of a fixed local object with one absolute byte index.
// The ordinary expansion uses base+start+iteration and length=end-start;
// proving each scalar independently loses that correlation. Keep every byte
// of the source window, including zero-length suffixes, and compare the actual
// object index with its original end before each access. This grants no extent
// or pointer fact and introduces no source work limit.
inline bool expandLocalSuffixSet(llvm::MemSetInst &set) {
  using namespace llvm;
  if(set.isVolatile() || set.getDestAddressSpace() ||
      !set.getLength()->getType()->isIntegerTy(64))return false;
  auto *startAddress=dyn_cast<GetElementPtrInst>(set.getRawDest());
  auto *length=dyn_cast<BinaryOperator>(set.getLength());
  if(!startAddress || !startAddress->getSourceElementType()->isIntegerTy(8) ||
      startAddress->getNumIndices()!=1 || !length ||
      length->getOpcode()!=Instruction::Sub)return false;
  Value *start=startAddress->getOperand(1);
  auto *end=dyn_cast<ConstantInt>(length->getOperand(0));
  auto *object=dyn_cast<AllocaInst>(startAddress->getPointerOperand());
  if(!end || !start->getType()->isIntegerTy(64) ||
      length->getOperand(1)!=start || !object || !object->isStaticAlloca() ||
      object->getAddressSpace())return false;
  auto *count=dyn_cast<ConstantInt>(object->getArraySize());
  const DataLayout &layout=set.getModule()->getDataLayout();
  if(!count || count->getValue().getActiveBits()>63 ||
      layout.getIndexSizeInBits(0)!=64)return false;
  auto element=layout.getTypeAllocSize(object->getAllocatedType());
  if(element.isScalable())return false;
  unsigned __int128 bytes=static_cast<unsigned __int128>(element.getFixedValue())*
      count->getZExtValue();
  if(!bytes || bytes>INT64_MAX || end->getValue()!=APInt(64,uint64_t(bytes)))return false;
  auto range=computeConstantRange(start,false,true,nullptr,&set);
  if(range.isEmptySet() || range.getUnsignedMax().ugt(end->getValue()))return false;
  auto *from=set.getParent();auto *function=from->getParent();
  auto *done=from->splitBasicBlock(&set,"suffix.set.done");
  from->getTerminator()->eraseFromParent();
  auto *test=BasicBlock::Create(set.getContext(),"suffix.set.test",function,done);
  auto *body=BasicBlock::Create(set.getContext(),"suffix.set.byte",function,done);
  IRBuilder<> entry(from);entry.SetCurrentDebugLocation(set.getDebugLoc());entry.CreateBr(test);
  IRBuilder<> check(test);check.SetCurrentDebugLocation(set.getDebugLoc());
  auto *index=check.CreatePHI(start->getType(),2,"suffix.set.index");index->addIncoming(start,from);
  check.CreateCondBr(check.CreateICmpULT(index,end),body,done);
  IRBuilder<> write(body);write.SetCurrentDebugLocation(set.getDebugLoc());
  auto *address=write.CreateGEP(write.getInt8Ty(),object,index,"suffix.set.address");
  auto *store=write.CreateStore(set.getValue(),address);store->setAlignment(Align(1));
  // Keep the source write declaration. A bulk operation's other access-size
  // metadata does not describe each individual byte store.
  if(auto *owner=set.getMetadata("ebpfos.source.write.function"))
    store->setMetadata("ebpfos.source.write.function",owner);
  auto *next=write.CreateAdd(index,write.getInt64(1),"suffix.set.next");
  write.CreateBr(test);index->addIncoming(next,body);
  // The caller erases the intrinsic, as with LLVM's standard expansion.
  errs()<<"LOCAL_SUFFIX_SET "<<function->getName()<<" bytes="<<uint64_t(bytes)<<'\n';
  return true;
}

// Already compiled units can contain LLVM's ordinary byte-loop expansion.
// Canonicalize that same exact suffix without re-inferring any interface.
inline bool canonicalizeLocalSuffixLoop(llvm::Loop &loop) {
  using namespace llvm;
  auto *block=loop.getHeader(),*entry=loop.getLoopPredecessor();
  if(loop.getNumBlocks()!=1 || !entry || loop.getLoopLatch()!=block ||
      std::distance(block->phis().begin(),block->phis().end())!=1)return false;
  auto *index=&*block->phis().begin();
  if(!index->getType()->isIntegerTy(64) || index->getNumIncomingValues()!=2)return false;
  auto *zero=dyn_cast_or_null<ConstantInt>(index->getIncomingValueForBlock(entry));
  auto *step=dyn_cast_or_null<BinaryOperator>(index->getIncomingValueForBlock(block));
  if(!zero || !zero->isZero() || !step || step->getOpcode()!=Instruction::Add ||
      step->getOperand(0)!=index || !PatternMatch::match(step->getOperand(1),PatternMatch::m_One()))return false;
  auto *branch=dyn_cast<BranchInst>(block->getTerminator());
  auto *compare=branch && branch->isConditional()?dyn_cast<ICmpInst>(branch->getCondition()):nullptr;
  if(!compare || compare->getPredicate()!=ICmpInst::ICMP_ULT ||
      compare->getOperand(0)!=step || branch->getSuccessor(0)!=block ||
      !compare->hasOneUse())return false;
  auto *outside=branch->getSuccessor(1);
  if(outside==block || !outside->phis().empty())return false;
  auto *length=dyn_cast<BinaryOperator>(compare->getOperand(1));
  auto *end=length && length->getOpcode()==Instruction::Sub?
      dyn_cast<ConstantInt>(length->getOperand(0)):nullptr;
  if(!end)return false;
  Value *start=length->getOperand(1);
  StoreInst *store=nullptr;GetElementPtrInst *address=nullptr,*base=nullptr;
  for(Instruction &op:*block)if(auto *write=dyn_cast<StoreInst>(&op)) {
    if(store || write->isAtomic() || write->isVolatile() ||
        !write->getValueOperand()->getType()->isIntegerTy(8) ||
        !loop.isLoopInvariant(write->getValueOperand()))return false;
    store=write;address=dyn_cast<GetElementPtrInst>(write->getPointerOperand());
  }
  if(!store || !address || !address->hasOneUse() || address->getNumIndices()!=1 ||
      !address->getSourceElementType()->isIntegerTy(8) || address->getOperand(1)!=index)return false;
  base=dyn_cast<GetElementPtrInst>(address->getPointerOperand());
  if(!base || loop.contains(base) || base->getNumIndices()!=1 ||
      !base->getSourceElementType()->isIntegerTy(8) || base->getOperand(1)!=start)return false;
  auto *object=dyn_cast<AllocaInst>(base->getPointerOperand());
  if(!object || !object->isStaticAlloca() || object->getAddressSpace())return false;
  auto *count=dyn_cast<ConstantInt>(object->getArraySize());
  const auto &layout=block->getModule()->getDataLayout();
  if(!count || count->getValue().getActiveBits()>63 || layout.getIndexSizeInBits(0)!=64)return false;
  auto element=layout.getTypeAllocSize(object->getAllocatedType());
  if(element.isScalable())return false;
  unsigned __int128 bytes=static_cast<unsigned __int128>(element.getFixedValue())*count->getZExtValue();
  if(!bytes || bytes>INT64_MAX || end->getValue()!=APInt(64,uint64_t(bytes)))return false;
  auto range=computeConstantRange(start,false,true,nullptr,store);
  if(range.isEmptySet() || range.getUnsignedMax().ugt(end->getValue()))return false;
  // With a possibly empty suffix, retain the original zero-length bypass.
  if(range.getUnsignedMax()==end->getValue()) {
    auto *before=dyn_cast<BranchInst>(entry->getTerminator());
    auto *test=before && before->isConditional()?dyn_cast<ICmpInst>(before->getCondition()):nullptr;
    if(!test || !test->isEquality())return false;
    Value *other=nullptr;
    if(test->getOperand(0)==length)other=test->getOperand(1);
    if(test->getOperand(1)==length)other=test->getOperand(0);
    auto *value=dyn_cast_or_null<ConstantInt>(other);
    if(!value || !value->isZero() ||
        before->getSuccessor(test->getPredicate()==ICmpInst::ICMP_NE?0:1)!=block ||
        before->getSuccessor(test->getPredicate()==ICmpInst::ICMP_NE?1:0)!=outside)return false;
  }
  for(Instruction &op:*block)
    if(&op!=index && &op!=step && &op!=compare && &op!=branch &&
        &op!=address && &op!=store && !isa<DbgInfoIntrinsic>(op))return false;
  for(User *user:index->users())
    if(user!=step && user!=address && !isa<DbgInfoIntrinsic>(user))return false;
  for(User *user:step->users())if(user!=index && user!=compare)return false;
  auto *test=BasicBlock::Create(block->getContext(),"suffix.index.test",block->getParent(),block);
  IRBuilder<> guard(test);guard.SetCurrentDebugLocation(store->getDebugLoc());
  auto *absolute=guard.CreatePHI(index->getType(),2,"suffix.index");
  absolute->addIncoming(start,entry);absolute->addIncoming(step,block);
  guard.CreateCondBr(guard.CreateICmpULT(absolute,end),block,outside);
  auto *incoming=entry->getTerminator();
  for(unsigned i=0;i<incoming->getNumSuccessors();++i)
    if(incoming->getSuccessor(i)==block)incoming->setSuccessor(i,test);
  IRBuilder<> pointer(address);pointer.SetCurrentDebugLocation(address->getDebugLoc());
  address->replaceAllUsesWith(pointer.CreateGEP(pointer.getInt8Ty(),object,absolute,"suffix.address"));
  address->eraseFromParent();step->setOperand(0,absolute);
  IRBuilder<> back(branch);back.SetCurrentDebugLocation(branch->getDebugLoc());
  auto *again=back.CreateBr(test);
  if(auto *metadata=branch->getMetadata(LLVMContext::MD_loop))again->setMetadata(LLVMContext::MD_loop,metadata);
  branch->eraseFromParent();compare->eraseFromParent();
  index->replaceAllUsesWith(absolute);index->eraseFromParent();
  errs()<<"LOCAL_SUFFIX_LOOP "<<block->getParent()->getName()<<" bytes="<<uint64_t(bytes)<<'\n';
  return true;
}

inline unsigned canonicalizeLocalSuffixSets(llvm::Module &module) {
  unsigned changed=0;
  for(llvm::Function &function:module)if(!function.isDeclaration())for(;;) {
    llvm::DominatorTree dominance(function);llvm::LoopInfo loops(dominance);bool one=false;
    for(llvm::Loop *loop:loops.getLoopsInPreorder())if(canonicalizeLocalSuffixLoop(*loop)) {
      ++changed;one=true;break;
    }
    if(!one)break;
  }
  return changed;
}
} // namespace ebpfos
