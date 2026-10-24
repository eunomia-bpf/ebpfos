// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_compile_scope.h"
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
#include <optional>
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// The complete symbol allocation supplies the extent. A pointee
// description cannot prove an allocation size: formal/loaded pointers may
// address arrays and must remain outside this rule. No trust or write grant.
inline std::optional<uint64_t> completeScalarAllocation(llvm::Value *value,const BTF &image,
                               const llvm::DataLayout &layout) {
  using namespace llvm;
  if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return {};
  if(auto *global=dyn_cast<GlobalVariable>(value)) {
    // A local definition supplies its exact allocation. Only scalar integer
    // arrays qualify: pointer cells, records and external storage retain
    // their existing source/native allocation checks.
    auto scalarArray=[](auto &&self,Type *type)->bool {
      if(auto *array=dyn_cast<ArrayType>(type))
        return array->getNumElements() && self(self,array->getElementType());
      return type->isIntegerTy(8) || type->isIntegerTy(16) ||
          type->isIntegerTy(32) || type->isIntegerTy(64);
    };
    if(global->hasLocalLinkage() && global->hasInitializer() &&
        !global->isThreadLocal() && !global->isExternallyInitialized() &&
        isa<ArrayType>(global->getValueType()) &&
        scalarArray(scalarArray,global->getValueType())) {
      auto bytes=layout.getTypeAllocSize(global->getValueType());
      // Constant-address dispatch is an IR expansion. Keep large allocations
      // unchanged rather than making compilation proportional to their size.
      if(!bytes.isScalable() && bytes.getFixedValue()<=4096)
        return bytes.getFixedValue();
    }
    // Offset-table reads remain part of the existing CPU-instance producer.
    // Its template/selection contract must see that original expression.
    if(global->getSection()!=".ksyms" || global->isThreadLocal() ||
        global->getName()=="__per_cpu_offset" ||
        !global->getValueType()->isSized())return {};
    auto bytes=layout.getTypeAllocSize(global->getValueType());
    if(bytes.isScalable() || !bytes.getFixedValue())return {};
    auto roots=image.storageVariables(global->getName());
    if(roots.size()!=1)return {};
    auto *variable=image.type(roots.front());
    unsigned root=variable && btf_is_var(variable) ? variable->type:0;
    std::set<unsigned> active;
    auto native=root ? btf__resolve_size(image.data,root) : -1;
    if(native>0 && uint64_t(native)==bytes.getFixedValue() && image.scalarStorage(root,active))
      return bytes.getFixedValue();
  }
  return {};

}

