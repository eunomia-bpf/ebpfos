// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "numeric_address_uses.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
// An integer result can carry explicit address bits. Keep its actual users
// separate from ordinary integer data produced by loads and arithmetic.
inline bool integerAddressUse(llvm::Value &root) {
  using namespace llvm;
  SmallVector<Value *,16> pending{&root};SmallPtrSet<Value *,32> seen;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(isa<IntToPtrInst>(user))return true;
      auto *instruction=dyn_cast<Instruction>(user);
      if(instruction && numericAddressOperation(*instruction))pending.push_back(instruction);
    }
  }
  return false;
}

inline constexpr llvm::StringLiteral ScalarDataResultAttribute="ebpfos.scalar.data-result";

// This describes data flow, not a memory capability. A source integer result
// formed without pointer-to-integer conversions can be consumed like an
// ordinary integer load. Address representations and unidentified callees
// retain their existing closed-use requirements.
inline bool scalarDataResult(llvm::Function &root) {
  using namespace llvm;
  auto sourceInteger=[](Function &function,int argument) {
    auto *scope=function.getSubprogram();
    auto *signature=scope ? scope->getType() : nullptr;
    if(auto *original=function.getMetadata("ebpfos.source.value-abi"))
      if(original->getNumOperands()==1)
        signature=dyn_cast_or_null<DISubroutineType>(original->getOperand(0));
    unsigned index=argument+1;
    if(!signature || index>=signature->getTypeArray().size())return false;
    DIType *type=dyn_cast_or_null<DIType>(signature->getTypeArray()[index]);
    SmallPtrSet<DIType *,8> seen;
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!seen.insert(type).second || !derived->getAnnotations().empty())return false;
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    if(auto *basic=dyn_cast_or_null<DIBasicType>(type))
      return basic->getSizeInBits()<=64 &&
          (basic->getEncoding()==dwarf::DW_ATE_signed ||
           basic->getEncoding()==dwarf::DW_ATE_unsigned ||
           basic->getEncoding()==dwarf::DW_ATE_signed_char ||
           basic->getEncoding()==dwarf::DW_ATE_unsigned_char ||
           basic->getEncoding()==dwarf::DW_ATE_boolean);
    auto *enumeration=dyn_cast_or_null<DICompositeType>(type);
    return enumeration && enumeration->getTag()==dwarf::DW_TAG_enumeration_type &&
        !enumeration->isForwardDecl() && enumeration->getSizeInBits()<=64;
  };
  SmallVector<Function *,16> functions{&root};SmallPtrSet<Function *,32> seenFunctions;
  while(!functions.empty()) {
    Function *function=functions.pop_back_val();
    if(!seenFunctions.insert(function).second)continue;
    if(function->isInterposable() || !function->getReturnType()->isIntegerTy() ||
        function->getReturnType()->getIntegerBitWidth()>64 || !sourceInteger(*function,-1))return false;
    if(function->isDeclaration()) {
      auto profile=function->getFnAttribute(ScalarDataResultAttribute);
      if(!profile.isStringAttribute() || profile.getValueAsString()!="data")return false;
      continue;
    }
    SmallVector<Value *,32> pending;SmallPtrSet<Value *,32> seen;
    for(BasicBlock &block:*function)if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
      if(ret->getReturnValue())pending.push_back(ret->getReturnValue());
    if(pending.empty())return false;
    while(!pending.empty()) {
      Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
      if(isa<ConstantInt>(value))continue;
      if(auto *argument=dyn_cast<Argument>(value)) {
        if(!argument->getType()->isIntegerTy() ||
            argument->getType()->getIntegerBitWidth()>64 ||
            argument->getParent()->getAttributes().hasParamAttr(argument->getArgNo(),"ebpfos.address.word") ||
            !sourceInteger(*argument->getParent(),argument->getArgNo()))return false;
        continue;
      }
      if(auto *load=dyn_cast<LoadInst>(value)) {
        if(!load->getType()->isIntegerTy() || load->getType()->getIntegerBitWidth()>64 ||
            load->isAtomic())return false;
        continue;
      }
      if(isa<ICmpInst>(value))continue;
      if(auto *call=dyn_cast<CallInst>(value)) {
        auto *callee=call->getCalledFunction();
        if(!callee || call->hasOperandBundles() || call->isMustTailCall() ||
            call->getFunctionType()!=callee->getFunctionType())return false;
        if(callee->isIntrinsic()) {
          switch(callee->getIntrinsicID()) {
          case Intrinsic::bswap:case Intrinsic::bitreverse:case Intrinsic::ctpop:
          case Intrinsic::ctlz:case Intrinsic::cttz:case Intrinsic::fshl:case Intrinsic::fshr:
          case Intrinsic::smin:case Intrinsic::smax:case Intrinsic::umin:case Intrinsic::umax:
          case Intrinsic::abs:case Intrinsic::expect:break;
          default:return false;
          }
        } else functions.push_back(callee);
        for(Value *argument:call->args())if(argument->getType()->isIntegerTy())pending.push_back(argument);
        continue;
      }
      auto *instruction=dyn_cast<Instruction>(value);
      if(!instruction || !numericAddressOperation(*instruction) || isa<PtrToIntInst>(instruction))return false;
      for(Value *operand:instruction->operands())if(operand->getType()->isIntegerTy())pending.push_back(operand);
    }
  }
  return true;
}

inline unsigned retainScalarDataResults(llvm::Module &module) {
  using namespace llvm;
  unsigned count=0;
  // Prove every candidate before installing descriptors, so module order
  // cannot turn an unproved declaration into a result contract.
  SmallVector<Function *,32> selected,removed;
  for(Function &function:module) {
    if(function.isDeclaration())continue;
    bool reader=llvm::any_of(function.args(),[&](Argument &argument) {
      auto profile=function.getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.address.value");
      return profile.isStringAttribute() && profile.getValueAsString()=="read-result";
    });
    bool proved=reader && scalarDataResult(function);
    auto existing=function.getFnAttribute(ScalarDataResultAttribute);
    if(proved && (!existing.isStringAttribute() || existing.getValueAsString()!="data"))
      selected.push_back(&function);
    if(!proved && existing.isValid())removed.push_back(&function);
  }
  for(Function *function:removed) {function->removeFnAttr(ScalarDataResultAttribute);++count;}
  for(Function *function:selected) {
    function->addFnAttr(ScalarDataResultAttribute,"data");++count;
  }
  return count;
}
}
