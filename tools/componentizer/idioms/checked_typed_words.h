// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../component_link/exception_paths.h"
#include "../plan/asm_terminal_trap.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Support/JSON.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// The complete symbol allocation supplies the eight-byte extent. A pointee
// description cannot prove an allocation size: formal/loaded pointers may
// address arrays and must remain outside this rule. No trust or write grant.
inline bool completeScalarWord(llvm::Value *value,const BTF &image,
                               const llvm::DataLayout &layout) {
  using namespace llvm;
  if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return false;
  if(auto *global=dyn_cast<GlobalVariable>(value)) {
    if(global->getSection()!=".ksyms" || global->isThreadLocal() ||
        !global->getValueType()->isSized() ||
        layout.getTypeAllocSize(global->getValueType())!=TypeSize::getFixed(8))return false;
    auto roots=image.storageVariables(global->getName());
    if(roots.size()!=1)return false;
    auto *variable=image.type(roots.front());
    unsigned root=variable && btf_is_var(variable) ? variable->type:0;
    std::set<unsigned> active;
    return root && btf__resolve_size(image.data,root)==8 && image.scalarStorage(root,active);
  }
  return false;

}

inline unsigned lowerCheckedTypedWords(llvm::Module &module,const BTF &image,
    llvm::json::Array &records,llvm::SmallPtrSetImpl<llvm::Function *> &changed) {
  using namespace llvm;
  const auto &layout=module.getDataLayout();
  if(layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return 0;
  struct Term {WeakTrackingVH index;APInt scale;};
  struct Plan {Instruction *access;WeakTrackingVH base;unsigned operand,bytes;
    SmallVector<Term,4> terms;APInt constant;};
  SmallVector<Plan,16> plans;
  for(auto &function:module)for(auto &instruction:instructions(function)) {
    Value *address=nullptr;Type *type=nullptr;unsigned operand=0;
    if(auto *load=dyn_cast<LoadInst>(&instruction)) {address=load->getPointerOperand();type=load->getType();}
    else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      address=store->getPointerOperand();type=store->getValueOperand()->getType();operand=1;
    } else if(auto *update=dyn_cast<AtomicRMWInst>(&instruction)) {address=update->getPointerOperand();type=update->getValOperand()->getType();}
    else if(auto *exchange=dyn_cast<AtomicCmpXchgInst>(&instruction)) {address=exchange->getPointerOperand();type=exchange->getCompareOperand()->getType();}
    if(!address || !type->isIntegerTy() || address->getType()->getPointerAddressSpace())continue;
    unsigned bits=type->getIntegerBitWidth();
    if(bits!=8 && bits!=16 && bits!=32 && bits!=64)continue;
    Value *base=address;MapVector<Value *,APInt> terms;APInt constant(64,0);bool valid=true;
    unsigned depth=0;
    while(!completeScalarWord(base,image,layout)) {
      auto *gep=dyn_cast<GEPOperator>(base);
      if(!gep || gep->getPointerAddressSpace() || ++depth>32) {valid=false;break;}
      MapVector<Value *,APInt> part;APInt offset(64,0);
      if(!gep->collectOffset(layout,64,part,offset)) {valid=false;break;}
      constant+=offset;
      for(auto &[index,scale]:part) {
        if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64) {valid=false;break;}
        auto [found,inserted]=terms.try_emplace(index,APInt(64,0));found->second+=scale;
      }
      if(!valid)break;
      base=gep->getPointerOperand();
    }
    if(!valid || terms.empty())continue;
    SmallVector<Term,4> tracked;
    for(auto &[index,scale]:terms)tracked.push_back({index,scale});
    plans.push_back({&instruction,base,operand,bits/8,std::move(tracked),constant});
  }
  if(plans.empty())return 0;
  unsigned trap=component_link::terminalTrapDescriptor(module,image);
  // Without the existing terminal instruction, keep the original rejection.
  if(!trap)return 0;
  for(auto &plan:plans) {
    auto *access=plan.access;auto *function=access->getFunction();
    IRBuilder<> builder(access);builder.SetCurrentDebugLocation(access->getDebugLoc());
    Value *offset=ConstantInt::get(module.getContext(),plan.constant);
    for(auto &[index,scale]:plan.terms)
      offset=builder.CreateAdd(offset,builder.CreateMul(builder.CreateSExtOrTrunc(index,builder.getInt64Ty()),
          ConstantInt::get(module.getContext(),scale)),"typed.word.offset");
    KnownBits known=computeKnownBits(offset,layout,0,nullptr,access);
    bool allInside=known.getMaxValue().ule(APInt(64,8-plan.bytes));
    auto *before=access->getParent();auto *after=before->splitBasicBlock(access,"typed.word.result");
    before->getTerminator()->eraseFromParent();
    auto *failure=BasicBlock::Create(module.getContext(),"typed.word.outside",function,after);
    builder.SetInsertPoint(before);auto *dispatch=builder.CreateSwitch(offset,failure,9-plan.bytes);
    auto *result=access->getType()->isVoidTy()?nullptr:
        PHINode::Create(access->getType(),9-plan.bytes,"typed.word.value",access);
    unsigned arms=0;
    for(unsigned byte=0;byte<=8-plan.bytes;++byte) {
      APInt candidate(64,byte);
      if((candidate&known.Zero)!=0 || (~candidate&known.One)!=0)continue;
      auto *arm=BasicBlock::Create(module.getContext(),"typed.word.cell",function,after);
      dispatch->addCase(builder.getInt64(byte),arm);builder.SetInsertPoint(arm);
      auto *copy=access->clone();copy->setOperand(plan.operand,
          builder.CreateGEP(builder.getInt8Ty(),plan.base,builder.getInt64(byte)));
      builder.Insert(copy);if(result)result->addIncoming(copy,arm);builder.CreateBr(after);++arms;
    }
    builder.SetInsertPoint(failure);
    if(!allInside)asm_lifter::emitTerminalTrap(builder,trap);
    builder.CreateUnreachable();
    Value *old=access->getOperand(plan.operand);
    if(result)access->replaceAllUsesWith(result);access->eraseFromParent();
    if(auto *instruction=dyn_cast<Instruction>(old))RecursivelyDeleteTriviallyDeadInstructions(instruction);
    changed.insert(function);records.push_back(json::Object{{"function",function->getName()},
        {"typed_word_bytes",8},{"access_bytes",int64_t(plan.bytes)},{"constant_arms",int64_t(arms)},
        {"failure",allInside?"proven allocation bound":"existing terminal instruction"}});
  }
  return plans.size();
}
} // namespace ebpfos
