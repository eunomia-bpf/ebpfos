// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/IRBuilder.h"
namespace component_link::compiled_import {
// A real compiled provider can return a finite selector for its original
// argument/NULL result. Retain the full source prototype and decode from the
// caller's existing SSA pointers; integer bits never acquire pointer authority.
static Function *bindArgumentResult(Function &old,const Function &provider) {
 if(!Triple(old.getParent()->getTargetTriple()).isBPF() ||
    !Triple(provider.getParent()->getTargetTriple()).isBPF() ||
    old.getSection()==".ksyms" || provider.getSection()==".ksyms" ||
    old.getMetadata("ebpfos.native.entry") || provider.getMetadata("ebpfos.native.entry") ||
    old.hasFnAttribute("ebpfos.source.callable-registers") ||
    provider.hasFnAttribute("ebpfos.source.callable-registers") ||
    !old.getReturnType()->isPointerTy() || old.getReturnType()->getPointerAddressSpace() ||
    !provider.getReturnType()->isIntegerTy(32) || old.isVarArg() || provider.isVarArg() ||
    old.getFunctionType()->params()!=provider.getFunctionType()->params() ||
    old.getCallingConv()!=provider.getCallingConv() || !sameRegisterABI(old,provider,true) ||
    old.hasFnAttribute("ebpfos.symbol.results"))return nullptr;
 auto convention=provider.getFnAttribute("ebpfos.symbol.results");
 if(!convention.isStringAttribute())return nullptr;
 for(StringRef key:{"ebpfos.cursor.result","ebpfos.integer.result","ebpfos.scalar-tail","ebpfos.varargs"})
  if(old.getFnAttribute(key)!=provider.getFnAttribute(key))return nullptr;
 auto *left=logicalSignature(old),*right=logicalSignature(provider);
 if(!left || !right)return nullptr;
 std::set<std::pair<DIType *,DIType *>> compared;
 if(!component_link::sameSourceType(left,right,compared)) {
  if(!component_link::zeroBasedSourceArrays(old) || !component_link::zeroBasedSourceArrays(provider))return nullptr;
  compared.clear();if(!component_link::sameSourceType(left,right,compared,true))return nullptr;
 }
 // Argument promotion can preserve the logical signature and an opaque
 // pointer register list while changing what a register denotes. Compare
 // the actual parameter descriptions as well before using provider indices.
 auto *oldScope=old.getSubprogram(),*providerScope=provider.getSubprogram();
 if(!oldScope->getType() || !providerScope->getType())return nullptr;
 auto *oldTransport=component_link::argumentTransport(old);
 auto *providerTransport=component_link::argumentTransport(provider);
 // Paired transport records precede byte-view and packet descriptions. Those
 // BTF views may differ while denoting the same original register values.
 bool retained=oldTransport && providerTransport;
 auto a=(retained?oldTransport:oldScope->getType())->getTypeArray();
 auto b=(retained?providerTransport:providerScope->getType())->getTypeArray();
 if(a.size()!=b.size() || (!retained && a.size()!=old.arg_size()+1))return nullptr;
 for(unsigned i=1;i<a.size();++i) {
  compared.clear();
  if(!component_link::sameSourceType(dyn_cast_or_null<DIType>(a[i]),
        dyn_cast_or_null<DIType>(b[i]),compared))return nullptr;
 }
 // Only argument/NULL descriptors are self-contained across separately
 // extracted units. Fixed-symbol results require their ordinary data exports.
 SmallVector<int,8> choices;StringRef remaining=convention.getValueAsString();
 while(!remaining.empty()) {
  auto [token,tail]=remaining.split(';');if(tail.data()==nullptr || token.empty())return nullptr;
  if(token=="N")choices.push_back(-1);
  else {
   unsigned index=0;
   if(!token.consume_front("A") || token.getAsInteger(10,index) || index>=old.arg_size() ||
      old.getArg(index)->getType()!=old.getReturnType() || old.getArg(index)->hasByValAttr() ||
      old.getArg(index)->hasStructRetAttr() || old.getArg(index)->hasInAllocaAttr() ||
      old.getArg(index)->hasPreallocatedAttr())return nullptr;
   choices.push_back(index);
  }
  remaining=tail;
 }
 if(choices.empty() || choices.size()>128)return nullptr;
 SmallVector<CallInst *,8> calls;
 for(Use &use:old.uses()) {
  auto *call=dyn_cast<CallInst>(use.getUser());
  if(!call || !call->isCallee(&use) || call->getCalledFunction()!=&old ||
     call->getFunctionType()!=old.getFunctionType() || call->getCallingConv()!=old.getCallingConv() ||
     call->hasOperandBundles() || call->isMustTailCall())return nullptr;
  for(int index:choices)if(index>=0 &&
      (call->paramHasAttr(index,Attribute::ByVal) || call->paramHasAttr(index,Attribute::StructRet) ||
       call->paramHasAttr(index,Attribute::InAlloca) || call->paramHasAttr(index,Attribute::Preallocated)))return nullptr;
  calls.push_back(call);
 }
 auto &context=old.getContext();auto *entry=Function::Create(provider.getFunctionType(),
     old.getLinkage(),old.getAddressSpace(),"",old.getParent());
 auto attributes=[&](AttributeList original) {
  original=withoutResult(context,original);
  for(unsigned i=0;i<old.arg_size();++i)
   original=original.removeParamAttribute(context,i,Attribute::Returned);
  return original;
 };
 entry->copyAttributesFrom(&old);entry->setAttributes(attributes(old.getAttributes()));
 entry->addFnAttr("ebpfos.symbol.results",convention.getValueAsString());
 SmallVector<std::pair<unsigned,MDNode *>,8> metadata;old.getAllMetadata(metadata);
 for(auto [kind,node]:metadata)entry->setMetadata(kind,node);
 if(!entry->getMetadata("ebpfos.source.value-abi"))
  entry->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{left}));
 entry->takeName(&old);
 auto *scope=provider.getSubprogram();
 entry->setSubprogram(DISubprogram::get(context,scope->getScope(),entry->getName(),entry->getName(),
     scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),scope->getContainingType(),
     scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags()&~DINode::FlagAllCallsDescribed,
     scope->getSPFlags()&~DISubprogram::SPFlagDefinition&~DISubprogram::SPFlagLocalToUnit,
     nullptr,scope->getTemplateParams(),scope->getDeclaration()));
 for(CallInst *call:calls) {
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  SmallVector<Value *,8> arguments(call->args());auto *result=builder.CreateCall(entry,arguments,"argument.result");
  result->setCallingConv(call->getCallingConv());result->setAttributes(attributes(call->getAttributes()));
  result->copyMetadata(*call);result->setMetadata(LLVMContext::MD_range,nullptr);
  auto decode=[&](int index)->Value * {return index<0 ? ConstantPointerNull::get(cast<PointerType>(old.getReturnType())) : arguments[index];};
  Value *pointer=decode(choices[0]);
  for(unsigned i=1;i<choices.size();++i)
   pointer=builder.CreateSelect(builder.CreateICmpEQ(result,builder.getInt32(i)),decode(choices[i]),pointer,"argument.view");
  call->replaceAllUsesWith(pointer);call->eraseFromParent();
 }
 outs()<<"argument_result_import "<<entry->getName()<<" calls="<<calls.size()<<'\n';
 old.eraseFromParent();return entry;
}
} // namespace component_link::compiled_import
