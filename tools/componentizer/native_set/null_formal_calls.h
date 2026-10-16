// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "null_formal_name.h"
#include "../btf_image_types.h"
#include "llvm/IR/IRBuilder.h"
namespace ebpfos::native_set {
template<class Match>
inline unsigned bindNullFormalCalls(llvm::Module &module,const List &list,
                                   ImageTypes &types,Match match) {
  using namespace llvm;unsigned changed=0;
  for(auto &[name,target]:list.sources) {
    auto *source=module.getFunction(name);StringRef projected(target);
    projected.consume_front("__ebpfos_native_packet_");
    StringRef original(projected);unsigned mask=0;
    if(!source || !nullFormalName(original,mask) || source->hasAddressTaken() ||
        source->isVarArg() || source->arg_size()>16 || (mask>>source->arg_size()) ||
        source->hasFnAttribute(Attribute::Naked) || source->hasFnAttribute(Attribute::AllocSize))continue;
    auto oldIds=types.image.find(BTF_KIND_FUNC,original),newIds=types.image.find(BTF_KIND_FUNC,projected);
    if(oldIds.size()!=1 || newIds.size()!=1)continue;
    auto *before=types.image.type(types.image.type(oldIds[0])->type);
    auto *after=types.image.type(types.image.type(newIds[0])->type);
    if(!btf_is_func_proto(before) || !btf_is_func_proto(after) ||
        btf_vlen(before)!=source->arg_size() ||
        btf_vlen(after)+llvm::popcount(mask)!=source->arg_size() ||
        !match(types,*source,before) || !types.equivalent(before->type,after->type))continue;
    // No contract can disappear or silently acquire a different argument index.
    // A general projection of dependent annotations needs a separate proof.
    if(types.functionSignatureTags.count(oldIds[0]) || types.functionSignatureTags.count(newIds[0]))continue;
    SmallVector<unsigned,16> retained;bool valid=true;
    for(unsigned i=0;i<source->arg_size();++i) {
      auto *arg=source->getArg(i);auto attrs=source->getAttributes().getParamAttrs(i);
      for(Attribute a:attrs)if(a.isTypeAttribute() || a.isStringAttribute() ||
          a.hasAttribute(Attribute::InReg) || a.hasAttribute(Attribute::Nest) ||
          a.hasAttribute(Attribute::SwiftSelf) || a.hasAttribute(Attribute::SwiftError))valid=false;
      if(mask&(1u<<i)) {
        auto *t=types.image.type(types.image.strip(btf_params(before)[i].type));
        valid &= arg->getType()->isPointerTy() && !arg->getType()->getPointerAddressSpace() &&
            t && btf_is_ptr(t) && !arg->hasNonNullAttr() && !arg->getDereferenceableBytes();
      } else {
        unsigned slot=retained.size();retained.push_back(i);
        valid &= types.equivalent(btf_params(before)[i].type,btf_params(after)[slot].type) &&
            StringRef(btf__name_by_offset(types.image.data,btf_params(before)[i].name_off))==
            StringRef(btf__name_by_offset(types.image.data,btf_params(after)[slot].name_off));
      }
    }
    SmallVector<CallInst *,8> calls;bool remainder=false;
    for(User *user:source->users()) {
      auto *call=dyn_cast<CallInst>(user);
      if(!call || call->getCalledFunction()!=source || call->getFunctionType()!=source->getFunctionType() ||
          call->getCallingConv()!=source->getCallingConv() || call->isMustTailCall() || call->hasOperandBundles()) {remainder=true;continue;}
      bool eligible=true;
      for(unsigned i=0;i<source->arg_size();++i)
        if((mask&(1u<<i)) && (!isa<ConstantPointerNull>(call->getArgOperand(i)) ||
            call->paramHasAttr(i,Attribute::NonNull) || call->getParamDereferenceableBytes(i)))eligible=false;
      if(eligible)calls.push_back(call);else remainder=true;
    }
    if(!valid || calls.empty())continue;
    SmallVector<Type *,16> parameters;SmallVector<AttributeSet,16> attrs;
    for(unsigned i:retained){parameters.push_back(source->getArg(i)->getType());attrs.push_back(source->getAttributes().getParamAttrs(i));}
    auto *entry=Function::Create(FunctionType::get(source->getReturnType(),parameters,false),
        GlobalValue::ExternalLinkage,"",module);
    entry->setCallingConv(source->getCallingConv());entry->setDSOLocal(source->isDSOLocal());
    entry->setAttributes(AttributeList::get(module.getContext(),source->getAttributes().getFnAttrs(),source->getAttributes().getRetAttrs(),attrs));
    // Keep non-NULL calls on the original implementation. The source-facing
    // name continues to identify the checked native export in later passes;
    // no outside body is accepted merely because another call can project.
    source->setName(name+".unprojected.native");entry->setName(name);
    for(CallInst *call:calls) {
      IRBuilder<> b(call);b.SetCurrentDebugLocation(call->getDebugLoc());SmallVector<Value *,16> values;
      for(unsigned i:retained)values.push_back(call->getArgOperand(i));
      auto *replacement=b.CreateCall(entry,values);replacement->setCallingConv(entry->getCallingConv());
      SmallVector<AttributeSet,16> ca;for(unsigned i:retained)ca.push_back(call->getAttributes().getParamAttrs(i));
      replacement->setAttributes(AttributeList::get(module.getContext(),call->getAttributes().getFnAttrs(),call->getAttributes().getRetAttrs(),ca));
      call->replaceAllUsesWith(replacement);call->eraseFromParent();++changed;
    }
    if(!remainder)source->eraseFromParent();
  }
  return changed;
}
}
