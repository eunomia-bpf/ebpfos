// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "numeric_pointer_reads.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
using namespace llvm;
// Follow the complete read-only address graph, including loaded pointers.
// Writes, atomics and unknown calls exclude the graph. Returned loaded addresses
// use the existing scalar result ABI and retain their logical source contract.
// Explicit numeric conversions are leaves only when their entire use graph
// stays numeric. Full-width add/subtract, joins and casts may carry an address
// to further checked reads. Integer results do not supply pointer authority.
// Follow an encoded integer field only when its integer users reconstruct an
// address. Ordinary counter/value loads remain leaves of the memory-use graph.
inline bool integerAddressUse(Value &root) {
  SmallVector<Value *,16> pending{&root};SmallPtrSet<Value *,32> seen;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(isa<IntToPtrInst>(user))return true;
      auto *instruction=dyn_cast<Instruction>(user);
      if(instruction && ebpfos::numericAddressOperation(*instruction))pending.push_back(instruction);
    }
  }
  return false;
}
inline bool readAddressWordStep(Instruction &instruction,Value &address) {
  if(!instruction.getType()->isIntegerTy(64))return false;
  if(isa<PHINode>(instruction) || isa<SelectInst>(instruction))return true;
  auto *binary=dyn_cast<BinaryOperator>(&instruction);
  if(!binary)return false;
  if(binary->getOpcode()==Instruction::Add ||
      (binary->getOpcode()==Instruction::Sub && binary->getOperand(0)==&address))return true;
  // Encoded address fields also clear high bits and restore disjoint fields,
  // or XOR their representation with a source key. Keep every operand and
  // operation: these integer bits supply no allocation, alignment, lifetime
  // or pointer authority. Each reconstructed-address read is checked separately.
  return binary->getOpcode()==Instruction::And ||
      binary->getOpcode()==Instruction::Or || binary->getOpcode()==Instruction::Xor;
}
inline bool chainReads(Value &root,Function &owner,SmallVectorImpl<LoadInst *> &reads,
                       bool scalarView=false) {
  SmallVector<Value *,16> pending{&root};SmallPtrSet<Value *,32> seen;
  bool pointerLoad=isa<LoadInst>(root),wordAddress=false,returnedPointer=false;
  while (!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for (Use &use:value->uses()) {
      auto *user=use.getUser();
      if (isa<DbgVariableIntrinsic>(user) || isa<ICmpInst>(user))continue;
      if (auto *ret=dyn_cast<ReturnInst>(user);ret && value->getType()->isPointerTy() &&
          ret->getReturnValue()==value && addressRepresentationResult(*ret->getFunction())) {
        returnedPointer=true;continue;
      }
      if(auto *store=dyn_cast<StoreInst>(user);store &&
          store->getValueOperand()==value && ebpfos::pointerRepresentationStore(*store) &&
          ebpfos::loadedPointerRepresentation(*value))continue;
      if (value->getType()->isIntegerTy(64)) {
        // Integral 64-bit round trips retain the original address bits. Do
        // not reconstruct a capability: every downstream load is separately
        // checked through the ordinary untrusted-memory reader. Restrict the
        // address path to full-width offsets/joins and source low-tag masks;
        // truncations, writes and escapes keep their existing obligations.
        if (auto *pointer=dyn_cast<IntToPtrInst>(user)) {
          if (pointer->getAddressSpace()!=0)return false;
          pending.push_back(pointer);continue;
        }
        auto *instruction=dyn_cast<Instruction>(user);
        if (instruction && readAddressWordStep(*instruction,*value)) {
          pending.push_back(instruction);continue;
        }
        if (auto *ret=dyn_cast<ReturnInst>(user)) {
          if (ret->getReturnValue()==value && ret->getFunction()->getReturnType()->isIntegerTy())continue;
        }
        if (instruction && ebpfos::numericAddressOperation(*instruction) &&
            ebpfos::numericAddressUses(*instruction))continue;
        return false;
      }
      if (auto *integer=dyn_cast<PtrToIntInst>(user)) {
        if (integer->getPointerOperand()!=value)return false;
        if (!ebpfos::numericAddressUses(*integer)) {
          if (!integer->getType()->isIntegerTy(64))return false;
          wordAddress=true;pending.push_back(integer);
        }
        continue;
      }
      if (auto *load=dyn_cast<LoadInst>(user)) {
        if (load->getPointerOperand()!=value || load->isAtomic())return false;
        auto *type=load->getType();
        if (type->isPointerTy()) {
          if (type->getPointerAddressSpace()!=0)return false;
          pointerLoad=true;pending.push_back(load);
        } else if (!type->isIntegerTy(8) && !type->isIntegerTy(16) &&
                   !type->isIntegerTy(32) && !type->isIntegerTy(64))return false;
        else if(type->isIntegerTy(64) && integerAddressUse(*load)) {
          wordAddress=true;pending.push_back(load);
        }
        if (load->getFunction()==&owner)reads.push_back(load);
        continue;
      }
      if (auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if (gep->getPointerOperand()!=value)return false;
        pending.push_back(gep);continue;
      }
      if (auto *cast=dyn_cast<BitCastInst>(user)) {
        if (!cast->getType()->isPointerTy())return false;
        pending.push_back(cast);continue;
      }
      if (isa<PHINode>(user) || isa<SelectInst>(user)) {
        pending.push_back(cast<Instruction>(user));continue;
      }
      auto *call=dyn_cast<CallBase>(user);
      if (!call || !call->isArgOperand(&use) || call->hasOperandBundles())return false;
      auto *callee=call->getCalledFunction();unsigned index=call->getArgOperandNo(&use);
      if (!callee || callee->isDeclaration() || callee->isInterposable() || index>=callee->arg_size())return false;
      pending.push_back(callee->getArg(index));
    }
  }
  return (pointerLoad || scalarView || wordAddress) &&
      (!reads.empty() || (returnedPointer && isa<LoadInst>(root)));
}

// A loaded pointer may feed only the closed read graph above. The lowering
// must outline the original slot load and every selected downstream read;
// this predicate alone supplies no pointee authority.
inline bool checkedPointerRead(LoadInst &load) {
  SmallVector<LoadInst *,8> reads;
  return !load.isAtomic() && load.getType()->isPointerTy() &&
      !load.getType()->getPointerAddressSpace() &&
      chainReads(load,*load.getFunction(),reads);
}
} // namespace ebpfos
