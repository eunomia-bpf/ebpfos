// SPDX-License-Identifier: GPL-2.0-only
// Expose fixed local record alternatives to ordinary scalar replacement.
// Keep each memory operation at its source point and execute exactly one arm.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Scalar/SROA.h"
#include "llvm/Transforms/Utils/Local.h"
#include <map>
using namespace llvm;
namespace {
struct LocalAddress { AllocaInst *allocation; int64_t offset; };
struct Access { Instruction *operation; unsigned operand; int64_t offset; uint64_t bytes; };
bool address(Value *value,const DataLayout &layout,LocalAddress &result) {
 int64_t offset=0;
 auto *allocation=dyn_cast<AllocaInst>(GetPointerBaseWithConstantOffset(value,offset,layout));
 if(!allocation || !allocation->isStaticAlloca() || allocation->getAddressSpace())return false;
 result={allocation,offset};return true;
}
bool fits(const LocalAddress &base,int64_t relative,uint64_t width,const DataLayout &layout) {
 int64_t offset;
 if(__builtin_add_overflow(base.offset,relative,&offset) || offset<0)return false;
 auto size=base.allocation->getAllocationSize(layout);
 return size && !size->isScalable() && uint64_t(offset)<=size->getFixedValue() &&
     width<=size->getFixedValue()-uint64_t(offset);
}
// No pointer observation, escaping call or variable address calculation may
// disappear. Only fixed-size memory operands and constant GEPs are distributed.
bool accesses(Value *pointer,int64_t offset,SmallVectorImpl<Access> &operations,
              SmallPtrSetImpl<Value *> &seen,const DataLayout &layout) {
 if(!seen.insert(pointer).second)return false;
 for(Use &use:pointer->uses()) {
  auto *instruction=dyn_cast<Instruction>(use.getUser());
  if(!instruction)return false;
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  if(auto *gep=dyn_cast<GetElementPtrInst>(instruction)) {
   APInt displacement(layout.getIndexTypeSizeInBits(gep->getType()),0);int64_t next;
   if(use.getOperandNo()!=0 || !gep->accumulateConstantOffset(layout,displacement) ||
       !displacement.isSignedIntN(64) || __builtin_add_overflow(offset,displacement.getSExtValue(),&next) ||
       !accesses(gep,next,operations,seen,layout))return false;
   continue;
  }
  if(auto *cast=dyn_cast<BitCastInst>(instruction)) {
   if(!cast->getType()->isPointerTy() || !accesses(cast,offset,operations,seen,layout))return false;
   continue;
  }
  Type *type=nullptr;
  if(auto *load=dyn_cast<LoadInst>(instruction)) {
   if(use.getOperandNo()!=LoadInst::getPointerOperandIndex())return false;
   type=load->getType();
  } else if(auto *store=dyn_cast<StoreInst>(instruction)) {
   if(use.getOperandNo()!=StoreInst::getPointerOperandIndex())return false;
   type=store->getValueOperand()->getType();
  } else if(auto *memory=dyn_cast<MemIntrinsic>(instruction)) {
   auto *length=dyn_cast<ConstantInt>(memory->getLength());
   if(!length || length->getValue().getActiveBits()>64 ||
       (use.getOperandNo()!=0 && (!isa<MemTransferInst>(memory) || use.getOperandNo()!=1)))return false;
   operations.push_back({instruction,use.getOperandNo(),offset,length->getZExtValue()});continue;
  } else return false;
  auto width=layout.getTypeStoreSize(type);
  if(width.isScalable())return false;
  operations.push_back({instruction,use.getOperandNo(),offset,width.getFixedValue()});
 }
 return true;
}
struct StackRecordChoices : PassInfoMixin<StackRecordChoices> {
 PreservedAnalyses run(Function &function,FunctionAnalysisManager &analyses) {
  if(function.isDeclaration())return PreservedAnalyses::all();
  const auto &layout=function.getParent()->getDataLayout();
  if(!Triple(function.getParent()->getTargetTriple()).isBPF())return PreservedAnalyses::all();
  // Leave small frames on the ordinary pipeline. Large fixed local records
  // are where pointer merges obstruct scalar replacement and waste space.
  uint64_t localBytes=0;
  for(auto &block:function)for(auto &instruction:block)
   if(auto *allocation=dyn_cast<AllocaInst>(&instruction);allocation && allocation->isStaticAlloca()) {
    auto bytes=allocation->getAllocationSize(layout);
    if(!bytes || bytes->isScalable() || __builtin_add_overflow(localBytes,bytes->getFixedValue(),&localBytes))
     return PreservedAnalyses::all();
   }
  if(localBytes<256)return PreservedAnalyses::all();
  SmallVector<PHINode *,8> choices;
  for(auto &block:function)for(auto &phi:block.phis())
   if(phi.getType()->isPointerTy() && !phi.getType()->getPointerAddressSpace())choices.push_back(&phi);
  unsigned changed=0;
  for(auto *choice:choices) {
   SmallVector<LocalAddress,4> alternatives;SmallVector<unsigned,4> incoming;
   bool valid=true;
   for(Value *value:choice->incoming_values()) {
    LocalAddress local;
    if(!address(value,layout,local)){valid=false;break;}
    unsigned index=0;
    while(index<alternatives.size() && (alternatives[index].allocation!=local.allocation ||
        alternatives[index].offset!=local.offset))++index;
    if(index==alternatives.size())alternatives.push_back(local);
    incoming.push_back(index);
   }
   if(!valid || alternatives.size()<2 || alternatives.size()>8)continue;
   SmallVector<Access,32> operations;SmallPtrSet<Value *,32> seen;
   if(!accesses(choice,0,operations,seen,layout) || operations.empty())continue;
   // One instruction can use the selected address in several operands. Keep
   // those correlated rather than introducing independent memory operations.
   std::map<Instruction *,SmallVector<Access,2>> grouped;
   for(auto access:operations) {
    for(auto base:alternatives)if(!fits(base,access.offset,access.bytes,layout))valid=false;
    grouped[access.operation].push_back(access);
   }
   if(!valid)continue;
   auto *selector=PHINode::Create(Type::getInt32Ty(function.getContext()),incoming.size(),
       "local.record.choice",choice);
   for(unsigned i=0;i<incoming.size();++i)
    selector->addIncoming(ConstantInt::get(selector->getType(),incoming[i]),choice->getIncomingBlock(i));
   // Use source order, independent of allocator addresses, for stable output.
   SmallVector<Instruction *,32> ordered;
   for(auto &block:function)for(auto &instruction:block)if(grouped.count(&instruction))ordered.push_back(&instruction);
   for(auto *operation:ordered) {
    auto *before=operation->getParent();
    auto *after=before->splitBasicBlock(operation,"local.record.continue");
    before->getTerminator()->eraseFromParent();
    SmallVector<BasicBlock *,4> arms;
    for(unsigned i=0;i<alternatives.size();++i)
     arms.push_back(BasicBlock::Create(function.getContext(),"local.record.arm",&function,after));
    auto *dispatch=SwitchInst::Create(selector,arms.back(),alternatives.size()-1,before);
    dispatch->setDebugLoc(operation->getDebugLoc());
    for(unsigned i=0;i+1<arms.size();++i)dispatch->addCase(ConstantInt::get(cast<IntegerType>(selector->getType()),i),arms[i]);
    PHINode *result=nullptr;
    if(!operation->getType()->isVoidTy())result=PHINode::Create(operation->getType(),arms.size(),"local.record.value",&after->front());
    for(unsigned i=0;i<arms.size();++i) {
     IRBuilder<> builder(arms[i]);builder.SetCurrentDebugLocation(operation->getDebugLoc());
     auto *copy=operation->clone();
     for(auto access:grouped[operation]) {
      int64_t offset=alternatives[i].offset+access.offset;
      Value *pointer=builder.CreateConstGEP1_64(builder.getInt8Ty(),alternatives[i].allocation,offset);
      copy->setOperand(access.operand,pointer);
     }
     builder.Insert(copy);builder.CreateBr(after);
     if(result)result->addIncoming(copy,arms[i]);
    }
    if(result)operation->replaceAllUsesWith(result);
    operation->eraseFromParent();
   }
   // Remove the old address graph after every actual access was replaced.
   WeakTrackingVH oldChoice(choice);
   SmallVector<WeakTrackingVH,16> dead;
   for(Value *value:seen)if(auto *instruction=dyn_cast<Instruction>(value);instruction!=choice)dead.push_back(instruction);
   for(auto it=dead.rbegin();it!=dead.rend();++it)
    if(auto *instruction=dyn_cast_or_null<Instruction>(*it);instruction && instruction->use_empty())
     RecursivelyDeleteTriviallyDeadInstructions(instruction);
   if(auto *instruction=dyn_cast_or_null<Instruction>(oldChoice);instruction && instruction->use_empty())instruction->eraseFromParent();
   ++changed;
  }
  if(!changed)return PreservedAnalyses::all();
  analyses.invalidate(function,PreservedAnalyses::none());
  SROAPass(SROAOptions::ModifyCFG).run(function,analyses);
  if(verifyFunction(function,&errs()))report_fatal_error("invalid local record selection lowering");
  outs()<<"stack_record_choices "<<function.getName()<<" merges="<<changed<<'\n';
  return PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
 return {LLVM_PLUGIN_API_VERSION,"ebpfos-stack-record-choices",LLVM_VERSION_STRING,
  [](PassBuilder &builder) {
   builder.registerPipelineParsingCallback([](StringRef name,FunctionPassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
    if(name!="ebpfos-stack-record-choices")return false;
    passes.addPass(StackRecordChoices());return true;
   });
  }};
}
