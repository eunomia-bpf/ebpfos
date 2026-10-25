// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "llvm/ADT/SmallString.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/TargetParser/Triple.h"
#include <optional>

namespace ebpfos::native_set {
struct ResultPredicate {
  llvm::ICmpInst::Predicate predicate;
  uint64_t constant;
  bool operator==(const ResultPredicate &other)const {
    return predicate==other.predicate && constant==other.constant;
  }
};
inline bool supportedResultPredicate(unsigned predicate) {
  using I=llvm::ICmpInst;
  return predicate==I::ICMP_EQ || predicate==I::ICMP_NE ||
      predicate==I::ICMP_UGT || predicate==I::ICMP_UGE ||
      predicate==I::ICMP_ULT || predicate==I::ICMP_ULE;
}
inline std::string resultPredicateName(llvm::StringRef original,ResultPredicate spec) {
  llvm::SmallString<16> bits;llvm::APInt(64,spec.constant).toString(bits,16,false);
  return "__ebpfos_native_cmp_"+std::to_string(spec.predicate)+"_"+bits.str().str()+"_"+original.str();
}
// A pointer used only by one exact predicate need never cross the native
// boundary. Keep all other uses, including escapes and pointer dereferences,
// outside this projection. Debug locations observe no executable pointer use.
inline std::optional<ResultPredicate> resultPredicate(llvm::CallInst &call,
    llvm::SmallVectorImpl<llvm::ICmpInst *> &comparisons) {
  using namespace llvm;
  auto *source=call.getCalledFunction();Triple target(call.getModule()->getTargetTriple());
  const auto &layout=call.getModule()->getDataLayout();
  if(!source || !source->isDeclaration() || source->isVarArg() ||
      !call.getType()->isPointerTy() || call.getType()->getPointerAddressSpace() ||
      source->getAddressSpace() || call.isMustTailCall() || call.hasOperandBundles() ||
      call.getFunctionType()!=source->getFunctionType() ||
      call.getCallingConv()!=source->getCallingConv() ||
      (source->getCallingConv()!=CallingConv::C && source->getCallingConv()!=CallingConv::Fast) ||
      target.getArch()!=Triple::x86_64 || !target.isOSLinux() ||
      layout.getPointerSizeInBits()!=64 || layout.isNonIntegralAddressSpace(0))return {};
  for(unsigned i=0;i<call.arg_size();++i)
    for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
        Attribute::Preallocated,Attribute::InReg,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError})
      if(call.paramHasAttr(i,kind) || source->hasParamAttribute(i,kind))return {};
  std::optional<ResultPredicate> result;
  for(User *user:call.users()) {
    if(isa<DbgInfoIntrinsic>(user))continue;
    auto *comparison=dyn_cast<ICmpInst>(user);
    if(!comparison || !supportedResultPredicate(comparison->getPredicate()))return {};
    unsigned slot=comparison->getOperand(0)==&call ? 0:1;
    Value *other=comparison->getOperand(1-slot);uint64_t bits=0;
    if(!isa<ConstantPointerNull>(other)) {
      auto *cast=dyn_cast<ConstantExpr>(other);
      auto *integer=cast && cast->getOpcode()==Instruction::IntToPtr ?
          dyn_cast<ConstantInt>(cast->getOperand(0)):nullptr;
      if(!integer || !integer->getType()->isIntegerTy(64))return {};
      bits=integer->getZExtValue();
    }
    ResultPredicate spec{slot ? comparison->getSwappedPredicate():comparison->getPredicate(),bits};
    if(result && !(*result==spec))return {};
    result=spec;comparisons.push_back(comparison);
  }
  return comparisons.empty()?std::nullopt:result;
}
inline unsigned bindResultPredicateCalls(llvm::Module &module,const List &list) {
  using namespace llvm;
  SmallVector<CallInst *,16> calls;
  for(auto &f:module)for(auto &i:instructions(f))
    if(auto *call=dyn_cast<CallInst>(&i))calls.push_back(call);
  DIBuilder debug(module,true);unsigned changed=0;
  for(auto *call:calls) {
    SmallVector<ICmpInst *,4> comparisons;auto spec=resultPredicate(*call,comparisons);
    if(!spec)continue;
    auto *source=call->getCalledFunction();auto name=resultPredicateName(source->getName(),*spec);
    auto mapping=list.sources.find(name);
    if(mapping==list.sources.end() || !list.entries.count(mapping->second) ||
        (mapping->second!=name && mapping->second!="__ebpfos_native_packet_"+name))continue;
    auto *abi=source->getMetadata("ebpfos.source.value-abi");
    auto *signature=abi && abi->getNumOperands()==1 ? dyn_cast<DISubroutineType>(abi->getOperand(0)):nullptr;
    auto *scope=source->getSubprogram();
    if(!signature && scope)signature=scope->getType();
    auto types=signature ? signature->getTypeArray():DITypeRefArray();
    if(!scope || types.size()!=source->arg_size()+1)continue;
    SmallVector<Type *,16> parameters(source->getFunctionType()->params());
    auto *type=FunctionType::get(Type::getInt64Ty(module.getContext()),parameters,false);
    auto *entry=module.getFunction(name);
    if(entry && (!entry->isDeclaration() || entry->getFunctionType()!=type))continue;
    if(!entry) {
      entry=Function::Create(type,GlobalValue::ExternalLinkage,name,module);
      SmallVector<Metadata *,16> descriptions{
          debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned)};
      for(unsigned i=1;i<types.size();++i)descriptions.push_back(types[i]);
      auto *prototype=debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions));
      entry->setSubprogram(DISubprogram::get(module.getContext(),scope->getScope(),name,name,
          scope->getFile(),scope->getLine(),prototype,scope->getScopeLine(),nullptr,0,0,
          DINode::FlagPrototyped,DISubprogram::SPFlagZero,nullptr));
      entry->setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),{prototype}));
    }
    IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
    SmallVector<Value *,16> arguments(call->args());
    auto *next=builder.CreateCall(entry,arguments);
    SmallVector<AttributeSet,16> attrs;
    for(unsigned i=0;i<call->arg_size();++i)attrs.push_back(call->getAttributes().getParamAttrs(i));
    next->setAttributes(AttributeList::get(module.getContext(),AttributeSet(),AttributeSet(),attrs));
    next->copyMetadata(*call);next->setDebugLoc(call->getDebugLoc());
    auto *condition=builder.CreateICmpNE(next,builder.getInt64(0));
    for(auto *comparison:comparisons) {
      comparison->replaceAllUsesWith(condition);comparison->eraseFromParent();
    }
    call->eraseFromParent();++changed;
    if(source->use_empty())source->eraseFromParent();
  }
  debug.finalize();return changed;
}
} // namespace ebpfos::native_set
