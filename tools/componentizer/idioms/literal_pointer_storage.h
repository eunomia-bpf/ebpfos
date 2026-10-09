// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Constants.h"

namespace ebpfos {
// NULL, poison-list sentinels and lock-state marker bits are representations,
// not pointer capabilities. A select/PHI may choose between literal bits, but
// no argument, load, global address, undef or poison may supply those bits.
// The predicate grants no dereference, reference or ownership transfer. Its
// caller must still prove complete mutable, unannotated storage coverage.
inline bool literalPointerStorage(llvm::Value &root) {
  using namespace llvm;
  SmallPtrSet<Value *,32> active, proved;
  unsigned remaining=256;
  auto visit=[&](auto &&self,Value *value)->bool {
    auto *type=value->getType();
    if((!type->isPointerTy() && !type->isIntegerTy()) ||
        (type->isPointerTy() && type->getPointerAddressSpace()) ||
        (type->isIntegerTy() && type->getIntegerBitWidth()>64))return false;
    if(isa<ConstantInt>(value) || isa<ConstantPointerNull>(value))return true;
    if(proved.contains(value))return true;
    if(!remaining || !active.insert(value).second)return false;
    --remaining;
    struct Pop {SmallPtrSet<Value *,32> &active;Value *value;
      ~Pop(){active.erase(value);} } pop{active,value};
    bool valid=false;
    if(auto *constant=dyn_cast<ConstantExpr>(value)) {
      valid=constant->getOpcode()==Instruction::IntToPtr &&
          isa<ConstantInt>(constant->getOperand(0)) &&
          self(self,constant->getOperand(0));
    } else if(auto *cast=dyn_cast<IntToPtrInst>(value)) {
      valid=self(self,cast->getOperand(0));
    } else if(auto *select=dyn_cast<SelectInst>(value)) {
      valid=self(self,select->getTrueValue()) && self(self,select->getFalseValue());
    } else if(auto *phi=dyn_cast<PHINode>(value)) {
      valid=phi->getNumIncomingValues()!=0;
      for(Value *incoming:phi->incoming_values())valid&=self(self,incoming);
    }
    if(valid)proved.insert(value);
    return valid;
  };
  return visit(visit,&root);
}
} // namespace ebpfos
