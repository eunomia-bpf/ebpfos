// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include <set>
namespace ebpfos {
inline constexpr char nativeConstantFormals[]="ebpfos.native.constant-formals";
// Full source signatures can feed the existing sixteen-argument scalar packet
// boundary. This is evidence capture, before choosing its five-register ABI.
inline constexpr unsigned nativeConstantFormalLimit=16;
inline bool nativeFormalType(llvm::DIType *type,llvm::Type *value) {
  using namespace llvm;std::set<DIType *> seen;
  while(auto *d=dyn_cast_or_null<DIDerivedType>(type)) {
    if(!seen.insert(type).second)return false;
    unsigned tag=d->getTag();
    if(tag==dwarf::DW_TAG_pointer_type)return value->isPointerTy() && !value->getPointerAddressSpace();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type && tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return false;
    type=d->getBaseType();
  }
  if(auto *e=dyn_cast_or_null<DICompositeType>(type);e && e->getTag()==dwarf::DW_TAG_enumeration_type)type=e->getBaseType();
  auto *b=dyn_cast_or_null<DIBasicType>(type);
  return b && value->isIntegerTy() && value->getIntegerBitWidth()<=64 &&
      (b->getEncoding()==dwarf::DW_ATE_signed || b->getEncoding()==dwarf::DW_ATE_unsigned ||
       b->getEncoding()==dwarf::DW_ATE_signed_char || b->getEncoding()==dwarf::DW_ATE_unsigned_char || b->getEncoding()==dwarf::DW_ATE_boolean) &&
      (b->getSizeInBits()==value->getIntegerBitWidth() || (value->isIntegerTy(1) && b->getEncoding()==dwarf::DW_ATE_boolean && b->getSizeInBits()==8));
}
inline bool nativeFormalConstant(llvm::Constant *value) {
  using namespace llvm;
  if(isa<ConstantInt>(value) || isa<ConstantPointerNull>(value))return true;
  while(auto *e=dyn_cast<ConstantExpr>(value)) {
    if(e->getOpcode()==Instruction::GetElementPtr) {
      for(unsigned i=1;i<e->getNumOperands();++i)if(!isa<ConstantInt>(e->getOperand(i)))return false;
    } else if(e->getOpcode()!=Instruction::BitCast)return false;
    value=dyn_cast<Constant>(e->getOperand(0));if(!value)return false;
  }
  auto *g=dyn_cast<GlobalVariable>(value);
  return g && g->hasInitializer() && !g->isInterposable() && !g->isThreadLocal() && !g->getAddressSpace();
}
// Capture before physical parameter normalization erases source formal indices.
// Every physical register and every missing source slot needs a whole entry
// description. Optimized-out poison/undef and arbitrary debug expressions fail.
inline llvm::MDNode *sourceNativeConstantFormals(llvm::Function &function) {
  using namespace llvm;
  if(auto *saved=function.getMetadata(nativeConstantFormals))return saved;
  if(function.isDeclaration() || function.isVarArg() || function.getAddressSpace() ||
      function.hasFnAttribute(Attribute::Naked) || function.hasFnAttribute("ebpfos.asm.register-abi") ||
      (function.getCallingConv()!=CallingConv::C && function.getCallingConv()!=CallingConv::Fast) ||
      function.getMetadata("ebpfos.source.value-abi"))return nullptr;
  auto *scope=function.getSubprogram();auto *prototype=scope?scope->getType():nullptr;
  if(!prototype || (prototype->getCC() && prototype->getCC()!=dwarf::DW_CC_normal &&
      prototype->getCC()!=dwarf::DW_CC_nocall))return nullptr;
  if(prototype->getCC()==dwarf::DW_CC_nocall) {
    auto *unit=scope->getUnit();if(!unit)return nullptr;
    switch(unit->getSourceLanguage()) {
    case dwarf::DW_LANG_C:case dwarf::DW_LANG_C89:case dwarf::DW_LANG_C99:case dwarf::DW_LANG_C11:break;
    default:return nullptr;
    }
  }
  auto signature=prototype->getTypeArray();
  if(signature.size()<=function.arg_size()+1 || signature.size()>nativeConstantFormalLimit+1)return nullptr;
  SmallVector<Value *,5> values(signature.size()-1,nullptr);SmallVector<bool,5> invalid(signature.size()-1,false);
  bool entry=true;
  for(Instruction &instruction:instructions(function)) {
    if(instruction.getParent()!=&function.getEntryBlock())break;
    auto *d=dyn_cast<DbgValueInst>(&instruction);
    if(d && !isa<DbgAssignIntrinsic>(d)) {
      auto *v=d->getVariable();if(v->getScope()!=scope || !v->getArg() || v->getArg()>=signature.size())continue;
      unsigned index=v->getArg()-1;
      if(!entry || d->getNumVariableLocationOps()!=1)continue;
      Value *value=d->getValue();
      // An empty metadata location is a valid debug kill, not a value or
      // evidence for a missing source formal. Keep that slot unresolved.
      if(!value){invalid[index]=true;continue;}
      auto *type=dyn_cast_or_null<DIType>(signature[index+1]);
      const uint64_t boolean[]={dwarf::DW_OP_LLVM_convert,1,dwarf::DW_ATE_unsigned,dwarf::DW_OP_LLVM_convert,8,dwarf::DW_ATE_unsigned,dwarf::DW_OP_stack_value};
      auto expr=d->getExpression()->getElements();
      bool expression=expr.empty() || (value->getType()->isIntegerTy(1) && expr==ArrayRef<uint64_t>(boolean));
      bool eligible=expression && nativeFormalType(type,value->getType());
      if(auto *a=dyn_cast<Argument>(value))eligible &= a->getParent()==&function;
      else if(auto *c=dyn_cast<Constant>(value)) {
        // Retain a fixed code identity for the encoded callback boundary too.
        // The ordinary constant-formal importer still refuses Function values;
        // only the callback importer may consume them, after prototype checks.
        auto *fixed=dyn_cast<Function>(c);
        eligible &= nativeFormalConstant(c) || (fixed && v->getAnnotations().empty() && !fixed->isInterposable() &&
            fixed->isDSOLocal() && !fixed->getAddressSpace());
      }
      else eligible=false;
      if(!eligible || (values[index] && values[index]!=value))invalid[index]=true;
      else values[index]=value;
    } else if(!isa<DbgInfoIntrinsic>(instruction) && !isa<AllocaInst>(instruction))entry=false;
  }
  SmallVector<Metadata *,5> bindings;SmallVector<bool,5> seen(function.arg_size(),false);bool constant=false;
  auto number=[&](unsigned v){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(function.getContext()),v));};
  for(unsigned i=0;i<values.size();++i) {
    if(invalid[i] || !values[i])return nullptr;
    if(auto *a=dyn_cast<Argument>(values[i])) {
      if(seen[a->getArgNo()])return nullptr;seen[a->getArgNo()]=true;
      bindings.push_back(MDNode::get(function.getContext(),{number(0),number(a->getArgNo())}));
    } else {constant=true;bindings.push_back(MDNode::get(function.getContext(),{number(1),ValueAsMetadata::get(values[i])}));}
  }
  if(!constant || llvm::any_of(seen,[](bool value){return !value;}))return nullptr;
  return MDNode::get(function.getContext(),{prototype,MDNode::get(function.getContext(),bindings)});
}
inline void retainNativeConstantFormals(llvm::Function &function) {
  if(auto *facts=sourceNativeConstantFormals(function))function.setMetadata(nativeConstantFormals,facts);
}
} // namespace ebpfos
