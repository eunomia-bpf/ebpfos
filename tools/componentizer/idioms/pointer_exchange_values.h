// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "numeric_pointer_reads.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// Full-width integral address observations remain bits across a pointer
// select or constant tag mask. Only unannotated incoming representations and
// literals qualify; no loaded/global address, ownership or pointee is inferred.
inline bool exchangeAddressBits(llvm::Value *value) {
  using namespace llvm;
  SmallPtrSet<Value *,32> active,proved;unsigned remaining=256;
  auto visit=[&](auto &&self,Value *value)->bool {
    if(proved.contains(value))return true;
    if(!remaining || !active.insert(value).second)return false;
    --remaining;
    struct Pop {SmallPtrSet<Value *,32> &active;Value *value;
      ~Pop(){active.erase(value);} } pop{active,value};
    bool valid=false;
    auto *type=value->getType();
    if(type->isPointerTy() && !type->getPointerAddressSpace()) {
      if(isa<ConstantPointerNull>(value))valid=true;
      else if(auto *argument=dyn_cast<Argument>(value)) {
        auto *source=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(*argument)));
        valid=source && source->getTag()==dwarf::DW_TAG_pointer_type &&
            source->getSizeInBits()==64 && !source->getDWARFAddressSpace() &&
            source->getAnnotations().empty() && !argument->hasByValAttr() &&
            !argument->hasInAllocaAttr() && !argument->hasPreallocatedAttr();
      } else if(auto *conversion=dyn_cast<IntToPtrInst>(value))valid=self(self,conversion->getOperand(0));
      else if(auto *constant=dyn_cast<ConstantExpr>(value))
        valid=constant->getOpcode()==Instruction::IntToPtr && self(self,constant->getOperand(0));
      else if(auto *choice=dyn_cast<SelectInst>(value))
        valid=self(self,choice->getTrueValue()) && self(self,choice->getFalseValue());
    } else if(type->isIntegerTy(64)) {
      if(isa<ConstantInt>(value))valid=true;
      else if(auto *conversion=dyn_cast<PtrToIntInst>(value))valid=self(self,conversion->getPointerOperand());
      else if(auto *choice=dyn_cast<SelectInst>(value))
        valid=self(self,choice->getTrueValue()) && self(self,choice->getFalseValue());
      else if(auto *operation=dyn_cast<BinaryOperator>(value)) {
        unsigned opcode=operation->getOpcode();
        valid=(opcode==Instruction::And || opcode==Instruction::Or || opcode==Instruction::Xor) &&
            (isa<ConstantInt>(operation->getOperand(0)) || isa<ConstantInt>(operation->getOperand(1))) &&
            self(self,operation->getOperand(0)) && self(self,operation->getOperand(1));
      }
    }
    if(valid)proved.insert(value);
    return valid;
  };
  return visit(visit,value);
}
// Close every integer use; the extra terminal is a proven full-slot XCHG.
// The stored word obtains no ownership or memory authority. The marker was
// proved against the original source layout before writer ABI tags are added;
// later argument packing must not mistake those tags for source ownership.
inline bool numericExchangeUses(llvm::Value &root,bool *observed = nullptr) {
  return numericAddressUses(root,[&](llvm::User &user,llvm::Value &value,llvm::Use &use) {
    auto *exchange=llvm::dyn_cast<llvm::AtomicRMWInst>(&user);
    bool valid=exchange && exchange->getOperation()==llvm::AtomicRMWInst::Xchg &&
        exchange->getType()->isIntegerTy(64) && &use==&exchange->getOperandUse(1) &&
        exchange->getValOperand()==&value &&
        exchange->getMetadata("ebpfos.pointer.representation.exchange");
    if(valid && observed)*observed=true;
    return valid;
  });
}
inline bool exchangeAddressArgument(llvm::Argument &argument) {
  bool observed=false;
  for(llvm::User *user:argument.users()) {
    if(llvm::isa<llvm::DbgVariableIntrinsic>(user))continue;
    auto *conversion=llvm::dyn_cast<llvm::PtrToIntInst>(user);
    if(!conversion || !conversion->getType()->isIntegerTy(64) ||
        !numericExchangeUses(*conversion,&observed))return false;
  }
  return observed;
}
// Pointer XCHG and integer XCHG access identical eight-byte representations
// on this integral-pointer target. Preserve the address, alignment, volatility,
// sync scope and ordering. The old word stays numeric; references and pointee
// authority are never acquired by the conversion. The stock checker still
// verifies every atomic access under the original complete writable extent.
inline unsigned lowerPointerExchangeValues(llvm::Module &module) {
  using namespace llvm;
  const auto &layout=module.getDataLayout();
  if(!Triple(module.getTargetTriple()).isBPF() || layout.getPointerSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return 0;
  SmallVector<AtomicRMWInst *,16> exchanges;
  for(Function &function:module)for(Instruction &instruction:instructions(function)) {
    auto *exchange=dyn_cast<AtomicRMWInst>(&instruction);
    if(exchange && exchange->getOperation()==AtomicRMWInst::Xchg &&
        exchange->getType()->isPointerTy() && !exchange->getType()->getPointerAddressSpace() &&
        pointerRepresentationStorage(exchange->getPointerOperand()) &&
        exchangeAddressBits(exchange->getValOperand()) && numericPointerRead(*exchange))
      exchanges.push_back(exchange);
  }
  for(auto *exchange:exchanges) {
    auto *original=exchange->getValOperand();IRBuilder<> builder(exchange);
    auto word=[&](auto &&self,Value *value)->Value * {
      if(value->getType()->isIntegerTy(64))return value;
      if(isa<ConstantPointerNull>(value))return builder.getInt64(0);
      if(auto *conversion=dyn_cast<IntToPtrInst>(value))return conversion->getOperand(0);
      if(auto *constant=dyn_cast<ConstantExpr>(value);constant && constant->getOpcode()==Instruction::IntToPtr)
        return constant->getOperand(0);
      if(auto *choice=dyn_cast<SelectInst>(value))return builder.CreateSelect(choice->getCondition(),
          self(self,choice->getTrueValue()),self(self,choice->getFalseValue()));
      return builder.CreatePtrToInt(value,builder.getInt64Ty());
    };
    auto *next=builder.CreateAtomicRMW(AtomicRMWInst::Xchg,exchange->getPointerOperand(),
        word(word,original),exchange->getAlign(),exchange->getOrdering(),exchange->getSyncScopeID());
    next->setVolatile(exchange->isVolatile());next->copyMetadata(*exchange);
    next->setMetadata("ebpfos.btf.pointee",nullptr);
    next->setMetadata("ebpfos.pointer.representation.exchange",MDNode::get(module.getContext(),{}));
    if(!exchange->use_empty())exchange->replaceAllUsesWith(builder.CreateIntToPtr(next,exchange->getType()));
    exchange->eraseFromParent();
    if(auto *instruction=dyn_cast<Instruction>(original))RecursivelyDeleteTriviallyDeadInstructions(instruction);
  }
  return exchanges.size();
}
} // namespace ebpfos
