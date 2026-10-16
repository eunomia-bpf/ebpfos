// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../native_constant_formals.h"
#include "compiler_imports.h"
namespace ebpfos::native_set {
// IPO may fix a callback and remove its physical parameter (and an ignored
// scalar result). Keep that exact identity; never reconstruct a code pointer.
struct ErasedCallbackFormals {
  llvm::DISubroutineType *signature;
  llvm::Function *fixed;
  unsigned index;
  llvm::SmallVector<unsigned,8> arguments; // logical order -> physical register
  llvm::SmallVector<llvm::Metadata *,9> descriptions;
};
inline bool callbackOrdinary(llvm::AttributeList attrs,bool retainStrings=false) {
  using namespace llvm;
  if(attrs.hasFnAttr(Attribute::AllocSize))return false;
  for(unsigned i:attrs.indexes())if(i!=AttributeList::FunctionIndex)
    for(Attribute a:attrs.getAttributes(i)) {
      // Preparation adds these source analysis facts to extracted callback
      // declarations. They do not change its native machine ABI. The encoded
      // native target still supplies the complete checked callback prototype.
      bool analysis=a.isStringAttribute() && (a.getKindAsString()=="ebpfos.record.writer.extent" ||
          a.getKindAsString()=="ebpfos.read.graph" || a.getKindAsString()=="ebpfos.inferred.nonnull" ||
          a.getKindAsString()=="ebpfos.closed.image.nonnull");
      if(a.isTypeAttribute() || (a.isStringAttribute() && !retainStrings && !analysis) || a.hasAttribute(Attribute::InReg) ||
          a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) ||
          a.hasAttribute(Attribute::SwiftError))return false;
    }
  return true;
}
inline std::optional<ErasedCallbackFormals> erasedCallbackFormals(llvm::Function &source) {
  using namespace llvm;
  if(source.isVarArg() || source.arg_size()>5 || source.getAddressSpace() ||
      source.hasFnAttribute(Attribute::Naked) || source.hasFnAttribute("ebpfos.asm.register-abi") ||
      (source.getSubprogram() && !source.getSubprogram()->getAnnotations().empty()) ||
      !callbackOrdinary(source.getAttributes(),true) ||
      (source.getCallingConv()!=CallingConv::C && source.getCallingConv()!=CallingConv::Fast))return {};
  auto *facts=ebpfos::sourceNativeConstantFormals(source);
  auto *sig=facts && facts->getNumOperands()==2?dyn_cast_or_null<DISubroutineType>(facts->getOperand(0)):nullptr;
  auto *rows=facts && facts->getNumOperands()==2?dyn_cast_or_null<MDNode>(facts->getOperand(1)):nullptr;
  if(!sig || !rows || rows->getNumOperands()!=source.arg_size()+1 ||
      sig->getTypeArray().size()!=rows->getNumOperands()+1)return {};
  ErasedCallbackFormals result{sig,nullptr,0,{},{}};
  SmallVector<bool,8> seen(source.arg_size(),false);
  for(unsigned i=0;i<rows->getNumOperands();++i) {
    auto *row=dyn_cast_or_null<MDNode>(rows->getOperand(i));
    auto *kind=row && row->getNumOperands()==2?mdconst::dyn_extract<ConstantInt>(row->getOperand(0)):nullptr;
    if(!kind)return {};
    if(kind->isOne()) {
      auto *value=dyn_cast_or_null<ValueAsMetadata>(row->getOperand(1));
      auto *fixed=value?dyn_cast<Function>(value->getValue()):nullptr;
      if(result.fixed || !fixed || fixed->isInterposable() || !fixed->isDSOLocal() ||
          fixed->getAddressSpace() || fixed->hasFnAttribute(Attribute::Naked) ||
          !callbackOrdinary(fixed->getAttributes()) ||
          (fixed->getCallingConv()!=CallingConv::C && fixed->getCallingConv()!=CallingConv::Fast))return {};
      result.fixed=fixed;result.index=i;
    } else if(kind->isZero()) {
      auto *index=mdconst::dyn_extract<ConstantInt>(row->getOperand(1));
      if(!index || index->getValue().getActiveBits()>32 || index->getZExtValue()>=source.arg_size() ||
          seen[index->getZExtValue()] ||
          !ebpfos::nativeFormalType(dyn_cast_or_null<DIType>(sig->getTypeArray()[i+1]),
              source.getArg(index->getZExtValue())->getType()))return {};
      seen[index->getZExtValue()]=true;result.arguments.push_back(index->getZExtValue());
    } else return {};
  }
  if(!result.fixed || llvm::any_of(seen,[](bool value){return !value;}))return {};
  auto *returned=dyn_cast_or_null<DIType>(sig->getTypeArray()[0]);
  if(source.getReturnType()->isVoidTy() && returned) {
    // The optimized body/call really has no result. Only an ordinary ignored
    // integer is supported; pointer/reference returns retain their obligation.
    std::set<DIType *> seen;
    while(auto *d=dyn_cast<DIDerivedType>(returned)) {
      if(!seen.insert(returned).second || !d->getAnnotations().empty() ||
          (d->getTag()!=dwarf::DW_TAG_typedef && d->getTag()!=dwarf::DW_TAG_const_type))return {};
      returned=d->getBaseType();if(!returned)return {};
    }
    auto *integer=dyn_cast<DIBasicType>(returned);
    if(!integer || !integer->getSizeInBits() || integer->getSizeInBits()>64 ||
        !ebpfos::nativeFormalType(integer,IntegerType::get(source.getContext(),integer->getSizeInBits())))return {};
  } else if((returned && !ebpfos::nativeFormalType(returned,source.getReturnType())) ||
            (!returned && !source.getReturnType()->isVoidTy()))return {};
  result.descriptions.push_back(source.getReturnType()->isVoidTy()?nullptr:sig->getTypeArray()[0]);
  for(unsigned i=0;i<rows->getNumOperands();++i)if(i!=result.index)
    result.descriptions.push_back(sig->getTypeArray()[i+1]);
  return result;
}
inline bool erasedCallbackImage(ImageTypes &types,llvm::Function &source,
                                const ErasedCallbackFormals &facts,unsigned original,unsigned callback) {
  auto *before=types.image.type(original);
  auto *fixed=before && btf_is_func_proto(before) && facts.index<btf_vlen(before)?
      types.image.type(types.image.strip(btf_params(before)[facts.index].type)):nullptr;
  auto *scope=facts.fixed->getSubprogram();
  return before && btf_is_func_proto(before) && btf_vlen(before)==source.arg_size()+1 &&
      types.describesParameter(original,facts.signature) && fixed && btf_is_ptr(fixed) &&
      types.equivalent(fixed->type,callback) &&
      compilerImportABI(types,facts.fixed->getFunctionType(),callback) &&
      scope && scope->getType() && types.describesParameter(callback,scope->getType());
}
}
