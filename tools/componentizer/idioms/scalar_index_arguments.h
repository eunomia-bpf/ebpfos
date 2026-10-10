// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "numeric_address_uses.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
// Narrow bounded indices must be normalized once. The existing caller-owned
// scalar tail supplies source-width loads, so comparison and address uses
// share the same value instead of separately masked incoming registers.
inline bool scalarIndexArgument(llvm::Argument &argument) {
  using namespace llvm;
  auto *type=dyn_cast<IntegerType>(argument.getType());
  if(!type || (type->getBitWidth()!=8 && type->getBitWidth()!=16 &&
               type->getBitWidth()!=32))return false;
  bool bounded=false;
  SmallVector<Value *,8> pending;
  for(User *user:argument.users()) {
    if(auto *comparison=dyn_cast<ICmpInst>(user);comparison && comparison->isUnsigned() &&
        (isa<ConstantInt>(comparison->getOperand(0)) ||
         isa<ConstantInt>(comparison->getOperand(1))))bounded=true;
    if(auto *extension=dyn_cast<ZExtInst>(user))pending.push_back(extension);
  }
  if(!bounded)return false;
  SmallPtrSet<Value *,16> seen;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(Use &use:value->uses()) {
      auto *user=use.getUser();
      if(auto *gep=dyn_cast<GetElementPtrInst>(user);gep &&
          &use!=&gep->getOperandUse(0))return true;
      if(auto *instruction=dyn_cast<Instruction>(user);instruction &&
          numericAddressOperation(*instruction))pending.push_back(instruction);
    }
  }
  return false;
}
// Preparation retains only the ABI slot choice through extraction. It supplies
// integer bits, with no bounds or memory authority promised by an annotation.
// Every caller still initializes the original value through the normal packer.
inline unsigned markScalarIndexArguments(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;
  for(Function &function:module) {
    if(function.isDeclaration() || function.isIntrinsic() || function.isVarArg() ||
        function.hasFnAttribute("ebpfos.scalar-tail"))continue;
    SmallVector<CallInst *,8> callers;
    bool unsupported=false;
    for(User *user:function.users()) {
      auto *call=dyn_cast<CallInst>(user);
      if(!call || call->getCalledFunction()!=&function || call->isMustTailCall() ||
          call->hasOperandBundles() || call->getFunctionType()!=function.getFunctionType()) {
        unsupported=true;break;
      }
      callers.push_back(call);
    }
    if(unsupported)continue;
    for(Argument &argument:function.args()) {
      bool retained=function.getAttributes().hasParamAttr(argument.getArgNo(),"ebpfos.scalar.index-tail");
      if(!retained && !scalarIndexArgument(argument))continue;
      if(!retained) {
        argument.addAttr(Attribute::get(module.getContext(),"ebpfos.scalar.index-tail"));++changed;
      }
      for(CallInst *call:callers)
        call->addParamAttr(argument.getArgNo(),Attribute::get(module.getContext(),"ebpfos.scalar.index-tail"));
    }
  }
  return changed;
}
}
