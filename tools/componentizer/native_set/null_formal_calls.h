// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "null_formal_name.h"
#include "../btf_image_types.h"
#include "llvm/IR/IRBuilder.h"
namespace ebpfos::native_set {
template<class Match>
inline unsigned bindNullFormalCalls(llvm::Module &module,List &list,
                                   ImageTypes &types,Match match) {
  using namespace llvm;unsigned changed=0;
  // Recreate these deterministic compiler aliases on every import/reconcile
  // pass, so durable call witnesses still resolve after extraction. Preserve
  // the original function's name, type and address for its other consumers.
  SmallVector<std::pair<std::string,std::string>,8> aliases;
  for(auto &[name,target]:list.sources) {
    StringRef original(target);original.consume_front("__ebpfos_native_packet_");unsigned mask=0;
    if(nullFormalName(original,mask))aliases.emplace_back(target+".source-null-formals",target);
  }
  for(auto &[name,target]:aliases) {
    if(auto *existing=module.getFunction(name);existing && !existing->isDeclaration())continue;
    list.sources.emplace(name,target);
  }
  // Compose with earlier ABI adapters without remapping their existing
  // registration/source aliases. Both native entries retain their identity.
  SmallVector<std::pair<std::string,std::string>,16> candidates;
  for(auto &[name,target]:list.sources)candidates.emplace_back(name,target);
  for(auto &[name,target]:list.sources) {
    StringRef original(target);original.consume_front("__ebpfos_native_packet_");unsigned mask=0;
    if(!nullFormalName(original,mask))continue;
    for(auto &[source,native]:list.sources)
      if(native==original)candidates.emplace_back(source,target);
  }
  for(auto &[name,target]:candidates) {
    auto *source=module.getFunction(name);StringRef projected(target);
    projected.consume_front("__ebpfos_native_packet_");
    StringRef original(projected);unsigned mask=0;
    if(!source || !nullFormalName(original,mask) ||
        source->isVarArg() || source->arg_size()>16 || (mask>>source->arg_size()) ||
        source->getAddressSpace() || (source->getCallingConv()!=CallingConv::C && source->getCallingConv()!=CallingConv::Fast) ||
        source->hasFnAttribute(Attribute::Naked) || source->hasFnAttribute(Attribute::AllocSize))continue;
    auto oldRegistration=list.entries.find(original.str()),newRegistration=list.entries.find(target);
    // Historical source projections retain the old prototype only. A
    // composed interface has both registrations and must keep their flags.
    if(oldRegistration!=list.entries.end() && (newRegistration==list.entries.end() ||
        oldRegistration->second.arguments.back()!=newRegistration->second.arguments.back()))continue;
    bool contracts=false;for(auto &contract:list.contracts)
      if(contract.arguments[0]==original || contract.arguments[0]==target)contracts=true;
    if(contracts)continue;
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
      for(Attribute a:attrs) {
        // These compiler facts describe only reads of this pointer's graph.
        // They grant no authority and impose no other argument's contract.
        // A proved literal NULL has no graph to transport. Unknown facts
        // keep the existing refusal on removed and retained parameters.
        bool nullRead=(mask&(1u<<i)) && a.isStringAttribute() && a.getValueAsString()=="read" &&
            (a.getKindAsString()=="ebpfos.address.value" || a.getKindAsString()=="ebpfos.read.graph");
        // Closed-image integer bounds describe this retained scalar itself,
        // without another parameter index. Transport the obligation unchanged;
        // do not let it prevent selecting an already checked NULL adapter.
        bool retainedBound=!(mask&(1u<<i)) && arg->getType()->isIntegerTy() &&
            a.isStringAttribute() && a.getKindAsString()=="ebpfos.source.unsigned_max";
        if(a.isTypeAttribute() || (a.isStringAttribute() && !nullRead && !retainedBound) ||
            a.hasAttribute(Attribute::InReg) || a.hasAttribute(Attribute::Nest) ||
            a.hasAttribute(Attribute::SwiftSelf) || a.hasAttribute(Attribute::SwiftError))valid=false;
      }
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
    auto *signature=FunctionType::get(source->getReturnType(),parameters,false);
    auto attributes=AttributeList::get(module.getContext(),source->getAttributes().getFnAttrs(),source->getAttributes().getRetAttrs(),attrs);
    std::string alias=target+".source-null-formals";
    auto binding=list.sources.find(alias);
    if(binding==list.sources.end() || binding->second!=target)continue;
    auto *entry=module.getFunction(alias);
    if(entry && (!entry->isDeclaration() || entry->getFunctionType()!=signature ||
        entry->getCallingConv()!=source->getCallingConv() || entry->getAttributes()!=attributes))continue;
    if(!entry) {
      if(module.getNamedValue(alias))continue;
      entry=Function::Create(signature,GlobalValue::ExternalLinkage,alias,module);
      entry->setCallingConv(source->getCallingConv());entry->setDSOLocal(source->isDSOLocal());entry->setAttributes(attributes);
    }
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