inline unsigned lowerCheckedTypedWords(llvm::Module &module,const BTF &image,
    llvm::json::Array &records,llvm::SmallPtrSetImpl<llvm::Function *> &changed) {
  using namespace llvm;
  const auto &layout=module.getDataLayout();
  if(layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return 0;
  struct Term {WeakTrackingVH index;APInt scale;};
  struct Plan {Instruction *access;WeakTrackingVH base;unsigned operand,bytes;
    SmallVector<Term,4> terms;APInt constant;uint64_t extent;};
  SmallVector<Plan,16> plans;
  for(auto &function:module)if(ebpfos::checkedCompileFunction(function))for(auto &instruction:instructions(function)) {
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
    auto extent=completeScalarAllocation(base,image,layout);
    while(!extent) {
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
      extent=completeScalarAllocation(base,image,layout);
    }
    if(!valid || terms.empty() || !extent || *extent<bits/8)continue;
    SmallVector<Term,4> tracked;
    for(auto &[index,scale]:terms)tracked.push_back({index,scale});
    plans.push_back({&instruction,base,operand,bits/8,std::move(tracked),constant,*extent});
  }
  if(plans.empty())return 0;
  unsigned trap=component_link::terminalTrapDescriptor(module,image);
  auto callbacks=component_link::exceptionCallbackClosure(module);
  auto *path=std::getenv("EBPFOS_TYPE_BTF");
  bool stock=path && component_link::hasStockExceptionUnwinder(path);
  std::unique_ptr<ImageTypes> types;
  if(stock)types=std::make_unique<ImageTypes>(path,layout);
  unsigned lowered=0;
  for(auto &plan:plans) {
    auto *access=plan.access;auto *function=access->getFunction();
    auto *exception=stock && !callbacks.contains(function) ?
        component_link::checkedExceptionExit(module,*types,"checked-index-uses") : nullptr;
    // Absent a usable stock exit or terminal instruction, preserve refusal.
    if(!exception && !trap)continue;
    IRBuilder<> builder(access);builder.SetCurrentDebugLocation(access->getDebugLoc());
    Value *offset=ConstantInt::get(module.getContext(),plan.constant);
    for(auto &[index,scale]:plan.terms)
      offset=builder.CreateAdd(offset,builder.CreateMul(builder.CreateSExtOrTrunc(index,builder.getInt64Ty()),
          ConstantInt::get(module.getContext(),scale)),"typed.word.offset");
    KnownBits known=computeKnownBits(offset,layout,0,nullptr,access);
    bool allInside=known.getMaxValue().ule(APInt(64,plan.extent-plan.bytes));
    // A non-power-of-two record stride has more structure than known bits.
    // When its original index cannot wrap, retain both the source range and
    // the exact stride residue. Otherwise impossible addresses would become
    // apparent writers of unrelated fields during the later write census.
    MapVector<Value *,APInt> affineTerms;APInt affineConstant=plan.constant;
    unsigned work=64;
    auto collect=[&](auto &&self,Value *value,APInt factor,unsigned depth)->void {
      if(factor.isZero())return;
      if(auto *constant=dyn_cast<ConstantInt>(value)) {
        affineConstant+=constant->getValue().sextOrTrunc(64)*factor;return;
      }
      if(depth<32 && work && value->getType()->isIntegerTy(64)) {
        --work;
        if(auto *operation=dyn_cast<BinaryOperator>(value)) {
          unsigned opcode=operation->getOpcode();
          if(opcode==Instruction::Add || opcode==Instruction::Sub) {
            self(self,operation->getOperand(0),factor,depth+1);
            self(self,operation->getOperand(1),opcode==Instruction::Sub ? -factor:factor,depth+1);return;
          }
          if(opcode==Instruction::Mul)
            for(unsigned side=0;side<2;++side)
              if(auto *constant=dyn_cast<ConstantInt>(operation->getOperand(side))) {
                self(self,operation->getOperand(1-side),factor*constant->getValue(),depth+1);return;
              }
          if(opcode==Instruction::Shl)
            if(auto *shift=dyn_cast<ConstantInt>(operation->getOperand(1));shift && shift->getZExtValue()<64) {
              self(self,operation->getOperand(0),factor.shl(shift->getZExtValue()),depth+1);return;
            }
        }
      }
      auto [found,inserted]=affineTerms.try_emplace(value,APInt(64,0));found->second+=factor;
    };
    for(auto &[index,scale]:plan.terms)collect(collect,index,scale,0);
    for(auto iterator=affineTerms.begin();iterator!=affineTerms.end();)
      if(iterator->second.isZero())iterator=affineTerms.erase(iterator);else ++iterator;
    bool affine=affineTerms.empty();int64_t low=affineConstant.getSExtValue(),high=low;uint64_t stride=0;
    if(affineTerms.size()==1) {
      auto &[index,scale]=affineTerms.front();
      // Sign extension preserves the narrower signed range even when its
      // unknown sign leaves every high bit individually unknown.
      Value *rangeIndex=index;
      while(auto *extension=dyn_cast<SExtInst>(rangeIndex))rangeIndex=extension->getOperand(0);
      auto bits=computeKnownBits(rangeIndex,layout,0,nullptr,access);
      int64_t first,last;
      if(!__builtin_mul_overflow(bits.getSignedMinValue().getSExtValue(),scale.getSExtValue(),&first) &&
          !__builtin_mul_overflow(bits.getSignedMaxValue().getSExtValue(),scale.getSExtValue(),&last)) {
        if(first>last)std::swap(first,last);
        affine=!__builtin_add_overflow(first,affineConstant.getSExtValue(),&low) &&
            !__builtin_add_overflow(last,affineConstant.getSExtValue(),&high);
        stride=scale.abs().getZExtValue();
      }
    }
    allInside|=affine && low>=0 && uint64_t(high)<=plan.extent-plan.bytes;
    SmallVector<uint64_t,16> choices;
    for(uint64_t byte=0;byte<=plan.extent-plan.bytes;++byte) {
      APInt candidate(64,byte);
      if((candidate&known.Zero)!=0 || (~candidate&known.One)!=0)continue;
      if(affine) {
        if(low>int64_t(byte) || high<int64_t(byte))continue;
        APInt delta=APInt(128,byte)-affineConstant.sext(128);
        if(stride ? !delta.srem(APInt(128,stride)).isZero() : !delta.isZero())continue;
      }
      choices.push_back(byte);
    }
    // Retain the existing rejection when no valid source address is possible.
    if(choices.empty()) {
      if(auto *instruction=dyn_cast<Instruction>(offset))RecursivelyDeleteTriviallyDeadInstructions(instruction);
      continue;
    }
    auto *before=access->getParent();auto *after=before->splitBasicBlock(access,"typed.word.result");
    before->getTerminator()->eraseFromParent();
    auto *failure=BasicBlock::Create(module.getContext(),"typed.word.outside",function,after);
    builder.SetInsertPoint(before);auto *dispatch=builder.CreateSwitch(offset,failure);
    auto *result=access->getType()->isVoidTy()?nullptr:
        PHINode::Create(access->getType(),0,"typed.word.value",access);
    unsigned arms=0;
    for(uint64_t byte:choices) {
      auto *arm=BasicBlock::Create(module.getContext(),"typed.word.cell",function,after);
      dispatch->addCase(builder.getInt64(byte),arm);builder.SetInsertPoint(arm);
      auto *copy=access->clone();copy->setOperand(plan.operand,
          builder.CreateGEP(builder.getInt8Ty(),plan.base,builder.getInt64(byte)));
      builder.Insert(copy);if(result)result->addIncoming(copy,arm);builder.CreateBr(after);++arms;
    }
    builder.SetInsertPoint(failure);
    if(!allInside && exception) {
      component_link::closeCompilerRcuBeforeTerminal(builder);
      builder.CreateCall(exception,{builder.getInt64(uint64_t(int64_t(-34)))});
      auto *type=function->getReturnType();
      if(type->isVoidTy())builder.CreateRetVoid();
      else builder.CreateRet(type->isIntegerTy() ?
          ConstantInt::get(type,uint64_t(int64_t(-34))) : Constant::getNullValue(type));
    } else {
      if(!allInside)asm_lifter::emitTerminalTrap(builder,trap);
      builder.CreateUnreachable();
    }
    Value *old=access->getOperand(plan.operand);
    if(result)access->replaceAllUsesWith(result);access->eraseFromParent();
    if(auto *instruction=dyn_cast<Instruction>(old))RecursivelyDeleteTriviallyDeadInstructions(instruction);
    changed.insert(function);records.push_back(json::Object{{"function",function->getName()},
        {"typed_word_bytes",int64_t(plan.extent)},{"access_bytes",int64_t(plan.bytes)},{"constant_arms",int64_t(arms)},
        {"failure",allInside?"proven allocation bound":exception?"stock exception -ERANGE":"existing terminal instruction"}});
    ++lowered;
  }
  return lowered;
}
} // namespace ebpfos
