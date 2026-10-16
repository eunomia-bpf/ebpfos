// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "callback_formal_name.h"
#include "declarations.h"
#include "../btf_image_types.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
namespace ebpfos::native_set {
// The complete registered name fixes one original native callback. No function
// address is passed through BPF, and every remaining parameter keeps its BTF
// type and contract. Unknown or nonconstant callbacks keep their old call.
template<class Match>
inline unsigned bindCallbackFormalCalls(llvm::Module &module,List &list,
                                        ImageTypes &types,Match match) {
  using namespace llvm;unsigned changed=0;DIBuilder debug(module,true);
  auto ordinary=[](AttributeList attrs) {
    if(attrs.hasFnAttr(Attribute::AllocSize))return false;
    for(unsigned i:attrs.indexes())if(i!=AttributeList::FunctionIndex)for(Attribute a:attrs.getAttributes(i))
      if(a.isTypeAttribute() || a.isStringAttribute() || a.hasAttribute(Attribute::InReg) ||
          a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) ||
          a.hasAttribute(Attribute::SwiftError))return false;
    return true;
  };
  for(auto &[target,registration]:list.entries) {
    StringRef original,callback;unsigned index=0;
    if(!callbackFormalName(target,original,index,callback))continue;
    std::string alias=target+".source-callback";
    auto selected=list.sources.find(alias);
    if(selected==list.sources.end() || selected->second!=target)continue;
    auto *source=module.getFunction(original);
    if(!source || source->isVarArg() || source->arg_size()>16 || index>=source->arg_size() ||
        source->getAddressSpace() || source->hasFnAttribute(Attribute::Naked) ||
        (source->getCallingConv()!=CallingConv::C && source->getCallingConv()!=CallingConv::Fast) ||
        !ordinary(source->getAttributes()))continue;
    bool contracted=false;
    for(auto &contract:list.contracts)
      if(contract.arguments[0]==original || contract.arguments[0]==target)contracted=true;
    if(contracted)continue;
    auto oldIDs=types.image.find(BTF_KIND_FUNC,original);
    auto newIDs=types.image.find(BTF_KIND_FUNC,target);
    auto callbackIDs=types.image.find(BTF_KIND_FUNC,callback);
    if(oldIDs.size()!=1 || newIDs.size()!=1 || callbackIDs.size()!=1 ||
        types.functionSignatureTags.count(oldIDs[0]) ||
        types.functionSignatureTags.count(newIDs[0]))continue;
    auto *before=types.image.type(types.image.type(oldIDs[0])->type);
    auto *after=types.image.type(types.image.type(newIDs[0])->type);
    if(!before || !after || !btf_is_func_proto(before) || !btf_is_func_proto(after) ||
        btf_vlen(before)!=source->arg_size() || btf_vlen(after)+1!=source->arg_size())continue;
    auto *fixed=types.image.type(types.image.strip(btf_params(before)[index].type));
    if(!fixed || !btf_is_ptr(fixed) ||
        !types.equivalent(fixed->type,types.image.type(callbackIDs[0])->type) ||
        !match(types,*source,before) || !types.equivalent(before->type,after->type))continue;
    auto *scope=source->getSubprogram();auto *signature=scope?scope->getType():nullptr;
    auto logical=signature?signature->getTypeArray():DITypeRefArray();
    if(!scope || logical.size()!=source->arg_size()+1)continue;
    SmallVector<unsigned,16> retained;bool valid=true;
    for(unsigned i=0;i<source->arg_size();++i)if(i!=index) {
      unsigned slot=retained.size();retained.push_back(i);
      valid &= types.equivalent(btf_params(before)[i].type,btf_params(after)[slot].type) &&
          StringRef(btf__name_by_offset(types.image.data,btf_params(before)[i].name_off))==
          StringRef(btf__name_by_offset(types.image.data,btf_params(after)[slot].name_off));
    }
    SmallVector<CallInst *,8> calls;bool remainder=false;
    for(User *user:source->users()) {
      auto *call=dyn_cast<CallInst>(user);
      auto *value=call && call->arg_size()==source->arg_size() ?
          dyn_cast<Function>(call->getArgOperand(index)) : nullptr;
      auto *description=value?value->getSubprogram():nullptr;
      if(!call || call->getCalledFunction()!=source || call->getFunctionType()!=source->getFunctionType() ||
          call->getCallingConv()!=source->getCallingConv() || call->isMustTailCall() ||
          call->hasOperandBundles() || !ordinary(call->getAttributes()) ||
          !value || value->getName()!=callback || value->getAddressSpace() ||
          !ordinary(value->getAttributes()) || value->hasFnAttribute(Attribute::Naked) ||
          (value->getCallingConv()!=CallingConv::C && value->getCallingConv()!=CallingConv::Fast) ||
          !match(types,*value,types.image.type(types.image.type(callbackIDs[0])->type)) ||
          !description || !description->getType() ||
          !types.describesParameter(types.image.type(callbackIDs[0])->type,description->getType())) {
        remainder=true;continue;
      }
      calls.push_back(call);
    }
    if(!valid || calls.empty())continue;
    SmallVector<Type *,16> parameters;SmallVector<Metadata *,17> descriptions{logical[0]};
    SmallVector<AttributeSet,16> attrs;
    for(unsigned i:retained) {
      parameters.push_back(source->getArg(i)->getType());descriptions.push_back(logical[i+1]);
      attrs.push_back(source->getAttributes().getParamAttrs(i));
    }
    auto *physical=FunctionType::get(source->getReturnType(),parameters,false);
    auto attributes=AttributeList::get(module.getContext(),source->getAttributes().getFnAttrs(),
        source->getAttributes().getRetAttrs(),attrs);
    auto *entry=module.getFunction(alias);
    if(entry && (!entry->isDeclaration() || entry->getFunctionType()!=physical ||
        entry->getAttributes()!=attributes || entry->getCallingConv()!=source->getCallingConv()))continue;
    if(!entry) {
      if(module.getNamedValue(alias))continue;
      entry=Function::Create(physical,GlobalValue::ExternalLinkage,alias,module);
      entry->setAttributes(attributes);entry->setCallingConv(source->getCallingConv());
      auto *type=debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions));
      entry->setSubprogram(DISubprogram::get(module.getContext(),scope->getScope(),alias,alias,
          scope->getFile(),scope->getLine(),type,scope->getScopeLine(),nullptr,0,0,
          DINode::FlagPrototyped,DISubprogram::SPFlagZero,nullptr));
      entry->setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),{type}));
    }
    for(CallInst *call:calls) {
      IRBuilder<> b(call);b.SetCurrentDebugLocation(call->getDebugLoc());
      SmallVector<Value *,16> args;SmallVector<AttributeSet,16> ca;
      for(unsigned i:retained){args.push_back(call->getArgOperand(i));ca.push_back(call->getAttributes().getParamAttrs(i));}
      auto *next=b.CreateCall(entry,args);next->setCallingConv(call->getCallingConv());
      next->setAttributes(AttributeList::get(module.getContext(),call->getAttributes().getFnAttrs(),
          call->getAttributes().getRetAttrs(),ca));
      next->setTailCallKind(call->getTailCallKind());next->copyMetadata(*call);
      next->setMetadata("ebpfos.binding",nullptr);
      call->replaceAllUsesWith(next);call->eraseFromParent();++changed;
    }
    if(!remainder)source->eraseFromParent();
  }
  debug.finalize();return changed;
}
}
