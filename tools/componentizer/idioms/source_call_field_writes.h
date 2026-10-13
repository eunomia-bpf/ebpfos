// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/ScopeExit.h"
#include "llvm/Analysis/AliasAnalysis.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include <limits>
#include <functional>
#include <optional>

namespace ebpfos {
// Does a direct source call possibly write this exact caller field? This
// supplies only a sequential effect, never allocation, lifetime, publication,
// concurrent stability or a permission to reload a stored pointer.
inline bool sourceCallMayWriteField(llvm::CallBase &site,
    const llvm::MemoryLocation &field,llvm::AAResults &aliases,
    const llvm::DataLayout &layout) {
  using namespace llvm;
  struct Address {
    Value *root=nullptr;int64_t offset=0;
    std::optional<uint64_t> privateBytes;
  };
  auto offset=[&](Value *pointer)->Address {
    if (!pointer || !pointer->getType()->isPointerTy() ||
        pointer->getType()->getPointerAddressSpace() ||
        layout.getIndexTypeSizeInBits(pointer->getType())!=64)return {};
    APInt delta(layout.getIndexTypeSizeInBits(pointer->getType()),0);
    Value *root=pointer->stripAndAccumulateConstantOffsets(layout,delta,true);
    if (root!=getUnderlyingObject(pointer) || !delta.isSignedIntN(64))return {};
    return {root,delta.getSExtValue(),std::nullopt};
  };
  Address target=offset(const_cast<Value *>(field.Ptr));
  if (!target.root || !field.Size.hasValue() || !field.Size.isPrecise() ||
      layout.getPointerSize(0)!=8)return true;
  if (__int128(target.offset)+field.Size.getValue()>
      std::numeric_limits<int64_t>::max())return true;
  using Arguments=SmallVector<Address,8>;
  SmallPtrSet<Function *,8> active;
  auto translate=[&](Value *pointer,const Arguments &arguments)->Address {
    Address address=offset(pointer);
    if (!address.root)return {};
    if (auto *argument=dyn_cast<Argument>(address.root)) {
      if (argument->getArgNo()>=arguments.size())return {};
      Address actual=arguments[argument->getArgNo()];
      if (!actual.root)return {};
      __int128 combined=__int128(actual.offset)+address.offset;
      if (combined<std::numeric_limits<int64_t>::min() ||
          combined>std::numeric_limits<int64_t>::max())return {};
      actual.offset=int64_t(combined);return actual;
    }
    if (auto *allocation=dyn_cast<AllocaInst>(address.root)) {
      auto bytes=allocation->isStaticAlloca() ? allocation->getAllocationSize(layout) : std::nullopt;
      if (!bytes || bytes->isScalable())return {};
      address.privateBytes=bytes->getFixedValue();return address;
    }
    return isa<GlobalVariable>(address.root) ? address : Address{};
  };
  auto overlaps=[&](Address write,uint64_t bytes)->bool {
    if (!bytes)return false;
    if (!write.root || bytes>uint64_t(std::numeric_limits<int64_t>::max()))return true;
    __int128 end=__int128(write.offset)+bytes;
    if (end>std::numeric_limits<int64_t>::max())return true;
    if (write.privateBytes) {
      // Every accepted local write stays inside the current call's static
      // stack object. Loaded, escaped or dynamically indexed addresses do
      // not obtain this proof merely from an underlying alloca.
      return write.offset<0 || uint64_t(write.offset)>*write.privateBytes ||
          bytes>*write.privateBytes-uint64_t(write.offset);
    }
    if (write.root==target.root) {
      __int128 targetEnd=__int128(target.offset)+field.Size.getValue();
      return __int128(write.offset)<targetEnd && __int128(target.offset)<end;
    }
    // Exclude only bounded current-caller stack storage. Comparing
    // two arbitrary bases would silently assume that an out-of-bounds write
    // stays in its base object, or import opaque allocation/noalias facts.
    std::optional<uint64_t> extent;
    if (auto *allocation=dyn_cast<AllocaInst>(write.root)) {
      if (allocation->getFunction()!=site.getFunction() || !allocation->isStaticAlloca())return true;
      auto size=allocation->getAllocationSize(layout);
      if (size && !size->isScalable())extent=size->getFixedValue();
    }
    if (!extent || write.offset<0 || uint64_t(write.offset)>*extent ||
        bytes>*extent-uint64_t(write.offset))return true;
    if (isa<CallBase>(target.root))return true; // No allocation assumptions.
    return !aliases.isNoAlias(MemoryLocation(write.root,LocationSize::beforeOrAfterPointer()),
        MemoryLocation(target.root,LocationSize::beforeOrAfterPointer()));
  };
  std::function<bool(CallBase &,const Arguments &,bool)> inspect;
  inspect=[&](CallBase &call,const Arguments &parent,bool outer)->bool {
    Function *callee=call.getCalledFunction();
    if (!callee || call.isInlineAsm() || call.hasOperandBundles() ||
        callee->isInterposable() || callee->isVarArg() ||
        call.getFunctionType()!=callee->getFunctionType() ||
        call.getCallingConv()!=callee->getCallingConv())return true;
    if (callee->getIntrinsicID()==Intrinsic::lifetime_start ||
        callee->getIntrinsicID()==Intrinsic::lifetime_end) {
      auto *length=dyn_cast<ConstantInt>(call.getArgOperand(0));
      Address object=outer ? offset(call.getArgOperand(1)) : translate(call.getArgOperand(1),parent);
      // Starting/ending the queried storage's lifetime invalidates its
      // field value. A disjoint, fully bounded source local supplies no
      // such effect on the caller field.
      return !length || !length->getValue().isIntN(64) ||
          overlaps(object,length->getZExtValue());
    }
    if (callee->isDeclaration())return !call.onlyReadsMemory();
    if (!active.insert(callee).second)return true; // No recursive effect assumption.
    auto finish=make_scope_exit([&]{active.erase(callee);});
    Arguments arguments;
    for (Value *actual:call.args())arguments.push_back(outer ? offset(actual) : translate(actual,parent));
    for (Instruction &instruction:instructions(*callee)) {
      if (isa<DbgInfoIntrinsic>(instruction))continue;
      if (auto *nested=dyn_cast<CallBase>(&instruction)) {
        if (auto *memory=dyn_cast<MemIntrinsic>(nested)) {
          auto *length=dyn_cast<ConstantInt>(memory->getLength());
          if (!length || !length->getValue().isIntN(64) || memory->isVolatile() ||
              overlaps(translate(memory->getRawDest(),arguments),length->getZExtValue()))return true;
        } else if (inspect(*nested,arguments,false))return true;
      } else if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        auto size=layout.getTypeStoreSize(store->getValueOperand()->getType());
        if (store->isVolatile() || store->isAtomic() || size.isScalable() ||
            overlaps(translate(store->getPointerOperand(),arguments),size.getFixedValue()))return true;
      } else if (auto *load=dyn_cast<LoadInst>(&instruction)) {
        if (load->isVolatile() || load->isAtomic())return true;
      } else if (instruction.mayWriteToMemory())return true;
    }
    return false;
  };
  return inspect(site,{},true);
}
} // namespace ebpfos
