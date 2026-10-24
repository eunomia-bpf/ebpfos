// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/IRBuilder.h"
#include "../idioms/finite_result_globals.h"
namespace component_link::compiled_import {
// A real compiled provider can return a selector for its original argument,
// NULL, or fixed data address. Retain the full source prototype and decode
// existing SSA pointers or data symbols; integer bits gain no pointer authority.
static Function *bindArgumentResult(Function &old,const Function &provider,bool preserveInputs=false) {
 if(!Triple(old.getParent()->getTargetTriple()).isBPF() ||
    !Triple(provider.getParent()->getTargetTriple()).isBPF() ||
    old.getSection()==".ksyms" || provider.getSection()==".ksyms" ||
    old.getMetadata("ebpfos.native.entry") || provider.getMetadata("ebpfos.native.entry") ||
    old.hasFnAttribute("ebpfos.source.callable-registers") ||
    provider.hasFnAttribute("ebpfos.source.callable-registers") ||
    !old.getReturnType()->isPointerTy() || old.getReturnType()->getPointerAddressSpace() ||
    !provider.getReturnType()->isIntegerTy(32) || old.isVarArg() || provider.isVarArg() ||
    (!preserveInputs && (old.getFunctionType()->params()!=provider.getFunctionType()->params() ||
     old.getCallingConv()!=provider.getCallingConv() || !sameRegisterABI(old,provider,true))) ||
    old.hasFnAttribute("ebpfos.symbol.results"))return nullptr;
 auto convention=provider.getFnAttribute("ebpfos.symbol.results");
 if(!convention.isStringAttribute())return nullptr;
 for(StringRef key:{"ebpfos.cursor.result","ebpfos.integer.result","ebpfos.scalar-tail","ebpfos.varargs"})
  if(!(preserveInputs && key=="ebpfos.scalar-tail"))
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
 if(preserveInputs && (oldScope->getType()->getTypeArray().size()!=old.arg_size()+1 ||
     !providerScope->getType()->getTypeArray().size()))return nullptr;
 auto *oldTransport=component_link::argumentTransport(old);
 auto *providerTransport=component_link::argumentTransport(provider);
 // Paired transport records precede byte-view and packet descriptions. Those
 // BTF views may differ while denoting the same original register values.
 bool retained=oldTransport && providerTransport;
 auto a=(retained?oldTransport:oldScope->getType())->getTypeArray();
 auto b=(retained?providerTransport:providerScope->getType())->getTypeArray();
 if(!preserveInputs && (a.size()!=b.size() || (!retained && a.size()!=old.arg_size()+1)))return nullptr;
 for(unsigned i=1;!preserveInputs && i<a.size();++i) {
  compared.clear();
  if(!component_link::sameSourceType(dyn_cast_or_null<DIType>(a[i]),
        dyn_cast_or_null<DIType>(b[i]),compared))return nullptr;
 }
 struct Choice {int argument=-1;GlobalVariable *global=nullptr;uint64_t offset=0;};
 SmallVector<Choice,8> choices;StringRef remaining=convention.getValueAsString();
 while(!remaining.empty()) {
  if(remaining.consume_front("N;"))choices.push_back({});
  else if(remaining.starts_with("A")) {
   // Physical indices cannot be decoded across a changed packet layout.
   if(preserveInputs)return nullptr;
   auto [token,tail]=remaining.split(';');if(tail.data()==nullptr || token.empty())return nullptr;
   unsigned index=0;
   if(!token.consume_front("A") || token.getAsInteger(10,index) || index>=old.arg_size() ||
      old.getArg(index)->getType()!=old.getReturnType() || old.getArg(index)->hasByValAttr() ||
      old.getArg(index)->hasStructRetAttr() || old.getArg(index)->hasInAllocaAttr() ||
      old.getArg(index)->hasPreallocatedAttr())return nullptr;
   choices.push_back({static_cast<int>(index)});remaining=tail;
  } else {
   auto [length,tail]=remaining.split(':');uint64_t bytes=0,offset=0;
   if(tail.data()==nullptr || length.getAsInteger(10,bytes) || !bytes || bytes>=tail.size())return nullptr;
   StringRef name=tail.take_front(bytes);tail=tail.drop_front(bytes);
   if(!tail.consume_front(":"))return nullptr;
   auto [value,next]=tail.split(';');
   if(next.data()==nullptr || value.getAsInteger(10,offset))return nullptr;
   auto *global=provider.getParent()->getGlobalVariable(name,true);
   if(!global || !ebpfos::compiledFiniteResultGlobal(*global) || !global->getValueType()->isSized())return nullptr;
   auto extent=provider.getParent()->getDataLayout().getTypeAllocSize(global->getValueType());
   if(extent.isScalable() || offset>extent.getFixedValue())return nullptr;
   if(!global->hasLocalLinkage())
    if(auto *existing=old.getParent()->getNamedValue(name)) {
     auto *data=dyn_cast<GlobalVariable>(existing);
     std::set<std::pair<Type *,Type *>> types;
     if(!data || data->hasLocalLinkage() || !component_link::sameUnitType(data->getValueType(),global->getValueType(),types) ||
        data->getAddressSpace() || data->isThreadLocal() || data->isConstant()!=global->isConstant())return nullptr;
    }
   choices.push_back({-1,global,offset});remaining=next;
  }
  if(choices.size()>ebpfos::MaxFiniteSymbolChoices)return nullptr;
 }
 if(choices.empty() || choices.size()>ebpfos::MaxFiniteSymbolChoices)return nullptr;
 SmallVector<CallInst *,8> calls;
 for(Use &use:old.uses()) {
  auto *call=dyn_cast<CallInst>(use.getUser());
  if(!call || !call->isCallee(&use) || call->getCalledFunction()!=&old ||
     call->getFunctionType()!=old.getFunctionType() || call->getCallingConv()!=old.getCallingConv() ||
     call->hasOperandBundles() || call->isMustTailCall())return nullptr;
  for(auto choice:choices)if(int index=choice.argument;index>=0 &&
      (call->paramHasAttr(index,Attribute::ByVal) || call->paramHasAttr(index,Attribute::StructRet) ||
       call->paramHasAttr(index,Attribute::InAlloca) || call->paramHasAttr(index,Attribute::Preallocated)))return nullptr;
  calls.push_back(call);
 }
 auto &context=old.getContext();auto *entryType=preserveInputs ?
     FunctionType::get(provider.getReturnType(),old.getFunctionType()->params(),false):provider.getFunctionType();
 auto *entry=Function::Create(entryType,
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
 auto *signature=scope->getType();
 if(preserveInputs) {
  auto inputs=oldScope->getType()->getTypeArray();
  SmallVector<Metadata *,8> types(inputs.begin(),inputs.end());
  types[0]=signature->getTypeArray()[0];scope=oldScope;
  signature=DISubroutineType::get(context,scope->getType()->getFlags(),scope->getType()->getCC(),
      MDTuple::get(context,types));
 }
 entry->setSubprogram(DISubprogram::get(context,scope->getScope(),entry->getName(),entry->getName(),
     scope->getFile(),scope->getLine(),signature,scope->getScopeLine(),scope->getContainingType(),
     scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags()&~DINode::FlagAllCallsDescribed,
     scope->getSPFlags()&~DISubprogram::SPFlagDefinition&~DISubprogram::SPFlagLocalToUnit,
     nullptr,scope->getTemplateParams(),scope->getDeclaration()));
 DenseMap<GlobalVariable *,GlobalVariable *> boundGlobals;
 for(CallInst *call:calls) {
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  SmallVector<Value *,8> arguments(call->args());auto *result=builder.CreateCall(entry,arguments,"argument.result");
  result->setCallingConv(call->getCallingConv());result->setAttributes(attributes(call->getAttributes()));
  result->copyMetadata(*call);result->setMetadata(LLVMContext::MD_range,nullptr);
  auto decode=[&](Choice choice)->Value * {
   if(!choice.global)return choice.argument<0 ? ConstantPointerNull::get(cast<PointerType>(old.getReturnType())) : arguments[choice.argument];
   auto *source=choice.global;GlobalVariable *data=boundGlobals.lookup(source);
   if(!data && source->hasLocalLinkage()) {
    data=new GlobalVariable(*old.getParent(),source->getValueType(),true,
        GlobalValue::PrivateLinkage,source->getInitializer(),source->getName()+".result");
    data->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);
    data->setAlignment(source->getAlign());data->setSection(source->getSection());
   } else if(!data) {
    data=old.getParent()->getGlobalVariable(source->getName(),true);
    if(!data) {
     data=new GlobalVariable(*old.getParent(),source->getValueType(),source->isConstant(),
         GlobalValue::ExternalLinkage,nullptr,source->getName());
     data->copyAttributesFrom(source);data->setComdat(nullptr);
    }
   }
   boundGlobals[source]=data;
   // The descriptor was checked against this complete data object above.
   // Preserve that fixed in-object address for the ordinary result lowering.
   return ConstantExpr::getInBoundsGetElementPtr(Type::getInt8Ty(context),data,
       ConstantInt::get(Type::getInt64Ty(context),choice.offset));
  };
  Value *pointer=decode(choices[0]);
  for(unsigned i=1;i<choices.size();++i)
   pointer=builder.CreateSelect(builder.CreateICmpEQ(result,builder.getInt32(i)),decode(choices[i]),pointer,"argument.view");
  call->replaceAllUsesWith(pointer);call->eraseFromParent();
 }
 outs()<<"argument_result_import "<<entry->getName()<<" calls="<<calls.size()<<'\n';
 old.eraseFromParent();return entry;
}
} // namespace component_link::compiled_import
