// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "pointer_field_postconditions.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Operator.h"
#include <optional>

namespace ebpfos {
// Instantiate a sequential field-value postcondition using actual storage at
// one direct call. This establishes neither an initialized/published phase nor
// pointer validity, non-nullness, ownership, concurrent stability or permission
// to reload the field. Opaque allocation producers deliberately stay unknown.
struct ImageFieldConstruction {
  llvm::Value *value = nullptr;
  unsigned returns = 0;
  bool actualStorage = false;
};
inline ImageFieldConstruction imageFieldConstructionAtCall(
    llvm::CallBase &call, llvm::StoreInst &representative) {
  using namespace llvm;
  Function *callee=call.getCalledFunction();
  Function *caller=call.getFunction();
  if (!callee || callee!=representative.getFunction() || callee==caller ||
      callee->isDeclaration() || callee->isInterposable() || callee->isVarArg() ||
      call.getFunctionType()!=callee->getFunctionType() || call.hasOperandBundles() ||
      call.getCallingConv()!=callee->getCallingConv() ||
      !representative.getValueOperand()->getType()->isPointerTy())return {};
  const auto &layout=caller->getParent()->getDataLayout();
  if (layout.getPointerSize(0)!=8)return {};
  struct Address { Value *root=nullptr;std::optional<int64_t> offset; };
  auto address=[&](Value *source)->Address {
    if (!source->getType()->isPointerTy() || source->getType()->getPointerAddressSpace())return {};
    APInt sourceOffset(layout.getIndexTypeSizeInBits(source->getType()),0);
    Value *base=source->stripAndAccumulateConstantOffsets(layout,sourceOffset,true);
    bool exact=base==getUnderlyingObject(source);
    if (!exact)base=getUnderlyingObject(source);
    Value *actual=base;
    if (auto *formal=dyn_cast<Argument>(base)) {
      if (formal->getParent()!=callee)return {};
      actual=call.getArgOperand(formal->getArgNo());
    } else if (!isa<GlobalVariable>(base))return {};
    if (!actual->getType()->isPointerTy() || actual->getType()->getPointerAddressSpace())return {};
    APInt actualOffset(layout.getIndexTypeSizeInBits(actual->getType()),0);
    Value *root=actual->stripAndAccumulateConstantOffsets(layout,actualOffset,true);
    if (auto *allocation=dyn_cast<AllocaInst>(root)) {
      if (allocation->getFunction()!=caller || !allocation->isStaticAlloca())return {};
    } else if (auto *global=dyn_cast<GlobalVariable>(root)) {
      if (!global->hasInitializer() || global->isInterposable() ||
          (!global->hasLocalLinkage() && !global->isDSOLocal()))return {};
    } else return {}; // Includes unmodeled allocator and loaded-pointer roots.
    if (!actualOffset.isSignedIntN(64) || !sourceOffset.isSignedIntN(64))return {};
    bool overflow=false;
    APInt combined=actualOffset.sadd_ov(sourceOffset,overflow);
    if (overflow || !combined.isSignedIntN(64))return {};
    return {root,exact ? std::optional<int64_t>(combined.getSExtValue()) : std::nullopt};
  };
  Address field=address(representative.getPointerOperand());
  if (!field.root || !field.offset || *field.offset<0)return {};
  auto storageBytes=[&](Value *root)->std::optional<uint64_t> {
    if (auto *allocation=dyn_cast<AllocaInst>(root)) {
      auto size=allocation->getAllocationSize(layout);
      if (!size || size->isScalable())return std::nullopt;
      return size->getFixedValue();
    }
    auto size=layout.getTypeAllocSize(cast<GlobalVariable>(root)->getValueType());
    return size.isScalable() ? std::nullopt : std::optional<uint64_t>(size.getFixedValue());
  };
  auto objectBytes=storageBytes(field.root);
  if (!objectBytes || uint64_t(*field.offset)>*objectBytes ||
      8>*objectBytes-uint64_t(*field.offset))return {};
  DominatorTree dominance(*caller);
  TargetLibraryInfoImpl libraryImpl(Triple(caller->getParent()->getTargetTriple()));
  TargetLibraryInfo library(libraryImpl);
  AssumptionCache assumptions(*caller);
  BasicAAResult basic(layout,*caller,library,assumptions,&dominance);
  AAResults aliases(library);aliases.addAAResult(basic);
  auto overlaps=[&](Value *destination,std::optional<uint64_t> bytes)->bool {
    if (bytes && !*bytes)return false;
    Address write=address(destination);
    if (!write.root || !write.offset || !bytes || *write.offset<0)return true;
    auto extent=storageBytes(write.root);
    uint64_t start=*write.offset,end=*field.offset;
    if (!extent || start>*extent || *bytes>*extent-start)return true;
    // Query actual caller allocations, never source formal noalias, TBAA or
    // scoped-alias metadata. A distinct base cannot clear a write whose full
    // footprint is unknown or leaves that object's storage: non-inbounds
    // arithmetic can address some other object, including this field.
    if (aliases.isNoAlias(MemoryLocation(write.root,LocationSize::beforeOrAfterPointer()),
                          MemoryLocation(field.root,LocationSize::beforeOrAfterPointer())))return false;
    if (write.root!=field.root)return true;
    return start<=end ? *bytes>end-start : start-end<8;
  };
  auto actualValue=[&](Value *source)->Value * {
    if (auto *formal=dyn_cast<Argument>(source))
      source=formal->getParent()==callee ? call.getArgOperand(formal->getArgNo()) : nullptr;
    if (!source || isa<UndefValue>(source) || isa<PoisonValue>(source))return nullptr;
    if (auto *instruction=dyn_cast<Instruction>(source))
      return instruction->getFunction()==caller ? source : nullptr;
    if (auto *formal=dyn_cast<Argument>(source))return formal->getParent()==caller ? source : nullptr;
    return isa<Constant>(source) ? source : nullptr;
  };
  struct State {
    bool reachable=false;Value *value=nullptr;
    bool operator==(const State &other) const {return reachable==other.reachable && value==other.value;}
  };
  auto join=[](State left,State right) {
    if (!left.reachable)return right;if (!right.reachable)return left;
    return State{true,left.value==right.value ? left.value : nullptr};
  };
  DenseMap<BasicBlock *,State> outputs;bool changed;
  do {
    changed=false;
    for (BasicBlock &block:*callee) {
      State state;
      if (&block==&callee->getEntryBlock())state={true,nullptr};
      else for (BasicBlock *predecessor:predecessors(&block))state=join(state,outputs.lookup(predecessor));
      if (state.reachable)for (Instruction &instruction:block) {
        if (isa<DbgInfoIntrinsic>(instruction))continue;
        if (auto *store=dyn_cast<StoreInst>(&instruction)) {
          auto size=layout.getTypeStoreSize(store->getValueOperand()->getType());
          if (!overlaps(store->getPointerOperand(),size.isScalable() ? std::nullopt :
              std::optional<uint64_t>(size.getFixedValue())))continue;
          Address write=address(store->getPointerOperand());
          state.value=write.root==field.root && write.offset==field.offset &&
              store->getValueOperand()->getType()->isPointerTy() && !size.isScalable() &&
              size.getFixedValue()==8 ? actualValue(store->getValueOperand()) : nullptr;
        } else if (auto *memory=dyn_cast<MemIntrinsic>(&instruction)) {
          auto *length=dyn_cast<ConstantInt>(memory->getLength());
          std::optional<uint64_t> bytes=length && length->getValue().isIntN(64) ?
              std::optional<uint64_t>(length->getZExtValue()) : std::nullopt;
          if (overlaps(memory->getRawDest(),bytes))state.value=nullptr;
        } else if (auto *operation=dyn_cast<AtomicRMWInst>(&instruction)) {
          auto size=layout.getTypeStoreSize(operation->getValOperand()->getType());
          if (size.isScalable() || overlaps(operation->getPointerOperand(),size.getFixedValue()))state.value=nullptr;
        } else if (auto *operation=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
          auto size=layout.getTypeStoreSize(operation->getNewValOperand()->getType());
          if (size.isScalable() || overlaps(operation->getPointerOperand(),size.getFixedValue()))state.value=nullptr;
        } else if (auto *site=dyn_cast<CallBase>(&instruction)) {
          if (sourceCallMayWriteFieldMapped(*site,{field.root,*field.offset,std::nullopt},
              8,*caller,aliases,layout,[&](Value *pointer)->SourceFieldAddress {
                Address actual=address(pointer);
                return actual.root && actual.offset ?
                    SourceFieldAddress{actual.root,*actual.offset,std::nullopt} : SourceFieldAddress{};
              }))state.value=nullptr;
        } else if (instruction.mayWriteToMemory())state.value=nullptr;
      }
      if (!(outputs.lookup(&block)==state)) {outputs[&block]=state;changed=true;}
    }
  } while (changed); // Finite must-value lattice, no work/iteration limit.
  State result;unsigned returns=0;
  for (BasicBlock &block:*callee)if (isa<ReturnInst>(block.getTerminator())) {
    auto state=outputs.lookup(&block);if (state.reachable) {result=join(result,state);++returns;}
  }
  return {result.value,returns,true};
}
} // namespace ebpfos
