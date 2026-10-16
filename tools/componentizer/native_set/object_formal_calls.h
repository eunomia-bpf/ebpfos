// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "object_formal_name.h"
#include "object_formals.h"
#include "declarations.h"
#include "../btf_image_types.h"
#include "llvm/IR/IRBuilder.h"
namespace ebpfos::native_set {
template<class Match>
inline unsigned bindObjectFormalCalls(llvm::Module &m,List &list,ImageTypes &types,Match match) {
  using namespace llvm;unsigned changed=0;
  auto ordinary=[](AttributeList attrs){
    if(attrs.hasFnAttr(Attribute::AllocSize))return false;
    for(unsigned i:attrs.indexes())if(i!=AttributeList::FunctionIndex)for(Attribute a:attrs.getAttributes(i))
      if(a.isTypeAttribute() || (a.isStringAttribute() &&
          !(a.getKindAsString()=="ebpfos.numeric.graph" && a.getValueAsString()=="numeric")) ||
          a.hasAttribute(Attribute::InReg) || a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) || a.hasAttribute(Attribute::SwiftError))return false;
    return true;
  };
  for(auto &[symbol,registration]:list.entries) {
    StringRef original,object,storage;unsigned index=0;
    if(!objectFormalName(symbol,original,index,object,storage))continue;
    std::string alias=symbol+".source-object";auto selected=list.sources.find(alias);
    if(selected==list.sources.end() || selected->second!=symbol)continue;
    for(auto &[sourceName,native]:list.sources) {
      if(native!=original)continue;
      auto *source=m.getFunction(sourceName);auto fact=source?objectFormal(*source):std::nullopt;
      if(!fact || fact->index!=index || fact->object->getName()!=object ||
          objectStorageContract(*fact->object)!=storage || !ordinary(source->getAttributes()))continue;
      auto before=types.image.find(BTF_KIND_FUNC,original),after=types.image.find(BTF_KIND_FUNC,symbol);
      if(before.size()!=1 || after.size()!=1 || types.functionSignatureTags.count(before[0]) || types.functionSignatureTags.count(after[0]))continue;
      auto *a=types.image.type(types.image.type(before[0])->type),*b=types.image.type(types.image.type(after[0])->type);
      bool valid=a && b && btf_is_func_proto(a) && btf_is_func_proto(b) && btf_vlen(a)==source->arg_size()+1 &&
          btf_vlen(b)==source->arg_size() && index<btf_vlen(a) && types.equivalent(a->type,b->type) && match(types,source->getReturnType(),b->type);
      StringRef flags=registration.arguments.back();valid &= !flags.contains("KF_ACQUIRE") && !flags.contains("KF_RELEASE");
      for(auto &contract:list.contracts)if(contract.arguments[0]==original || contract.arguments[0]==symbol)valid=false;
      unsigned slot=0;SmallVector<Type *,16> params;SmallVector<AttributeSet,16> attrs;
      for(unsigned i=0;valid && i<btf_vlen(a);++i)if(i!=index) {
        auto *arg=source->getArg(fact->arguments[slot]);
        valid &= types.equivalent(btf_params(a)[i].type,btf_params(b)[slot].type) &&
            match(types,arg->getType(),btf_params(b)[slot].type) &&
            StringRef(btf__name_by_offset(types.image.data,btf_params(b)[slot].name_off))=="arg"+std::to_string(i) &&
            types.describesParameter(btf_params(b)[slot].type,dyn_cast_or_null<DIType>(fact->signature->getTypeArray()[i+1]));
        params.push_back(arg->getType());attrs.push_back(source->getAttributes().getParamAttrs(arg->getArgNo()));++slot;
      }
      SmallVector<CallInst *,16> calls;
      for(User *user:source->users()) {
        auto *call=dyn_cast<CallInst>(user);
        if(!call || call->getCalledFunction()!=source || call->getFunctionType()!=source->getFunctionType() || call->getCallingConv()!=source->getCallingConv() || call->isMustTailCall() || call->hasOperandBundles() || !ordinary(call->getAttributes())){valid=false;break;}
        calls.push_back(call);
      }
      if(!valid || calls.empty() || m.getNamedValue(alias))continue;
      auto *entry=Function::Create(FunctionType::get(source->getReturnType(),params,false),GlobalValue::ExternalLinkage,alias,m);
      entry->setCallingConv(source->getCallingConv());entry->setAttributes(AttributeList::get(m.getContext(),{},source->getAttributes().getRetAttrs(),attrs));
      for(CallInst *call:calls) {
        IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());SmallVector<Value *,16> args;SmallVector<AttributeSet,16> ca;
        for(unsigned i:fact->arguments){args.push_back(call->getArgOperand(i));ca.push_back(call->getAttributes().getParamAttrs(i));}
        auto *next=builder.CreateCall(entry,args);next->setCallingConv(entry->getCallingConv());
        next->setAttributes(AttributeList::get(m.getContext(),{},call->getAttributes().getRetAttrs(),ca));next->setTailCallKind(call->getTailCallKind());
        call->replaceAllUsesWith(next);call->eraseFromParent();++changed;
      }
      source->eraseFromParent();
    }
  }
  return changed;
}
}
